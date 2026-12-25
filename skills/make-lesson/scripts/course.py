#!/usr/bin/env python3
"""Keeps a course together: the order of the lessons, what is missing, what is out of date, and one command that makes it.

    course.py doctor                        is everything here that the whole way needs?
    course.py new my-course/                outline.md to fill in, then a folder with a first script for every lesson
    course.py status my-course/             what every lesson still needs
    course.py build my-course/              voice, check and video for every lesson, only what is missing or has changed
    course.py pack my-course/ -o upload/    the finished files with clear names, for every platform

A single lesson folder works too.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import io
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
NEEDED = {'voiceover': 'voice.py', 'slides': 'slides.py', 'edit-video': 'video.py'}
for name, program in NEEDED.items():
    if not (SKILLS / name / 'scripts' / program).is_file(): raise SystemExit(f'The skill "{name}" must be installed next to this one: {SKILLS / name} is missing')
    sys.path.insert(0, str(SKILLS / name / 'scripts'))
import files
import footage
import privacy
import voice
import wav
from deck import Lesson

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, 'reconfigure'): stream.reconfigure(encoding='utf-8', errors='replace')

SKIP = {'build', 'takes', 'footage', 'run', 'demos', 'materials', 'node_modules'}
TAKEN = SKIP | {'con', 'prn', 'aux', 'nul'}                       # Windows does not allow the last four
OPEN = re.compile(r'(?m)^(?:##? |title: *|\[[^\]\n]*\] *)?\.\.\. *$')              # a place that is still to be filled in


# ---- the order: outline.md, or the names of the folders ----
class Item:
    def __init__(self, section, title, folder, number, minutes=0.0): self.section, self.title, self.folder, self.number, self.planned = section, title, folder, number, minutes

    @property
    def label(self): return f'{self.number[0]}.{self.number[1]}' if self.section else str(self.number[1])


def slug(t): return re.sub(r'[\W_]+', '-', t.lower()).strip('-')[:60].strip('-')
def natural(p): return [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', p.name.lower())]


def folders(d: Path, deep=3) -> list:
    if (d / 'script.md').is_file() or (d / 'slides.html').is_file(): return [d]
    return [x for s in sorted(d.iterdir(), key=natural) if deep and s.is_dir() and s.name not in SKIP and s.name[0] != '.' for x in folders(s, deep - 1)]


def outline(root: Path) -> list:
    """[(section, lesson, goal, minutes)] from the tables in outline.md"""
    f = root / 'outline.md'; lines = re.sub(r'<!--.*?-->', '', files.read(f), flags=re.S).splitlines() if f.is_file() else []; out, section = [], ''; line_of = re.compile(r'^\s*\|[\s:|-]+\|?\s*$')
    for i, l in enumerate(lines):
        if l.startswith('## '): section = re.split(r'[::] ', l[3:])[0].strip()
        elif l.lstrip().startswith('|') and not line_of.match(l) and not (i + 1 < len(lines) and line_of.match(lines[i + 1])):
            cells = [c.strip() for c in l.strip().strip('|').split('|')]; m = next((float(x.replace(',', '.')) for x in cells[2:] if re.fullmatch(r'\d+([.,]\d+)?', x)), 0.0)
            if cells[0] and '...' not in cells[0]: out.append((section, cells[0], cells[1] if len(cells) > 1 else '', m))
    return out


def title_of(d: Path) -> str: m = re.search(r'(?m)^title:\s*(.+)$', files.read(d / 'script.md')) if (d / 'script.md').is_file() else None; return m[1].strip('"\' ') if m else ''


def matched(rows: list, have: list) -> list:
    """The folder of every line in outline.md, or None. The whole title counts first, because "C", "C++" and "C#" would have the same folder name."""
    even = lambda t: ' '.join(t.lower().split()); titles = {d: title_of(d) for d in have}; free, out = list(have), [None] * len(rows)
    for fits in (lambda s, t, d: even(titles[d]) == even(t) and slug(s) and (slug(d.name) == f'{slug(t)}-{slug(s)}' or slug(d.parent.name) == slug(s)), lambda s, t, d: even(titles[d]) == even(t), lambda s, t, d: slug(d.name) == slug(t), lambda s, t, d: slug(titles[d]) == slug(t)):
        for i, (s, t, _, _) in enumerate(rows):
            if out[i] is None: out[i] = next((d for d in free if fits(s, t, d)), None); free = [d for d in free if d != out[i]]
    return out


def place(root: Path, section, title, used) -> Path:
    """A folder for a new lesson that takes nothing from another one."""
    name = slug(title) or 'lesson'; name += '-lesson' if name in TAKEN else ''; tries = [name, *([f'{name}-{slug(section)}'] if slug(section) else []), *(f'{name}-{n}' for n in range(2, 1000))]
    return next(d for d in (root / t for t in tries) if d not in used and not (d / 'script.md').exists() and (d.is_dir() or not d.exists()))


def lessons(root: Path) -> tuple:
    """([Item], folders that outline.md does not name)"""
    if not root.is_dir(): raise SystemExit(f'{root} is not a folder')
    have = folders(root); rows = outline(root)
    if have == [root]: return [Item('', Lesson(root).title, root, (1, 1))], []
    if rows:
        out, section, a, b = [], None, 0, 0
        for (s, title, _, minutes), d in zip(rows, matched(rows, have)):
            if s != section: section, a, b = s, a + 1, 0
            b += 1; out.append(Item(s, title, d, (a, b), minutes))
        return out, [d for d in have if d not in {x.folder for x in out}]
    out, section, a, b = [], None, 0, 0
    for d in have:
        s = '' if d.parent == root else d.parent.name
        if s != section: section, a, b = s, a + 1, 0
        b += 1; out.append(Item(s, '', d, (a, b)))
    return out, []


# ---- what is there, and is it still right? ----
def look(item: Item) -> dict:
    """What a lesson has: ok, old (something it was made from has changed), draft, or - for nothing."""
    out = dict(script='-', voice='-', slides='-', video='-', minutes=item.planned, sure=False, by='', listen=0, why='', lesson=None); d = item.folder
    if not d: out['why'] = 'no folder yet'; return out
    try: l = out['lesson'] = Lesson(d)
    except SystemExit as e: out['script'], out['why'] = 'open', 'the script is not written yet' if 'holds no text' in str(e) else str(e); return out
    item.title = item.title or l.title
    if l.script: out['script'] = 'open' if OPEN.search(files.read(d / 'script.md')) else 'ok'; out['minutes'] = l.script.seconds / 60
    f = l.out / 'narration.json'
    if f.is_file():
        n = json.loads(f.read_text(encoding='utf-8')); out['by'], out['listen'] = n.get('voice', ''), len(n.get('problems', [])); heard = out['by'] == voice.OWN or not l.script or n.get('made_from', l.script.mark) == l.script.mark
        out['voice'] = 'ok' if l.timed and heard else 'old'
        if l.timed: out['minutes'], out['sure'] = l.duration / 60, True
    if l.text: a, b = len(l.sections), len(l.scenes); out['slides'] = 'ok' if a == b else f'{a} of {b}'
    v = l.out / 'lesson.mp4'
    if v.is_file():
        try: same = l.made_from('lesson.mp4') == l.mark()
        except (SystemExit, ValueError) as e: same, out['why'] = False, str(e)              # a picture that is missing, or a mistake in footage.json
        out['video'] = 'old' if not same or out['voice'] == 'old' or out['slides'] != 'ok' else 'draft' if footage.probe(v)['comment'] == 'draft' else 'ok'
    return out


def need(s: dict) -> str:
    """The next thing to do"""
    if s['script'] != 'ok': return 'write the script'
    if s['voice'] != 'ok': return ('record the new sentences, then voice.py use' if s['by'] == voice.OWN else 'build') if s['slides'] == 'ok' or s['voice'] == 'old' else 'voice and slides'
    if s['slides'] == '-': return 'make the slides'
    if s['slides'] != 'ok': return f'slides and scenes do not match: {s["slides"]}'
    return '' if s['video'] == 'ok' else 'build'


def minutes(m): s = round(m * 60); return f'{s // 60}:{s % 60:02d}' if s else '-'


def table(items, states):
    wide = max([len(x.title) for x in items] + [6]); wide = min(wide, 46); section = None; print(f'\n{"":7}{"lesson":{wide}}  {"min":>6}  script  voice  slides   video  next')
    for x, s in zip(items, states):
        if x.section != section and x.section: print(f'\n  {x.section}')
        section = x.section; t = x.title or (x.folder.name if x.folder else ''); t = t if len(t) <= wide else t[:wide - 1] + '…'
        print(f'{x.label:>5}  {t:{wide}}  {minutes(s["minutes"]) + ("" if s["sure"] or not s["minutes"] else "~"):>6}  {s["script"]:6}  {s["voice"]:5}  {s["slides"]:7}  {s["video"]:5}  {need(s)}')


def notes(items, states, extra):
    done = [s for s in states if s['video'] == 'ok']; print(f'\n{len(done)} of {len(items)} finished, {minutes(sum(s["minutes"] for s in states))} min in all' + ('' if all(s['sure'] for s in states) else ' (~ is an estimate)'))
    voices = {}
    for x, s in zip(items, states):
        if s['by']: voices.setdefault(s['by'], []).append(x.label)
    if len(voices) > 1:
        print('LOOK  not all lessons have the same voice:')
        for v, where in sorted(voices.items(), key=lambda p: -len(p[1])): print(f'      {v}: {", ".join(where[:8])}{" ..." if len(where) > 8 else ""}')
    for x, s in zip(items, states):
        if s['listen'] and s['voice'] == 'ok': print(f'LOOK  {x.label}: {s["listen"]} place(s) to listen to: voice.py review {x.folder}')
    for d in extra: print(f'LOOK  {d} is not in outline.md, so it is left out')


def found(course) -> tuple:
    items, extra = lessons(Path(course))
    if not items: raise SystemExit(f'No lessons in {course}. "course.py new {course}" makes them from outline.md')
    return items, extra


def cmd_status(args):
    items, extra = found(args.course)
    states = [look(x) for x in items]; table(items, states); notes(items, states, extra); return 0


# ---- a new course ----
FORM = '''# {title}
Before:            ...
After:             ...
Not in here:       ...
Final project:     ...
Needs:             ...

<!-- One table for each section, one line for each lesson. The order here is the order of the course: to move a lesson, move its line.
     Then run "course.py new" again. It makes a folder for every lesson that has none. How to plan: skill write-script, references/plan-a-course.md -->

## Start: ...
| Lesson | After it you can ... | Kind | Minutes | Free | Changes with |
|---|---|---|---|---|---|
| ... | ... | explain | 2 | yes | |
| ... | ... | do | 5 | | |

Quiz: ...
'''
SETTINGS = '''# What all lessons share. Take away the # to use a line. A lesson can say something else at the top of its script.md
title = {title}
language = en
# provider = gemini
# model =
# voice = Charon
# style = friendly, clear, like a colleague at the same desk
# theme = daylight
# lufs = -16
'''
SCRIPT = '''---
title: {title}
---
<!-- {goal} -->

## ...
> what is seen: ...

...
'''


def cmd_new(args):
    root = Path(args.course); root.mkdir(parents=True, exist_ok=True); title = args.title or root.resolve().name.replace('-', ' ').capitalize(); made = []
    for name, text in {'outline.md': FORM.format(title=title), 'course.txt': SETTINGS.format(title=title), 'pronunciation.txt': (SKILLS / 'voiceover' / 'assets' / 'pronunciation.txt').read_text(encoding='utf-8'), '.gitignore': 'build/\nprivate.txt\n.env*\n.DS_Store\n'}.items():
        if not (root / name).exists(): (root / name).write_text(text, encoding='utf-8'); made.append(name)
    rows = outline(root); items, _ = lessons(root) if rows else ([], []); used = {x.folder for x in items if x.folder}
    for x, (section, t, goal, m) in zip(items, rows):
        if x.folder: continue
        d = place(root, section, t, used); used.add(d); d.mkdir(exist_ok=True); (d / 'script.md').write_text(SCRIPT.format(title=t, goal=(f'After it you can {goal}. ' if goal and '...' not in goal else '') + (f'About {m:g} minutes.' if m else '')), encoding='utf-8'); made.append(d.name + '/')
    print(f'{root}: ' + (', '.join(made) if made else 'nothing new') + ('' if rows else f'\nFill in {root / "outline.md"}, then run this again: every lesson in it gets a folder')); return 0


# ---- everything that is missing ----
def run(name, *words) -> tuple:
    p = subprocess.run([sys.executable, str(SKILLS / name / 'scripts' / NEEDED[name]), *map(str, words)], capture_output=True, text=True, encoding='utf-8', errors='replace', env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
    return p.returncode, (p.stdout + p.stderr).strip()


def tell(what, text, code, folder: Path, most=8):
    (folder / 'build').mkdir(exist_ok=True)
    with (folder / 'build' / 'build.log').open('a', encoding='utf-8') as f: f.write(f'=== {what}\n{text}\n\n')
    lines = [l.strip() for l in text.splitlines() if l.strip()]; bad = [l for l in lines if re.search(r'\bFIX\b', l) or l.startswith('failed')] or (lines[-3:] if code else [])
    for l in bad[:most]: print(f'        {l[:220]}')


def price(folder) -> tuple:
    """(how many pieces are not spoken yet, dollars or None)"""
    with contextlib.redirect_stdout(io.StringIO()): _, p, model, _, _, _, plan = voice.open_script(argparse.Namespace(script=str(folder)))
    todo = list({x[2].key: x[2] for x in plan if x[2] and not x[2].takes()}.values()); return len(todo), voice.price_of(todo, p, model), p.name


def pick(items, only):
    if not only: return items
    want, keys = set(), [x.label for x in items]
    for part in (p.strip() for p in only.split(',')):
        found = [x for x in items if part in (x.label, x.folder and x.folder.name) or x.section and part == str(x.number[0])]; a, _, b = part.partition('-')
        if not found and a in keys and b in keys: found = items[keys.index(a):keys.index(b) + 1]
        if not found: raise SystemExit(f'There is no lesson "{part}". Write 2.3, a whole section 2, a range 2.1-2.4, or the name of a folder')
        want.update(id(x) for x in found)
    return [x for x in items if id(x) in want]


def cmd_build(args):
    items, extra = found(args.course); items = pick(items, args.only); states = [look(x) for x in items]; who = lambda x: f'{x.label} {x.title}'; left, speak = [], []
    for x, s in zip(items, states):
        if need(s) == 'write the script': left.append((x, s['why'] or 'the script is not finished'))
        elif s['voice'] != 'ok' and s['by'] == voice.OWN: left.append((x, 'the words have changed. Record the new sentences, then "voice.py use"'))
        elif s['voice'] != 'ok' and s['lesson'].script: speak.append(x)
    total, unknown, new = 0.0, False, 0
    for x in speak:
        try: n, dollars, _ = price(x.folder)
        except (SystemExit, voice.web.ServiceError) as e: left.append((x, str(e))); continue
        new += n; total += (dollars or 0) * (.5 if args.batch else 1); unknown |= dollars is None and n > 0
    speak = [x for x in speak if x not in [y for y, _ in left]]
    if speak: print(f'Voice for {len(speak)} lesson(s): {new} new pieces, about {voice.money(total)}' + (', the service does not tell its price' if unknown else ''))
    if total > args.max_dollars: raise SystemExit(f'That is more than the limit of ${args.max_dollars:g}. Raise it with --max-dollars if this is fine')
    if args.dry_run:
        table(items, states); [print(f'LOOK  {who(x)}: {why}') for x, why in left]; print('\nNothing was made, because of --dry-run'); return 0

    if args.batch and speak: print('The orders can take minutes or hours. If you stop me, run the same command again: I collect them then')

    def say(x): return x, run('voiceover', 'speak', x.folder, '--max-dollars', args.max_dollars, *(['--batch'] if args.batch else []))
    with ThreadPoolExecutor(8 if args.batch else 1) as pool:            # orders at half price take hours, so they all wait at the same time
        for x, (code, text) in pool.map(say, speak):
            print(f'voice   {who(x)}: ' + ('done' if not code else 'failed')); tell('voice', text, code, x.folder)
            if code: left.append((x, 'the voice is not finished'))
    if args.until != 'voice':
        for x in items:
            if any(x is y for y, _ in left): continue
            s = look(x)
            if s['slides'] != 'ok': left.append((x, 'there are no slides yet' if s['slides'] == '-' else f'{s["slides"]} slides: every scene needs one')); continue
            if s['video'] == 'ok' or s['video'] == 'draft' and args.draft: continue
            code, text = run('slides', 'check', x.folder); print(f'slides  {who(x)}: ' + ('ok' if not code else 'something to fix')); tell('slides', text, code, x.folder)
            if code: left.append((x, 'the slides have something to fix')); continue
            if args.until == 'slides': continue
            code, text = run('edit-video', 'render', x.folder, *(['--draft'] if args.draft else []), *(['--size', args.size] if args.size else [])); print(f'video   {who(x)}: ' + ('done' if not code else 'something to fix')); tell('video', text, code, x.folder)
            if code: left.append((x, 'the video has something to fix'))
    states = [look(x) for x in items]; table(items, states); notes(items, states, extra)
    for x, why in left: print(f'OPEN  {who(x)}: {why}')
    print('Everything the programs said is in build/build.log of each lesson'); return 1 if left else 0


# ---- the files for a platform ----
def cmd_pack(args):
    root = Path(args.course); items, extra = found(root); out = Path(args.out); listing = out / 'contents.csv'; bad = 0; own = privacy.own_words(root)
    if out.exists() and any(out.iterdir()):
        if not listing.is_file(): raise SystemExit(f'{out} holds other files. Give a new folder')
        with listing.open(encoding='utf-8-sig', newline='') as f: old = [x for row in csv.DictReader(f) for x in (row.get('files') or '').split(' | ')]
        for x in old:                                                                    # what the last run wrote, and nothing else
            if x and '..' not in Path(x).parts and not Path(x).is_absolute() and (out / x).is_file():
                (out / x).unlink()
                for d in (out / x).parents:
                    if d == out or any(d.iterdir()): break
                    d.rmdir()
    out.mkdir(parents=True, exist_ok=True); rows, many = [], any(x.section for x in items); length = 0.0
    for x in items:
        s = look(x); who = f'{x.label} {x.title}'
        if s['video'] != 'ok': print(f'  FIX   {who}: {need(s) or "render it"}. Left out'); bad += 1; continue
        name = f'{x.number[0]:02d}{x.number[1]:02d}-{slug(x.title)}' if many else f'{x.number[1]:02d}-{slug(x.title)}'; sub = Path(f'{x.number[0]:02d}-{slug(x.section)}') if many else Path(); (out / sub).mkdir(exist_ok=True); b = x.folder / 'build'; list_ = []
        for a, end in (('lesson.mp4', '.mp4'), ('lesson.vtt', '.vtt'), ('lesson.srt', '.srt'), ('handout.pdf', '.pdf'), ('transcript.md', '.md'), ('thumbnail-1.jpg', '.jpg')):
            if (b / a).is_file() and not (args.platform == 'udemy' and end == '.srt'): shutil.copy2(b / a, out / sub / (name + end)); list_.append((sub / (name + end)).as_posix())
        lesson = s['lesson']; length += s['minutes']; rows.append({'number': x.label, 'section': x.section, 'lesson': x.title, 'minutes': minutes(s['minutes']), 'files': ' | '.join(list_)})
        code, text = run('edit-video', 'check', out / list_[0], *(['--captions', out / list_[1]] if len(list_) > 1 and list_[1].endswith('.vtt') else []), '--for', args.platform); finds = [l for l in text.splitlines() if l.strip().startswith('FIX')]
        if not args.no_scan:
            _, text = run('edit-video', 'scan', b / 'lesson.mp4', '--private', x.folder); finds += [l for l in text.splitlines() if l.strip().startswith('FIX')] or ([l for l in text.splitlines()[-1:]] if 'nothing found' not in text else [])
            finds += [f'FIX   {g.name}: {kind} in line {line}' for t in list_ for g in [out / t] if g.suffix in ('.vtt', '.md') for kind, _, line in privacy.files(g, own)[0]][:3]
        print(f'  {"FIX  " if finds else "ok   "} {who}: {list_[0]}'); [print('      ' + l.strip()) for l in finds[:6]]; bad += bool(finds)
        if lesson.made_from('handout.pdf') not in ('', lesson.mark()): print(f'  LOOK  {who}: the handout is older than the slides. Make it again: slides.py pdf {x.folder} --notes')
    extra_files = [f.relative_to(root).as_posix() for f in sorted((root / 'materials').rglob('*')) if f.is_file() and f.name not in ('.DS_Store', 'Thumbs.db', 'private.txt') and not {'.git', '__pycache__', 'node_modules'} & set(f.parts)]
    for f in extra_files: (out / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(root / f, out / f)
    if extra_files:
        rows.append({'number': '', 'section': 'materials', 'lesson': '', 'minutes': '', 'files': ' | '.join(extra_files)}); code, text = (0, '') if args.no_scan else run('edit-video', 'scan', root / 'materials', '--private', root); bad += bool(code)
        print(f'  {"FIX  " if code else "ok   "} materials: {len(extra_files)} files'); [print('      ' + l.strip()) for l in text.splitlines() if re.match(r'\s*(FIX|LOOK)\b', l) or code and 'FIX' not in text]
    with listing.open('w', encoding='utf-8-sig', newline='') as f: w = csv.DictWriter(f, ['number', 'section', 'lesson', 'minutes', 'files']); w.writeheader(); w.writerows(rows)
    done = sum(1 for r in rows if r['number']); print(f'{out}: {done} of {len(items)} lessons, {minutes(length)} min, contents.csv' + ('' if args.no_scan else '. Every video was searched for keys, passwords and addresses'))
    if args.platform == 'udemy' and (done < 5 or length < 30): print('  FIX   Udemy wants at least 5 lessons and 30 minutes'); bad += 1
    for d in extra: print(f'  LOOK  {d} is not in outline.md, so it is left out')
    return 1 if bad else 0


# ---- is everything installed? ----
def cmd_doctor(args):
    import chrome
    import listen
    import providers
    system = {'Darwin': 0, 'Windows': 1}.get(platform.system(), 2); ffmpeg = shutil.which('ffmpeg'); has = subprocess.run([ffmpeg, '-hide_banner', '-encoders'], capture_output=True, encoding='utf-8', errors='replace').stdout if ffmpeg else ''; number = '.'.join(map(str, wav.version())) if wav.version() < (99, 0) else 'yes'
    keys = [n for n in providers.NAMES if providers.get(n).keys and providers.get(n).has_key()]
    rows = [('Python 3.9 or newer', platform.python_version() if sys.version_info >= (3, 9) else '', 'everything', ('brew install python', 'winget install Python.Python.3.12', 'sudo apt install python3')),
            ('ffmpeg 5.1 or newer', number if ffmpeg and shutil.which('ffprobe') and 'libx264' in has and wav.version() >= wav.OLDEST else '', 'sound and video', (wav.too_old(),) * 3 if (0, 0) < wav.version() < wav.OLDEST else ('This one was built without libx264. Get another one from https://ffmpeg.org/download.html',) * 3 if has and 'libx264' not in has else ('brew install ffmpeg', 'winget install ffmpeg', 'sudo apt install ffmpeg')),
            ('Chrome, Edge or Chromium', Path(chrome.find()).name if chrome.find() else '', 'slides, video, thumbnails', ('brew install --cask google-chrome', 'Edge is part of Windows', 'sudo apt install chromium')),
            ('speech recognizer', listen.engine(), 'checks every word, exact captions, cuts recordings', ('brew install whisper-cpp', 'pip install faster-whisper', 'pip install faster-whisper')),
            ('text recognition', privacy.reader(), 'finds passwords in the picture', ('xcode-select --install', 'winget install tesseract-ocr.tesseract', 'sudo apt install tesseract-ocr')),
            ('voice service', ', '.join(keys), 'an AI voice', ('voice.py doctor --provider gemini shows how to add a key. Free and without a key: voice.py speak LESSON --provider system, or your own recording',) * 3)]
    for what, there, why, how in rows: print(f'  {"ok   " if there else "-    "} {what:26} {there or "missing, for: " + why + ". " + how[system]}')
    for n in ('write-script', 'clone-voice', 'screen-recording', 'publish-video'):
        if not (SKILLS / n / 'SKILL.md').is_file(): print(f'  -     the skill {n} is not installed')
    return 0 if all(r[1] for r in rows[:3]) else 1


def main():
    ap = argparse.ArgumentParser(prog='course.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest='cmd', required=True, metavar='command')

    def add(name, call, text, *more):
        c = sub.add_parser(name, help=text, description=text); c.set_defaults(run=call)
        for words, options in more: c.add_argument(*words, **options)
    course = (('course',), dict(help='the folder of the course, or of one lesson'))
    add('doctor', cmd_doctor, 'is everything installed?'); add('new', cmd_new, 'start a course, or add the new lessons of outline.md', course, (('--title',), {})); add('status', cmd_status, 'what every lesson still needs', course)
    add('build', cmd_build, 'make what is missing or has changed', course, (('--only',), dict(help='2.3, a whole section 2, a range 2.1-2.4, or the name of a folder')), (('--until',), dict(choices=['voice', 'slides', 'video'], default='video', help='stop after this step')), (('--batch',), dict(action='store_true', help='voices at half price, can take hours (Gemini)')),
        (('--draft',), dict(action='store_true', help='quick videos to look at')), (('--size',), dict(choices=['720', '1080', '1440', '2160'])), (('--max-dollars',), dict(type=float, default=5, help='stop before the voices of all lessons together cost more')), (('--dry-run',), dict(action='store_true', help='only say what would be done, and its price')))
    add('pack', cmd_pack, 'collect the finished files', course, (('-o', '--out'), dict(required=True)), (('--for',), dict(dest='platform', choices=['any', 'youtube', 'udemy', 'web'], default='any')), (('--no-scan',), dict(action='store_true', help='do not search the videos for private things')))
    args = ap.parse_args()
    try: return args.run(args) or 0
    except KeyboardInterrupt: raise SystemExit('Stopped. What is finished stays') from None


if __name__ == '__main__': sys.exit(main())
