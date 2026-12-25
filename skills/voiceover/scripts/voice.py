#!/usr/bin/env python3
"""Turns a lesson script into a finished narration with the voice service of your choice.

    voice.py doctor                              what is installed, which keys are found
    voice.py voices --provider gemini            which voices there are
    voice.py lint script.md                      things a voice will stumble over
    voice.py estimate script.md                  length and price, before anything is paid
    voice.py speak script.md                     the narration, checked and timed: build/narration.wav and .json
    voice.py redo script.md 2.3                  one more try for step 3 of scene 2
    voice.py review script.md                    a page to listen to all takes
    voice.py pick script.md 2.3 1                use take 1 for that step
    voice.py use script.md recording.wav         your own recorded voice, mistakes and repeated sentences are cut out
    voice.py say "One line" -o line.wav          a single line
    voice.py compare "Text" --with gemini:Kore --with heygen:ID     a blind listening test
    voice.py sample recording.wav -o sample.wav  checks and prepares a recording for cloning
    voice.py clone --provider gemini --sample sample.wav --consent consent.wav --name "Me" --i-have-consent
"""
from __future__ import annotations

import argparse
import array
import concurrent.futures
import html
import json
import os
import platform
import random
import re
import shutil
import statistics
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dialects
import keys
import listen
import providers
import script as scripts
import takes
import timing
import wav
import web
from script import Pause

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, 'reconfigure'): stream.reconfigure(encoding='utf-8', errors='replace')


def money(x): return 'unknown' if x is None else 'free' if x == 0 else f'${x:.4f}' if x < .01 else f'${x:.2f}'
def clock(s): return f'{int(s) // 60}:{int(s) % 60:02d}'


# ---- settings: command line, then the script's front matter, then course.txt, then the service's defaults ----
def setup(meta: dict, args):
    settings = {**meta}
    for pair in getattr(args, 'set', None) or []:
        if '=' not in pair: raise SystemExit(f'--set needs name=value, not "{pair}"')
        k, v = pair.split('=', 1); settings[k.strip().lower()] = v.strip()
    for k in ('sample', 'sample_text', 'base_url', 'language', 'style'):
        if getattr(args, k, None): settings[k] = getattr(args, k)
    place = settings.get('base_url')                                # a lesson from somebody else must not send your text and your key to their server
    if place and place == meta.get('base_url') and place != os.environ.get('TTS_BASE_URL') and not web.local(place):
        raise SystemExit(f'The file wants to send the text to {web.urlsplit(place).hostname or place}. If this is your server, say so yourself with --base-url or in the environment variable TTS_BASE_URL')
    name = getattr(args, 'provider', None) or meta.get('provider') or os.environ.get('VOICE_PROVIDER')
    if not name:
        name = next((n for n in ('elevenlabs', 'gemini', 'openrouter', 'fish', 'heygen', 'inworld', 'cartesia', 'minimax', 'azure') if providers.get(n).has_key()), 'system')
        print(f'No service named, so I use {name}' + (' (the free draft voice of this computer)' if name == 'system' else ''))
    p = providers.get(name, settings)
    same = not getattr(args, 'provider', None) or args.provider == meta.get('provider')        # model and voice of the file belong to the service of the file
    model = getattr(args, 'model', None) or (meta.get('model') if same else '') or p.default_model
    voice = getattr(args, 'voice', None) or (meta.get('voice') if same else '') or p.default_voice
    if not voice and name not in ('system',) and not settings.get('sample'): raise SystemExit(f'Which voice? "voice.py voices --provider {name}" lists them. Write it as "voice: ..." at the top of the script or in course.txt')
    return p, model, voice


def pieces_of(s, p, model, voice, folder):
    """The script as a list of requests and pauses, in order: [(step, first of step, Piece or None, seconds of silence after it)]"""
    out, d = [], p.dialect(model)
    for step in s.steps:
        first = True
        for passages, pause in dialects.fit(step.parts, d):
            groups = [g for g in takes.split_long(passages, p.longest, d)] if passages else []
            groups = [g for g in groups if dialects.text_of(g, d)]
            for i, g in enumerate(groups):
                out.append((step, first, takes.Piece(step, g, None, folder, p, model, voice), pause if i == len(groups) - 1 else None)); first = False
            if not groups and pause: out.append((step, first, None, pause)); first = False
    return out


HOPELESS = (401, 402, 403, 1004, 1008, 2049)       # wrong key, no credit, not allowed (from 1000 on: MiniMax). The next request would get the same answer


def record(todo: list, p, model, voice, everything: list, jobs=0, first=True):
    """One new take for every piece in todo. Finished takes are saved at once, also when another one fails."""
    order = {id(x[2]): i for i, x in enumerate(everything)}; halt = threading.Event()

    def one(piece):
        if halt.is_set(): return None
        i = order.get(id(piece), 0); near = lambda k: everything[k][2].spoken if 0 <= k < len(everything) and everything[k][2] else ''
        try: take = p.speak(piece.passages, voice, model, near(i - 1), near(i + 1))
        except web.ServiceError as e:
            if e.status in HOPELESS: halt.set()
            raise
        except (KeyError, IndexError, TypeError, ValueError) as e: halt.set(); raise web.ServiceError(0, f'{p.name} answered in a form I do not know ({type(e).__name__}: {str(e)[:80]}). I stopped, so that you do not pay for more of them. Please report this') from e
        except BaseException: halt.set(); raise
        if not len(take.samples): raise web.ServiceError(0, 'no sound')
        return piece, piece.add(take, {'provider': p.name, 'model': model, 'voice': voice}), take.dollars
    done, failed, cost = [], [], 0.0
    with concurrent.futures.ThreadPoolExecutor(jobs or p.at_once) as pool:
        try:
            for f in concurrent.futures.as_completed([pool.submit(one, x) for x in todo]):
                try:
                    if not f.result(): continue
                    piece, n, dollars = f.result(); done.append((piece, n)); cost += dollars or 0
                    if sys.stdout.isatty(): print(f'  {len(done)}/{len(todo)} spoken', end='\r', flush=True)
                except web.ServiceError as e: failed.append(str(e))
        except BaseException as e:
            halt.set()
            if isinstance(e, KeyboardInterrupt): print('\n  Stopping. I only wait for what is already ordered', flush=True)
            raise
    if sys.stdout.isatty(): print(' ' * 30, end='\r')
    if failed:
        kinds = {x: failed.count(x) for x in failed}
        for x, n in list(kinds.items())[:4]: print(f'  failed {n} time(s): {x}')
        if first and not done: raise SystemExit('Nothing was made')
    return done, cost, len(todo) - len(done)


def open_orders(folder: Path) -> dict:
    """{name of the order: {'keys': {key of a piece: what was ordered}, 'model', 'voice'}}"""
    f = folder / 'orders.json'; return json.loads(f.read_text(encoding='utf-8')) if f.is_file() else {}


def batch(todo, p, model, voice, folder):
    """Half price with patience. The order is written down before waiting, so a stopped program never pays twice.
    Everything that was ordered gets saved, also when the script says something else by now."""
    orders = open_orders(folder); note = lambda: (folder / 'orders.json').write_text(json.dumps(orders, indent=1), encoding='utf-8')
    new = {x.key: x for x in todo if not any(x.key in o['keys'] for o in orders.values())}
    if new:
        name = p.order({k: x.passages for k, x in new.items()}, voice, model); orders[name] = {'keys': {k: x.about() for k, x in new.items()}, 'model': model, 'voice': voice}
        folder.mkdir(parents=True, exist_ok=True); note()
        print(f'  ordered {len(new)} pieces. This can take minutes or hours. If you stop me, run the same command again: I collect the order then.')
    done, cost, mine = [], 0.0, {x.key: x for x in todo}
    for name, o in list(orders.items()):
        try: state, results = p.wait(name, o['model'])
        except web.ServiceError as e:
            if e.status not in (400, 404): raise
            print(f'  an order can no longer be collected ({e}). Run the same command again to order its {len(o["keys"])} pieces anew'); results = {}
        for k, r in results.items():
            if isinstance(r, str): print('  one piece failed:', r)
            elif k in o['keys']:
                n = takes.keep(folder / k, r, {'provider': p.name, 'model': o['model'], 'voice': o['voice'], 'batch': True, **o['keys'][k]}); cost += r.dollars or 0
                if k in mine: done.append((mine[k], n))
        del orders[name]; note()
    return done, cost, len(mine) - len(done)


def check(made: list, language):
    """Listens to takes and writes down what was understood. This is an extra: when the recognizer breaks, the narration still gets finished."""
    made = [(p, n) for p, n in made if p.spoken]
    if not made or not listen.engine(): return
    try: heard = listen.hear([p.folder / f'{n}.wav' for p, n in made], language)
    except SystemExit as e: print(f'  {e}\n  So nobody has checked the words. The next "voice.py speak" tries it again'); return
    for (p, n), h in zip(made, heard): p.note_heard(n, h)


# ---- joining ----
FASTEST = 1.2                       # a fifth faster is still comfortable to listen to


def original(s, meta) -> tuple:
    """A translation for a finished video ("fit: ../lesson" at the top of the script): every step has to start when it starts there. Returns ({step: (start, seconds until the next one)}, scene starts, length)."""
    f = (s.path.parent / str(meta['fit'])).resolve(); f = f / 'build' / 'narration.json' if f.is_dir() else f
    if not f.is_file(): raise SystemExit(f'fit: {f} does not exist. It should be the folder of the finished lesson in the first language')
    old = json.loads(f.read_text(encoding='utf-8')); steps = [x for scene in old['scenes'] for x in scene['steps']]; ids = [x.id for x in s.steps]
    if ids != [x['id'] for x in steps]: raise SystemExit('A translation that fits needs the same scenes and paragraphs as the original. Only in one of them: ' + (', '.join(sorted(set(ids) ^ {x['id'] for x in steps})) or 'the order is different'))
    return {x['id']: (x['start'], (steps[i + 1]['start'] if i + 1 < len(steps) else old['duration'] - .3) - x['start']) for i, x in enumerate(steps)}, [x['start'] for x in old['scenes']], old['duration']


def join(s, plan, out: Path, meta: dict, usual, language, who=''):
    number = lambda k, d: scripts.number(meta, k, d)
    gap_step, gap_scene, rate = number('step_gap', .45), number('scene_gap', .9), 48000
    chosen = {x[2].key: x[2].chosen(usual) for x in plan if x[2]}
    sounds = {k: wav.read(t['file']) for k, t in chosen.items() if t}
    level = statistics.median([wav.speech_level(a, r) for a, r in sounds.values()]) if sounds else -20
    track, scenes, now, scene_no = wav.quiet(rate, number('lead', .5)), [], None, 0
    problems, sources = [], set()
    seconds = lambda: len(track) / rate; slots, starts, total = original(s, meta) if meta.get('fit') else ({}, [], 0); speed, late = {}, None
    if slots:                                                       # how much faster a translated step has to be
        for step in s.steps:
            mine = [i for i, x in enumerate(plan) if x[0] is step and x[2] and chosen[x[2].key]]
            if mine: speed[step.id] = min(FASTEST, max(1.0, sum((len(sounds[plan[i][2].key][0]) / sounds[plan[i][2].key][1] if plan[i][2] else 0) + ((plan[i][3] or .15) if i < mine[-1] else 0) for i in range(mine[0], mine[-1] + 1)) / max(.5, slots[step.id][1] - .12)))
        many = [x for x in speed.values() if x > 1.005]; print(f'Fitted to the original: {len(speed) - len(many)} steps as they are' + (f', {len(many)} up to {max(many) * 100 - 100:.0f} percent faster' if many else ''))
    for n, (step, first, piece, pause) in enumerate(plan):
        if first:
            new = step.scene != scene_no
            if n and not slots: track.extend(wav.quiet(rate, gap_scene if new else gap_step))
            if new:
                scene_no = step.scene
                scenes.append({'title': s.scenes[scene_no - 1].title, 'start': starts[len(scenes)] if slots else 0.0 if len(scenes) == 0 else round(seconds() - min(.45, gap_scene / 2), 3), 'steps': []})
            now = {'id': step.id, 'start': None, 'end': None, 'text': step.shown, 'words': []}; scenes[-1]['steps'].append(now)
        elif piece and plan[n - 1][3] is None:                 # a new mood inside one paragraph
            before = plan[n - 1][2]; track.extend(wav.quiet(rate, .22 if before and re.search(r'[.!?:]["\')]*$', before.spoken) else .05))
        if piece and slots and now['start'] is None:
            wait = slots[step.id][0] - seconds(); track.extend(wav.quiet(rate, max(0, wait)))
            if wait < -.25 and late: problems.append({'step': late, 'problem': f'{-wait:.1f} s too long for the picture. Say it shorter', 'text': next(x.spoken for x in s.steps if x.id == late)})
        if piece:
            t = chosen[piece.key]
            if not t: problems.append({'step': step.id, 'problem': 'no recording', 'text': piece.spoken}); continue
            a, r = sounds[piece.key]; quick = speed.get(step.id, 1); a = wav.fade(wav.gain(wav.faster(wav.resample(a, r, rate), rate, quick), level - wav.speech_level(a, r)), rate); at = seconds(); track.extend(a); late = step.id
            now['start'] = round(at, 3) if now['start'] is None else now['start']; now['end'] = round(seconds(), 3)
            english = (language or 'en').lower().startswith('en')
            for x in ([] if t.get('picked') else piece.problems(t, usual, english)): problems.append({'step': step.id, 'take': t['number'], 'problem': x, 'text': piece.spoken})
            words, source = (timing.align(piece.words, t['words']), 'service') if t.get('words') else (None, '')
            if not words and t.get('heard_words'): words, source = timing.align(piece.words, t['heard_words']), 'recognizer'
            if not words: words, source = timing.estimate(piece.words, .04, t['seconds'] - .1), 'estimate'
            sources.add(source); now['words'] += [(w, round(at + b / quick, 3), round(at + e / quick, 3)) for w, b, e in words]
        if pause and not (slots and (now['start'] is None or n + 1 == len(plan) or plan[n + 1][1])):
            track.extend(wav.quiet(rate, pause))
            if now['start'] is None: now['start'] = round(seconds(), 3); now['end'] = now['start']
    track.extend(wav.quiet(rate, max(.05, total - seconds()) if slots else number('tail', 1.2)))
    out.mkdir(parents=True, exist_ok=True); raw = out / 'narration.raw.wav'; wav.write(raw, track, rate)
    wav.master(raw, out / 'narration.wav', number('lufs', -16)); raw.unlink()
    last = 0.0
    for x in (x for scene in scenes for x in scene['steps']):       # a step without a recording gets a place, but no time
        if x['start'] is None: x['start'] = x['end'] = last
        last = x['end']
    for i, x in enumerate(scenes): x['duration'] = round((scenes[i + 1]['start'] if i + 1 < len(scenes) else seconds()) - x['start'], 3)
    whole = not any(x['problem'] == 'no recording' for x in problems)
    result = {'title': s.title, 'made_from': s.mark if whole else 'unfinished', 'voice': who, 'audio': 'narration.wav', 'duration': round(seconds(), 3), 'word_times': 'exact' if sources <= {'service', 'recognizer'} else 'estimated', 'scenes': scenes, 'problems': problems}
    (out / 'narration.json').write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')
    return result


def report(result, out: Path, spent=None):
    m = wav.loudness(out / 'narration.wav')
    print(f'{out / "narration.wav"}: {clock(result["duration"])} min, {len(result["scenes"])} scenes, {sum(len(x["steps"]) for x in result["scenes"])} steps, {m["lufs"]:.1f} LUFS, peak {m["peak"]:.1f} dB' + (f', spent {money(spent)}' if spent else ''))
    print(f'{out / "narration.json"}: word times are {result["word_times"]}' + ('' if result['word_times'] == 'exact' else '. Install a speech recognizer for exact captions (voice.py doctor)'))
    missing = [x['step'] for x in result['problems'] if x['problem'] == 'no recording']; listen_to = [x for x in result['problems'] if x['problem'] != 'no recording']
    if missing: print(f'Not finished: {len(missing)} piece(s) are not spoken yet, in step {", ".join(dict.fromkeys(missing))}'[:300] + '\n  "voice.py speak SCRIPT" orders only what is missing')
    if listen_to:
        print(f'{len(listen_to)} place(s) to listen to (names and foreign words can be false alarms):')
        for x in listen_to[:20]: print(f'  step {x["step"]}, take {x.get("take", "-")}: {x["problem"]}\n      script: "{x["text"][:110]}"')
        print('  voice.py redo SCRIPT STEP makes a new take, voice.py pick SCRIPT STEP TAKE keeps an old one.')


def open_script(args):
    s = scripts.load(args.script, style=getattr(args, 'style', None)); here = s.path.parent; p, model, voice = setup(s.meta, args)
    out = Path(args.out) if getattr(args, 'out', None) else here / 'build'; plan = pieces_of(s, p, model, voice, here / 'takes')
    return s, p, model, voice, here / 'takes', out, plan


OWN = 'own recording'
def name_of(p, model, voice): return ' / '.join(x for x in (p.name, model, voice) if x)


def price_of(todo, p, model, batch=False):
    """Dollars for pieces that are not spoken yet. None when a service does not tell its prices."""
    signs = lambda x: len(re.findall('[' + scripts.CJK + ']', x.spoken))        # one of them takes as long as three letters
    each = [p.price(model, p.size(x.text, model), (x.letters + 2 * signs(x)) / 12.5) for x in todo]
    return None if None in each else sum(each) * (.5 if batch else 1)


# ---- commands ----
def cmd_speak(args, only=None, extra=False):
    s, p, model, voice, folder, out, plan = open_script(args); language = p.settings.get('language') or 'en'
    pieces = list({x[2].key: x[2] for x in plan if x[2]}.values())
    want = only or (set(args.only.split(',')) if getattr(args, 'only', None) else None)
    if want and not want <= {x.id for x in s.steps}: raise SystemExit(f'No such step: {", ".join(sorted(want - {x.id for x in s.steps}))}. Steps are written as scene.step, for example 2.3')
    todo = [x for x in pieces if (extra or not x.takes()) and (not want or x.step.id in want)]
    price = price_of(todo, p, model, getattr(args, 'batch', False)); blind = price is None and todo; price = price or 0
    print(f'{p.name}, {model}, voice {voice or "from the sample" if p.settings.get("sample") else voice or "default"}: {len(pieces)} pieces, {len(todo)} new' + (f', about {money(price)}' if price else ''))
    if price > args.max_dollars: raise SystemExit(f'That is more than the limit of ${args.max_dollars:g}. Raise it with --max-dollars if this is fine')
    if blind: print('I do not know the price of this service, so --max-dollars cannot watch it. Look at its website')
    waiting = {k for o in open_orders(folder).values() for k in o['keys']}
    if not getattr(args, 'batch', False) and not extra and waiting & {x.key for x in todo}: raise SystemExit(f'{len(waiting & {x.key for x in todo})} of these pieces are already ordered at half price. Collect them: the same command with --batch. Or delete {folder / "orders.json"}, and they are ordered and paid again')
    if len(todo) > 1 and not listen.engine() and not args.no_check: print('No speech recognizer found, so the words are not checked. See: voice.py doctor')
    spent, lost, made, english = 0.0, 0, [], language.lower().startswith('en')
    if todo or getattr(args, 'batch', False) and open_orders(folder):
        if getattr(args, 'batch', False):
            if not getattr(p, 'batches', False): raise SystemExit(f'{p.name} has no batch orders here. Only Gemini has them')
            made, cost, lost = batch(todo, p, model, voice, folder)
        else: made, cost, lost = record(todo, p, model, voice, plan, args.jobs)
        spent += cost
        for x, n in made if extra else []: x.pick(n)                          # the take you asked for is used until you pick another
    if not args.no_check and listen.engine():                               # also older takes, from the time before there was a recognizer
        unheard = [(x, t['number']) for x in pieces if x.spoken and (not want or x.step.id in want) for t in x.takes() if 'wrong' not in t]; old = len(unheard) - len(made)
        if old > 0: print(f'{old} older take(s) were never checked, so I listen to them now')
        check(unheard, language)
    usual = takes.usual_pace(pieces)
    while not args.no_check and listen.engine() and not extra:              # try again where the words are wrong
        bad = [x for x in pieces if (not want or x.step.id in want) and x.takes() and len(x.takes()) < args.takes and not (x.folder / 'pick').exists() and x.problems(x.chosen(usual), usual, english)]
        if not bad or p.name == 'system': break
        if spent + (price_of(bad, p, model) or 0) > args.max_dollars: print(f'{len(bad)} piece(s) did not sound right. Another try would pass the limit of ${args.max_dollars:g}, so they stay'); break
        print(f'{len(bad)} piece(s) did not sound right, trying again'); made, cost, _ = record(bad, p, model, voice, plan, args.jobs, first=False); spent += cost; check(made, language)
        if not made: break
    if lost: print(f'{lost} piece(s) are missing. Run the same command again: only the missing ones are made')
    report(join(s, plan, out, s.meta | p.settings, usual, language, name_of(p, model, voice)), out, spent)
    return 1 if lost else 0


def cmd_redo(args):
    return cmd_speak(args, {args.step}, extra=True)


def cmd_pick(args):
    s, p, model, voice, folder, out, plan = open_script(args); mine = [x[2] for x in plan if x[2] and x[2].step.id == args.step]
    part = args.part or 1
    if not mine or part > len(mine): raise SystemExit(f'There is no step {args.step}' + (f', part {part}' if args.part else ''))
    if len(mine) > 1 and not args.part: raise SystemExit(f'Step {args.step} was spoken in {len(mine)} parts, one per mood. Say which: --part 1 to {len(mine)}')
    mine[part - 1].pick(args.take)
    report(join(s, plan, out, s.meta | p.settings, takes.usual_pace([x[2] for x in plan if x[2]]), p.settings.get('language') or 'en', name_of(p, model, voice)), out)


def cmd_review(args):
    s, p, model, voice, folder, out, plan = open_script(args); usual = takes.usual_pace([x[2] for x in plan if x[2]]); rows = []
    for step, _, piece, _ in plan:
        if not piece: continue
        c = piece.chosen(usual); tt = ''
        for t in piece.takes():
            bad = piece.problems(t, usual); src = os.path.relpath(t['file'], out).replace(os.sep, '/')
            tt += f'<div class="take{" on" if c and t["number"] == c["number"] else ""}"><b>Take {t["number"]}</b><audio controls preload="metadata" src="{html.escape(src)}"></audio><span>{html.escape("; ".join(bad)) or ("words are right" if "wrong" in t else "not checked")}</span></div>'
        rows.append(f'<section><h2>{step.id}</h2><p>{html.escape(piece.spoken)}</p><p class="d">{html.escape(" / ".join(d for d in piece.directions if d) or "no direction")}</p>{tt or "<p>Not spoken yet</p>"}</section>')
    page = '<!doctype html><html lang="en"><meta charset="utf-8"><title>Takes</title><style>body{font:16px/1.5 system-ui;max-width:860px;margin:40px auto;padding:0 20px;color:#1c1b1a;background:#fbfaf8}section{border-top:1px solid #ddd8d0;padding:18px 0}h2{margin:0;font-size:15px}p{margin:4px 0}.d{color:#6b665f}.take{display:flex;gap:14px;align-items:center;padding:6px 10px;border-radius:8px;margin-top:6px}.on{background:#e7f0e6}.take b{width:60px}.take span{color:#6b665f;font-size:14px}</style>' \
        + f'<h1>{html.escape(s.title)}</h1><p>The green take is used. To change it: <code>voice.py pick {html.escape(str(args.script))} STEP TAKE</code></p>' + ''.join(rows)
    out.mkdir(parents=True, exist_ok=True); f = out / 'takes.html'; f.write_text(page, encoding='utf-8'); print(f)


def cmd_estimate(args):
    s = scripts.load(args.script); names = providers.NAMES if args.all else [None]; print(f'{s.title}: {len(s.scenes)} scenes, {len(s.steps)} steps, {sum(len(x.words) for x in s.steps)} words, about {clock(s.seconds)} min')
    for n in names:
        a = argparse.Namespace(**{**vars(args), 'provider': n or args.provider, 'voice': args.voice or 'x'})
        if n in ('openai-compatible',): continue
        try:
            p, model, voice = setup(s.meta, a); plan = pieces_of(s, p, model, voice, s.path.parent / 'takes'); letters = sum(len(x[2].text) for x in plan if x[2])
            print(f'  {p.name:18} {model:32} {letters} letters, {len([x for x in plan if x[2]])} requests, about {money(price_of([x[2] for x in plan if x[2]], p, model))}')
        except (SystemExit, web.ServiceError) as e: print(f'  {n}: {e}')


def cmd_lint(args):
    s = scripts.load(args.script); found = scripts.advice(s); print(f'{s.title}: {len(s.scenes)} scenes, {len(s.steps)} steps, about {clock(s.seconds)} min')
    for line, level, text in found: print(f'  line {line}  {level.upper():4}  {text}')
    print('Nothing to fix' if not any(x[1] == 'fix' for x in found) else f'{sum(x[1] == "fix" for x in found)} to fix, {sum(x[1] == "look" for x in found)} to look at')
    return 1 if any(x[1] == 'fix' for x in found) else 0


def cmd_say(args):
    s = scripts.parse(f'[{args.direction}] {args.text}' if args.direction else args.text, course=scripts.read_course(Path.cwd()), lexicon=scripts.read_lexicon(Path.cwd()), force={'style': args.style}); p, model, voice = setup(s.meta, args)
    plan = pieces_of(s, p, model, voice, Path(args.out).parent / 'takes'); track, rate, cost = None, 48000, 0.0; Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    for step, first, piece, pause in plan:
        if piece:
            t = p.speak(piece.passages, voice, model); a = wav.fade(wav.resample(wav.trim(t.samples, t.rate)[0], t.rate, rate), rate); cost += t.dollars or 0
            if track is None: track = a
            else: track.extend(wav.quiet(rate, .2)); track.extend(a)
        if pause and track is not None: track.extend(wav.quiet(rate, pause))
    if track is None: raise SystemExit('There is nothing to say')
    raw = Path(args.out).with_suffix('.raw.wav'); wav.write(raw, track, rate); wav.master(raw, args.out, scripts.number(s.meta, 'lufs', -16)); raw.unlink()
    try: heard = listen.hear([args.out], p.settings.get('language') or 'en')[0]['text'] if listen.engine() and not args.no_check else ''
    except SystemExit as e: heard = f'not checked. {e}'
    print(f'{args.out}: {len(track) / rate:.1f} s, {p.name}, {model}, voice {voice}, {money(cost)}' + (f'\n  heard: {heard}' if heard else ''))


def cmd_compare(args):
    """The same text by several voices, in random order and equally loud. You judge without knowing which is which."""
    text = scripts.read(args.text) if len(args.text) < 250 and os.path.isfile(args.text) else args.text; out = Path(args.out); out.mkdir(parents=True, exist_ok=True); entries = []
    for w in args.with_:
        name, rest = (w.split(':', 1) + [''])[:2]; model, voice = rest.rsplit('|', 1) if '|' in rest else ('', rest)
        s = scripts.parse(text, course={k: v for k, v in scripts.read_course(Path.cwd()).items() if k in ('language', 'style')}); a = argparse.Namespace(provider=name, model=model or None, voice=voice or None, set=args.set)
        p, model, voice = setup(s.meta, a); track, cost = wav.quiet(48000, .1), 0.0
        for step, first, piece, pause in pieces_of(s, p, model, voice, out / 'takes'):
            if piece: t = p.speak(piece.passages, voice, model); track.extend(wav.fade(wav.resample(wav.trim(t.samples, t.rate)[0], t.rate, 48000), 48000)); track.extend(wav.quiet(48000, .3)); cost += t.dollars or 0
            if pause: track.extend(wav.quiet(48000, pause))
        entries.append((f'{p.name}, {model}, {voice or "default voice"}, {money(cost)}', track)); print('  made:', entries[-1][0])
    random.shuffle(entries); rows = ''; key = {}
    for letter, (label, track) in zip('ABCDEFGHIJKLMNOP', entries):
        raw = out / f'{letter}.raw.wav'; wav.write(raw, track, 48000); wav.master(raw, out / f'{letter}.wav'); raw.unlink(); key[letter] = label
        rows += f'<section><h2>Voice {letter}</h2><audio controls src="{letter}.wav"></audio><p class="k" hidden>{html.escape(label)}</p></section>'
    (out / 'listen.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>Blind listening test</title><style>body{font:17px/1.5 system-ui;max-width:640px;margin:50px auto;padding:0 20px;background:#fbfaf8;color:#1c1b1a}section{border-top:1px solid #ddd8d0;padding:14px 0}audio{width:100%}button{font:inherit;padding:10px 18px;border:1px solid #1c1b1a;background:none;border-radius:8px;cursor:pointer}</style>'
        '<h1>Which voice would you listen to for an hour?</h1><p>All voices are equally loud. Decide first, then look at the names.</p>' + rows + '<button onclick="document.querySelectorAll(\'.k\').forEach(x=>x.hidden=false);this.remove()">Show the names</button>', encoding='utf-8')
    (out / 'key.json').write_text(json.dumps(key, indent=1, ensure_ascii=False), encoding='utf-8'); print(out / 'listen.html')


def cmd_use(args):
    """A human recording takes the place of the AI voice. Sentences that were said several times are cut down to the last good try."""
    import passes
    s = scripts.load(args.script); out = Path(args.out) if args.out else s.path.parent / 'build'; language = s.meta.get('language') or 'en'; out.mkdir(parents=True, exist_ok=True)
    if not listen.engine(): raise SystemExit(listen.missing())
    number = lambda k, d: scripts.number(s.meta, k, d); rate, a = 48000, passes.together(args.recording); words = [w for x in s.steps for w in x.words]; first, at = {}, 0
    for x in s.steps: first[x.id] = at; at += len(x.words)
    ends = {first[x.id] + len(x.words) - 1 for x in s.steps}; step_of = {first[x.id] + i: x for x in s.steps for i in range(len(x.words))}; waits = {}
    for x in s.steps:                                               # [pause 2] in the script counts for a recording too
        k = first[x.id] - 1
        for p in x.parts:
            if isinstance(p, scripts.Pause): waits[k] = waits.get(k, 0) + p.seconds
            else: k += sum(1 for w in p.items if isinstance(w, scripts.Word))
    if args.whole: parts, problems = _whole(words, first, s, a, rate, language)
    else: c = passes.cut(words, ends, a, rate, language); passes.report(c, words); parts = c.parts; problems = [{'step': step_of[x].id, 'problem': 'not in the recording', 'text': ' '.join(w.shown for w in words[x:y + 1])} for x, y in c.missing]
    ps = passes.pieces(a, rate); room = lambda seconds: passes.room(a, rate, ps, seconds); level = statistics.median([wav.speech_level(a[int(p.start * rate):int(p.end * rate)], rate) for p in parts])
    holes = wav.pauses(passes.smooth(a, rate), .9); track, times, last = (array.array('h') if args.whole else room(number('lead', .5))), {}, None
    for p in parts:
        x = step_of[p.first]
        if last and not args.whole:                                 # the pause before this part: as it was, but neither endless nor missing
            new = x.scene != step_of[last.last].scene; near = last.end < p.start and abs(p.start - last.end - p.before) < .05; wait = sum(v for k, v in waits.items() if last.last <= k < p.first)
            usual = number('scene_gap', .9) if new else number('step_gap', .45) if step_of[last.last] is not x else .25; gap = min(max(p.before, usual * .6), 1.6 if new else .9) if near else usual
            track.extend(room(wait + gap))
        spans, b = [], p.start - (0 if args.whole else min(.06, p.before / 2))
        for u, v in [] if args.whole else holes:                                # a long stop in the middle of a sentence
            if p.start < u and v < p.end: spans.append((b, u + .2)); b = v - .2
        spans.append((b, p.end + (0 if args.whole else min(.12, p.after / 2)))); where = []
        for u, v in spans:
            bit = a[int(u * rate):int(v * rate)]; where.append((u, v, len(track) / rate)); track.extend(bit if args.whole else wav.fade(wav.gain(bit, max(-4, min(4, level - wav.speech_level(bit, rate)))), rate))
        def moved(t): u, v, at = next((w for w in where if t <= w[1]), where[-1]); return at + max(0, min(v, t) - u)
        for (w, b, e), k in zip(timing.align(words[p.first:p.last + 1], p.heard) or [], [k for k in range(p.first, p.last + 1) if words[k].shown]): times[k] = (w, moved(b), moved(e))
        last = p
    if not args.whole: track.extend(room(number('tail', 1.2)))
    raw = out / 'narration.raw.wav'; wav.write(raw, track, rate); wav.master(raw, out / 'narration.wav', number('lufs', -16)); raw.unlink(); total, scenes = len(track) / rate, []
    for scene in s.scenes:
        steps = []
        for x in scene.steps:
            w = [times[k] for k in range(first[x.id], first[x.id] + len(x.words)) if k in times]; at = steps[-1]['end'] if steps else scenes[-1]['steps'][-1]['end'] if scenes else 0.0
            steps.append({'id': x.id, 'start': round(w[0][1] if w else at, 3), 'end': round(w[-1][2] if w else at, 3), 'text': x.shown, 'words': [(t, round(b, 3), round(e, 3)) for t, b, e in w]})
        scenes.append({'title': scene.title, 'start': 0.0 if not scenes else round(max(scenes[-1]['steps'][-1]['end'], steps[0]['start'] - .45), 3), 'steps': steps})
    for i, x in enumerate(scenes): x['duration'] = round((scenes[i + 1]['start'] if i + 1 < len(scenes) else total) - x['start'], 3)
    result = {'title': s.title, 'made_from': s.mark, 'voice': OWN, 'audio': 'narration.wav', 'duration': round(total, 3), 'word_times': 'exact', 'scenes': scenes, 'problems': problems}
    (out / 'narration.json').write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8'); print(f'The recording had {clock(len(a) / rate)} min'); report(result, out)


def _whole(words, first, s, a, rate, language):
    """The recording is already cut: nothing is moved, only the words are found."""
    import passes
    from words import difference, said
    with tempfile.TemporaryDirectory() as tmp: wav.write(Path(tmp) / 'a.wav', a, rate); heard = listen.hear([Path(tmp) / 'a.wav'], language)[0]
    times = timing.align(words, heard['words'])
    if not times: raise SystemExit('The recording and the script have too little in common. Is it the right file?')
    n, where = difference(' '.join(w.spoken for w in words), said(heard['text'], words))
    if n > 5: print(f'You said {n} letters differently from the script. Captions follow the script, so compare: ' + '; '.join(where[:8]))
    return [passes.Part(0, len(words) - 1, 0.0, len(a) / rate, heard['words'], 0, 0)], []


def cmd_sample(args):
    """Is this recording good enough for a clone?"""
    if args.out and Path(args.out).resolve() == Path(args.recording).resolve(): raise SystemExit('Give the sample another name. The recording stays as it is')
    a, rate = wav.read(args.recording); start = sum(float(x) * 60 ** i for i, x in enumerate(reversed(args.start.split(':'))))
    if start: a = a[int(start * rate):int((start + args.seconds + 3) * rate)]
    if not a: raise SystemExit(f'The recording is shorter than {args.start}')
    e = sorted(wav.levels(a, rate)); talk, floor = wav.speech_level(a, rate), e[len(e) // 20] if e else -120
    long = len(a) / rate; peak = max(max(a, default=0), -min(a, default=0)) / 32768; clipped = sum(1 for v in a if abs(v) > 32700); quiet = sum(1 for v in e if v < max(e) - 35) / max(1, len(e)); notes = []
    print(f'{args.recording}: {long:.1f} s, {rate} Hz, speech {talk:.0f} dB, background {floor:.0f} dB, {quiet * 100:.0f}% pauses')
    if long < 10: notes.append('Too short. Every service wants at least 10 seconds')
    if talk - floor < 30 and quiet > .03: notes.append(f'Noisy: the background is only {talk - floor:.0f} dB quieter than the voice, 40 or more is good. Record in a quieter room rather than cleaning it: clones copy the traces of noise removal')
    if clipped > 5: notes.append(f'Distorted in {clipped} places. Turn the microphone down and record again')
    if talk < -35: notes.append('Very quiet. Speak closer to the microphone, a hand width away')
    if rate < 24000: notes.append(f'{rate} Hz is telephone quality. Record with 44100 or 48000 Hz')
    if quiet > .45: notes.append('Almost half of it is silence. Speak without long pauses')
    for n in notes: print('  LOOK ', n)
    if not notes: print('  Good for an instant clone. Lengths: Gemini 10 to 30 s, Inworld 10 to 30 s, Fish about 30 s, Cartesia 10 to 60 s, HeyGen about 60 s, ElevenLabs 60 to 120 s')
    if args.out:
        a, _ = wav.trim(a, rate, .1, .25); cut = [g for g in wav.gaps(a, rate, .25) if g[0] <= args.seconds]
        if len(a) / rate > args.seconds and cut: a = a[:int((cut[-1][0] + min(.25, (cut[-1][1] - cut[-1][0]) / 2)) * rate)]      # end in a pause, not inside a word
        wav.write(args.out, wav.gain(wav.fade(a, rate), -20 - wav.speech_level(a, rate)), rate); print(f'{args.out}: {len(a) / rate:.1f} s' + (f'\n  says: {listen.hear([args.out], args.language)[0]["text"]}' if listen.engine() else ''))


def cmd_consent(args):
    """Google wants the speaker to read one fixed sentence. It comes from Google's page, so that it is always the valid one."""
    page = web.request('https://aistudio.google.com/docs/voice-replication.md')[0].decode(errors='replace')
    rows = [(m[1].strip('* '), m[2], m[3].strip()) for m in re.finditer(r'^\|([^|\n]+)\|\s*`([a-z]{2,3}-[A-Z]{2})`\s*\|([^|\n]+)\|', page, re.M)]
    if not rows: raise SystemExit('I could not find the sentences. Look here: https://aistudio.google.com/docs/voice-replication')
    hit = [r for r in rows if r[1].lower().startswith(args.language.lower())]
    if not hit: raise SystemExit('Languages: ' + ', '.join(f'{r[1]} {r[0]}' for r in rows))
    print(f'{hit[0][0]}, for Gemini. The person whose voice is cloned reads this aloud, word for word:\n\n  {hit[0][2]}\n\nRecord it in the same session, room and mood as the sample. For other services keep a signed note: see references/consent-and-disclosure.md')


def cmd_clone(args):
    p, model, voice = setup({}, argparse.Namespace(provider=args.provider, model=None, voice='x', set=args.set))
    if not p.clones: raise SystemExit(f'{p.name} cannot clone here')
    if not args.i_have_consent: raise SystemExit('Clone only your own voice, or a voice whose owner agreed in writing to this use. If that is so, add --i-have-consent')
    for f in (args.sample, args.consent):
        if f and not Path(f).is_file(): raise SystemExit(f'No such file: {f}')
    v = p.clone(args.sample, args.name, args.transcript or '', args.language, args.consent)
    print(f'The voice is ready: {v}\nWrite it into course.txt next to your lessons:\n  provider = {p.name}\n  voice = {v.split()[0]}\nTreat the ID like a password when your account is shared: whoever has it and your key can speak with your voice.')


def cmd_doctor(args):
    ok = lambda x: 'yes' if x else 'no '
    print(f'Python {platform.python_version()}   ffmpeg {ok(wav.version() >= wav.OLDEST)}   speech recognizer: {listen.engine() or "none"}' + (f' ({listen.model_file().name})' if listen.engine() == 'whisper.cpp' else ''))
    try: wav.ffmpeg()
    except SystemExit as e: print(f'  {e}')
    if not listen.engine(): print('  ' + listen.missing().replace('\n', '\n  '))
    print('\nservice             key    clones  tested')
    for n in providers.NAMES:
        p = providers.get(n); print(f'{n:18}  {"-   " if not p.keys else ok(p.has_key()) + " "}   {ok(p.clones)}     {p.tested}')
    if args.provider:
        p = providers.get(args.provider)
        if p.keys and not p.has_key(): print(f'\nNo key for {p.name}. Get one: {p.signup}\n{keys.how_to_store(p.name, p.keys)}')


def cmd_voices(args):
    p = providers.get(args.provider or os.environ.get('VOICE_PROVIDER') or 'system', {'base_url': args.base_url} if args.base_url else {})
    rows = p.voices(args.search or '', args.model or '')
    for v, about in rows[:args.limit]: print(f'{v}   {about}'.rstrip())
    print(f'{len(rows)} voices' + (f', showing {args.limit}. Narrow it with --search' if len(rows) > args.limit else ''))


def cmd_models(args):
    for m, about in providers.get(args.provider or 'openrouter', {'base_url': args.base_url} if args.base_url else {}).models(): print(f'{m:44} {about}')


def main():
    ap = argparse.ArgumentParser(prog='voice.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest='cmd', required=True, metavar='command')

    def add(name, run, text, *parts):
        c = sub.add_parser(name, help=text, description=text); c.set_defaults(run=run)
        if 'script' in parts: c.add_argument('script', help='script.md or its folder')
        if 'step' in parts: c.add_argument('step', help='scene.step, for example 2.3')
        if 'voice' in parts:
            c.add_argument('--provider', choices=providers.NAMES, metavar='SERVICE', help=', '.join(providers.NAMES)); c.add_argument('--model'); c.add_argument('--voice', help='name or ID of the voice')
            c.add_argument('--set', action='append', metavar='NAME=VALUE', help='a setting of the service, for example stability=0.4 or speed=1.05'); c.add_argument('--base-url', help='address of an openai-compatible server')
            c.add_argument('--sample', help='voice sample sent with every request (OpenRouter)'); c.add_argument('--sample-text', help='the exact words of the sample'); c.add_argument('--language'); c.add_argument('--style', help='direction for passages without one')
        if 'make' in parts:
            c.add_argument('--out', help='folder for the result, default: build next to the script'); c.add_argument('--takes', type=int, default=3, help='most tries for a piece whose words are wrong'); c.add_argument('--no-check', action='store_true', help='do not listen to the result')
            c.add_argument('--max-dollars', type=float, default=5, help='stop before spending more than this'); c.add_argument('--jobs', type=int, default=0, help='requests at the same time')
        return c
    c = add('doctor', cmd_doctor, 'what is installed and which keys are found'); c.add_argument('--provider', choices=providers.NAMES)
    c = add('voices', cmd_voices, 'the voices of a service', 'voice'); c.add_argument('--search'); c.add_argument('--limit', type=int, default=40)
    add('models', cmd_models, 'the models of a service', 'voice')
    add('lint', cmd_lint, 'find things a voice stumbles over', 'script')
    c = add('estimate', cmd_estimate, 'length and price', 'script', 'voice'); c.add_argument('--all', action='store_true', help='compare all services')
    c = add('speak', cmd_speak, 'make the narration', 'script', 'voice', 'make'); c.add_argument('--only', help='steps, for example 2.3,2.4'); c.add_argument('--batch', action='store_true', help='half price, may take hours (Gemini)')
    add('redo', cmd_redo, 'one more take of a step', 'script', 'step', 'voice', 'make')
    c = add('pick', cmd_pick, 'use a certain take', 'script', 'step', 'voice'); c.add_argument('take', type=int); c.add_argument('--part', type=int, help='when the mood changes inside the step'); c.add_argument('--out')
    add('review', cmd_review, 'a page to listen to all takes', 'script', 'voice', 'make')
    c = add('use', cmd_use, 'use your own recording as narration, repeated sentences are cut out', 'script'); c.add_argument('recording', nargs='+', help='sound or video in which you speak the script. Several files are read as one, in this order'); c.add_argument('--whole', action='store_true', help='cut nothing, the recording is finished'); c.add_argument('--out')
    c = add('say', cmd_say, 'speak one line', 'voice'); c.add_argument('text'); c.add_argument('-o', '--out', default='line.wav'); c.add_argument('--direction'); c.add_argument('--no-check', action='store_true')
    c = add('compare', cmd_compare, 'a blind listening test'); c.add_argument('text', help='the text, or a file with it'); c.add_argument('--with', dest='with_', action='append', required=True, metavar='SERVICE[:[MODEL|]VOICE]'); c.add_argument('--set', action='append'); c.add_argument('--out', default='compare')
    c = add('sample', cmd_sample, 'check a recording for cloning'); c.add_argument('recording'); c.add_argument('-o', '--out'); c.add_argument('--from', dest='start', default='0', help='where to begin, for example 1:20, if you cut the sample out of an old video'); c.add_argument('--seconds', type=float, default=30, help='length of the sample, it ends in the pause before that'); c.add_argument('--language', default='en')
    c = add('consent', cmd_consent, 'the sentence Gemini wants the speaker to read'); c.add_argument('--language', default='en-US')
    c = add('clone', cmd_clone, 'make a voice from a sample'); c.add_argument('--provider', required=True, choices=providers.NAMES); c.add_argument('--sample', required=True); c.add_argument('--name', required=True)
    c.add_argument('--consent', help='recording of the consent sentence (Gemini)'); c.add_argument('--transcript', help='the exact words of the sample'); c.add_argument('--language', default='en-US'); c.add_argument('--i-have-consent', action='store_true'); c.add_argument('--set', action='append')
    args = ap.parse_args()
    try: return args.run(args) or 0
    except web.ServiceError as e: raise SystemExit(f'The service refused: {e}') from None
    except KeyboardInterrupt: raise SystemExit('Stopped. Finished takes are saved') from None


if __name__ == '__main__': sys.exit(main())
