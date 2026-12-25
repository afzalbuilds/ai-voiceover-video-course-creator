#!/usr/bin/env python3
"""Slides for a lesson, a talk or a video. One file, slides.html, becomes all of these:

    slides.py new lesson/                a first slides.html, one slide per scene of script.md
    slides.py build lesson/              build/slides.html: a talk with notes, or a page that plays with the narration
    slides.py check lesson/              size, contrast, overlaps, cut-off text, and whether the pictures fit the words
    slides.py stills lesson/             a picture of every slide, and all of them on one sheet: build/slides.png
    slides.py pdf lesson/ --notes        a handout, with the spoken text below every slide
    slides.py pptx lesson/               PowerPoint: pictures of the slides, with the spoken text as notes
    slides.py icons lock                 find an icon
    slides.py theme --accent '#0A7D5A'   a readable theme from your brand colour
"""
from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pptx
from chrome import Page
from deck import ASSETS, THEMES, Lesson
import files as texts
import wav                                                        # from the voiceover skill, for the way to ffmpeg

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, 'reconfigure'): stream.reconfigure(encoding='utf-8', errors='replace')


def clips_of(lesson, video=False):
    """The recordings that video.py has prepared."""
    f = lesson.out / 'clips' / 'clips.json'
    if not f.is_file(): return {}
    clips = json.loads(f.read_text(encoding='utf-8'))
    return clips if video else {k: {x: y for x, y in c.items() if x != 'frames'} for k, c in clips.items()}


def show(lesson, page, video=False):
    f = lesson.build(clips_of(lesson, video), name='render.html' if video else 'slides.html'); page.open(f'{f}?video', 'window.deck && deck.ready'); return page


def tell(lesson):
    for w in lesson.warnings: print('LOOK', w)


# ---- colours ----
def channels(c: str): c = c.lstrip('#'); c = ''.join(x * 2 for x in c) if len(c) == 3 else c; return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
def light(c): return sum(w * (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for w, v in zip((.2126, .7152, .0722), (x / 255 for x in c)))
def ratio(a, b): x, y = sorted((light(a), light(b)), reverse=True); return (x + .05) / (y + .05)
def mix(a, b, part): return tuple(round(x * part + y * (1 - part)) for x, y in zip(a, b))
def code(c): return '#%02X%02X%02X' % tuple(c)


def weak(page, texts, size):
    """Texts whose colour is too close to what is really behind them, measured on the picture."""
    if not texts: return []
    w, h = size; raw = subprocess.run([wav.ffmpeg(), '-v', 'error', '-i', '-', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], input=page.shot(), capture_output=True, check=True).stdout; out = []
    for t in texts:
        m = re.findall(r'[\d.]+', t['colour'])
        if len(m) < 3: continue
        ink = tuple(float(v) * (255 if t['colour'].startswith('color(') else 1) for v in m[:3]); x0, x1, y0, y1 = max(0, int(t['x']) - 6), min(w, int(t['r']) + 6), max(0, int(t['y'])), min(h, int(t['b'])); seen = Counter()
        for y in range(y0, y1, max(1, (y1 - y0) // 14)):
            row = raw[(y * w + x0) * 3:(y * w + x1) * 3]
            for i in range(0, len(row) - 2, 3 * max(1, (x1 - x0) // 60)): seen[(row[i] >> 2, row[i + 1] >> 2, row[i + 2] >> 2)] += 1
        near = lambda c: max(abs(a * 4 + 2 - b) for a, b in zip(c, ink)) < 24
        back = next((c for c, _ in seen.most_common() if not near(c)), None) if len(seen) > 1 else next(iter(seen), None)
        if back is None: continue
        back = tuple(v * 4 + 2 for v in back); alpha = t['alpha'] * (float(m[3]) if len(m) > 3 else 1); r = ratio(mix(ink, back, alpha), back); need = 3 if t['large'] else 4.5
        if r < need - .15: out.append(('fix' if r < need * .8 else 'look', f'"{t["text"]}" has a contrast of {r:.1f}, at least {need} is needed'))
    return out


# ---- commands ----
def cmd_new(args):
    lesson = Lesson(args.lesson)
    if not lesson.script: raise SystemExit('Write script.md first: slides follow the script')
    if lesson.text and not args.force: raise SystemExit(f'{lesson.source} exists. --force writes a new one over it')
    out = [f'<!-- Slides for "{lesson.title}": one section per scene of script.md, in the same order.\n     data-step="2" starts with step 2 of the scene, data-word="server" when that word is spoken. -->\n']; n = len(lesson.script.scenes)
    for i, s in enumerate(lesson.script.scenes):
        notes = ' '.join(s.notes + [x for st in s.steps for x in st.notes]); low = (s.title + ' ' + notes).lower(); say = ''.join(f'  <!-- {x.id}  {x.shown.replace("--", "- -")} -->\n' for x in s.steps) + (f'  <!-- picture: {notes.replace("--", "- -")} -->\n' if notes else ''); t = html.escape(s.title or lesson.title, False)
        points = '\n'.join(f'      <li data-step="{x.number}">...</li>' for x in s.steps)
        if i == 0: out.append(f'<section class="slide title">\n{say}  <div class="text">\n    <h1>{t}</h1>\n    <p class="lead">...</p>\n  </div>\n  <div class="picture"></div>\n</section>\n')
        elif re.search(r'\bquiz|question\b', low): out.append(f'<section class="slide quiz" data-answer="{len(s.steps)}">\n{say}  <h2>...?</h2>\n  <div class="options">\n    <button class="option"><b>...</b>...</button>\n    <button class="option" data-right><b>...</b>...</button>\n    <button class="option"><b>...</b>...</button>\n  </div>\n  <p class="why" data-step="{len(s.steps)}">...</p>\n</section>\n')
        elif re.search(r'\bterminal|command\b', low): out.append(f'<section class="slide">\n{say}  <h2>{t}</h2>\n  <div class="win"><div class="bar">Terminal</div><div class="body">\n<p class="cmd" data-step="1">...</p>\n<p class="out">...</p>\n  </div></div>\n</section>\n')
        elif i == n - 1: out.append(f'<section class="slide recap">\n{say}  <h2>{t}</h2>\n  <ul class="points">\n{points.replace("<li ", chr(60) + "li data-icon=" + chr(34) + "check" + chr(34) + " ")}\n  </ul>\n</section>\n')
        else: out.append(f'<section class="slide split">\n{say}  <div class="text">\n    <h2>{t}</h2>\n    <ul class="points">\n{points}\n    </ul>\n  </div>\n  <div class="picture"></div>\n</section>\n')
    lesson.source.write_text('\n'.join(out), encoding='utf-8'); print(f'{lesson.source}: {n} slides to fill in. Replace every "..." and draw the pictures')


def cmd_build(args):
    lesson = Lesson(args.lesson); tell(lesson); clips = clips_of(lesson); f = lesson.build(clips, 'inside' if args.portable else 'link'); n = len(lesson.sections)
    print(f'{f}: {n} slides, {f.stat().st_size / 1e6:.1f} MB' + ('. Press P to play it with the narration, M for all keys' if lesson.timed else '. Press M for all keys'))
    if clips and args.portable: print('The recordings in build/clips must stay next to the page')


def cmd_check(args):
    lesson = Lesson(args.lesson).need(); tell(lesson); found, spoken = [], [re.sub(r'\W+', ' ', ' '.join(x['text'] for x in s['steps']).lower()) for s in lesson.scenes]
    if '...' in lesson.text: found.append(('look', '', '"..." is still in slides.html. Is something not filled in? For lines you left out on purpose write one sign: …'))
    if lesson.script and len(lesson.sections) != len(lesson.scenes): found.append(('fix', '', f'{len(lesson.sections)} slides for {len(lesson.scenes)} scenes. Every scene (## in script.md) needs one <section class="slide">'))
    with Page(*lesson.size) as page:
        show(lesson, page); page.run((ASSETS / 'audit.js').read_text(encoding='utf-8')); n = page.run('deck.count')
        for m in page.run('deck.missing'): found.append(('fix', '', m))
        for i in range(n):
            page.run('deck.timed(false)'); page.run(f'deck.finish({i})'); r = page.run(f'audit({i})')
            found += [(level, i + 1, what) for level, what in r['bad']] + [(level, i + 1, what) for level, what in weak(page, r['texts'], lesson.size)] + [('fix', i + 1, what) for what in page.run(f'early({i})')]
            for b in r['blocks']:
                if i < len(spoken) and len(b.split()) >= 7 and re.sub(r'\W+', ' ', b.lower()).strip() in spoken[i]: found.append(('look', i + 1, f'"{b[:50]}" is read out word for word. Show a picture or the key words instead'))
            if lesson.script and i < len(lesson.scenes) and page.run(f'deck.stops({i}).at(-1)') > max(1, len(lesson.scenes[i]['steps'])): found.append(('fix', i + 1, f'uses step {page.run(f"deck.stops({i}).at(-1)")}, but the scene has {len(lesson.scenes[i]["steps"])} steps'))
        if lesson.timed:
            page.run('deck.timed(true)'); busy = sorted([s['start'] + a, s['start'] + b] for s, rows in zip(lesson.scenes, page.run('deck.busy()')) for a, b in [[0, 0], *rows]); quiet = 0
            for i, s in enumerate(lesson.scenes[:n]):
                over = page.run(f'late({i}, {s["duration"]})')
                if over > .05: found.append(('look', i + 1, f'something is still moving {over:.1f} s after the slide has gone'))
            for a, b in [*busy, [lesson.duration, lesson.duration]]:
                if a - quiet > args.still: k = next((j for j in range(len(lesson.scenes) - 1, -1, -1) if lesson.scenes[j]['start'] <= quiet), 0); found.append(('look', k + 1, f'nothing changes for {a - quiet:.0f} seconds (from {int(quiet) // 60}:{int(quiet) % 60:02d})'))
                quiet = max(quiet, b)
        for e in page.errors:
            if e not in {x[2] for x in found}: found.append(('fix', '', e.splitlines()[0][:200]))
    seen = set()
    for level, i, what in found:
        if (i, what) not in seen: print(f'  {"slide " + str(i) if i else "deck":9} {level.upper():4}  {what}'); seen.add((i, what))
    fixes = sum(1 for x in found if x[0] == 'fix'); print(f'{lesson.title}: {n} slides, ' + (f'{fixes} to fix, {len(seen) - fixes} to look at' if found else 'nothing to fix') + ('' if lesson.timed else '. Times are not checked yet: there is no narration')); return 1 if fixes else 0


def pictures(lesson, folder: Path, kind='png', scale=1.0, steps=False) -> list:
    folder.mkdir(parents=True, exist_ok=True); out = []
    for old in folder.glob('[0-9][0-9]*.*'): old.unlink()
    with Page(*lesson.size, scale=scale) as page:
        show(lesson, page); page.run('deck.timed(false)')
        for i in range(page.run('deck.count')):
            for k in (page.run(f'deck.stops({i})') if steps else [0]):
                page.run(f'deck.finish({i}, {k * 1000 - 1})' if k else f'deck.finish({i})'); f = folder / (f'{i + 1:02d}' + (f'-{k:02d}' if k else '') + f'.{"png" if kind == "png" else "jpg"}'); f.write_bytes(page.shot(kind, 92)); out.append(f)
    return out


def sheet(files: list, out: Path, tall=False, columns=0):
    """All pictures on one sheet."""
    n = len(files); columns = columns or (5 if tall else 3 if n < 13 else 4); w = 300 if tall else 620; listing = out.with_name('.' + out.name + '.txt'); listing.write_text(''.join(texts.listed(f, pattern_type='none') + 'duration 1\n' for f in files), encoding='utf-8')
    subprocess.run([wav.ffmpeg(), '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(listing), '-vf', f'scale={w}:-2,tile={columns}x{-(-n // columns)}:padding=14:margin=14:color=0x808080', '-frames:v', '1', '-update', '1', str(out)], check=True); listing.unlink()


def cmd_stills(args):
    lesson = Lesson(args.lesson).need(); tell(lesson); files = pictures(lesson, lesson.out / 'stills', steps=args.steps, scale=args.scale); sheet(files, lesson.out / 'slides.png', lesson.format == 'tall'); print(f'{lesson.out / "slides.png"}: {len(files)} pictures on one sheet, the single ones are in {lesson.out / "stills"}')


def cmd_pdf(args):
    lesson = Lesson(args.lesson).need(); tell(lesson); mark = lesson.mark(); f = lesson.build(clips_of(lesson)); out = Path(args.out) if args.out else lesson.out / 'handout.pdf'
    if args.notes and not any(x['text'] for s in lesson.scenes for x in s['steps']): raise SystemExit('There are no notes: neither script.md nor <aside class="notes">')
    out.parent.mkdir(parents=True, exist_ok=True)
    with Page(*lesson.size) as page: page.open(f'{f}?print' + ('&notes' if args.notes else ''), 'window.deck && deck.ready'); raw = page.pdf()
    texts.make_room(out, lesson.book); out.write_bytes(raw); texts.note(out, lesson.book)
    if out.resolve() == (lesson.out / 'handout.pdf').resolve(): lesson.made_from('handout.pdf', mark)
    print(f'{out}: {len(lesson.sections)} pages, {out.stat().st_size / 1e6:.1f} MB')


def cmd_pptx(args):
    lesson = Lesson(args.lesson).need(); tell(lesson); out = Path(args.out) if args.out else lesson.out / 'slides.pptx'; out.parent.mkdir(parents=True, exist_ok=True); files = pictures(lesson, lesson.out / 'stills'); rows = []
    for i, (f, s) in enumerate(zip(files, lesson.sections)):
        t = re.search(r'<h[12][^>]*>(.*?)</h[12]>', s, re.S); name = html.unescape(re.sub(r'<[^>]+>', '', t[1])).strip() if t else f'Slide {i + 1}'; rows.append((f.read_bytes(), name, [x['text'] for x in lesson.scenes[i]['steps']] if i < len(lesson.scenes) else [], name))
    texts.make_room(out, lesson.book); pptx.write(out, lesson.title, rows, lesson.size); texts.note(out, lesson.book); print(f'{out}: {len(rows)} slides. The slides are pictures, the spoken text is in the notes')


def cmd_icons(args):
    names = re.findall(r"^'([\w-]+)':", (ASSETS / 'icons.js').read_text(encoding='utf-8'), re.M); hit = [n for n in names if args.word.lower() in n]
    print('  '.join(hit) if hit else f'No icon is called that. There are {len(names)}:\n' + '  '.join(names))


def cmd_theme(args):
    """A theme from one colour. Colours that are hard to read on the background are made darker or lighter until they pass."""
    accent, paper = channels(args.accent), channels(args.paper or ('#12161D' if args.dark else '#F7F8FA')); dark = light(paper) < .18; ink = mix((255, 255, 255) if dark else (10, 14, 24), accent, .94)

    def readable(c, on, need=4.6):
        end = (255, 255, 255) if light(on) < .18 else (0, 0, 0)
        for p in range(0, 101, 2):
            x = mix(end, c, p / 100)
            if ratio(x, on) >= need: return x
        return end
    a = readable(accent, paper); soft = mix(a, paper, .2 if dark else .13); base = (ASSETS / 'themes' / ('night.css' if dark else 'daylight.css')).read_text(encoding='utf-8')
    new = {'paper': paper, 'card': mix((255, 255, 255), paper, .05 if dark else 1), 'ink': ink, 'muted': readable(mix(ink, paper, .62), paper, 4.8), 'line': mix(ink, paper, .16), 'line-strong': mix(ink, paper, .42), 'accent': a, 'accent-soft': soft, 'accent-ink': readable(a, soft, 5), 'on-accent': max(((255, 255, 255), (12, 16, 24)), key=lambda c: ratio(c, a)), 'win-prompt': readable(mix((255, 255, 255), a, .35), (16, 24, 41))}
    for k, v in new.items(): base = re.sub(rf'--{k}:#[0-9A-Fa-f]+', f'--{k}:{code(v)}', base, count=1)
    base = re.sub(r'^/\*.*?\*/', f'/* Made with: slides.py theme --accent {args.accent}' + (f' --paper {args.paper}' if args.paper else '') + (' --dark' if args.dark else '') + '. Edit it as you like, then run "slides.py check". */', base, count=1, flags=re.S)
    for k in ('head', 'body'):
        if getattr(args, k): base = re.sub(rf"--{k}-font:'[^']+'", f"--{k}-font:'{getattr(args, k)}'", base)
    out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and not args.force: raise SystemExit(f'{out} exists. Give the theme another name with -o, or write over it with --force')
    out.write_text(base, encoding='utf-8'); print(f'{out}: accent {code(a)}' + (f' (your {args.accent} was changed to be readable on {code(paper)})' if a != accent else '') + f'. Use it with "theme = {out.name}" in course.txt, next to it')


def main():
    ap = argparse.ArgumentParser(prog='slides.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest='cmd', required=True, metavar='command')

    def add(name, run, text, lesson=True):
        c = sub.add_parser(name, help=text, description=text); c.set_defaults(run=run)
        if lesson: c.add_argument('lesson', help='the folder with slides.html and script.md')
        return c
    add('new', cmd_new, 'a first slides.html from the script').add_argument('--force', action='store_true', help='replace a slides.html that is already there')
    add('build', cmd_build, 'one page for browser and talk').add_argument('--portable', action='store_true', help='put the narration into the page, so that it can be sent as one file')
    add('check', cmd_check, 'find mistakes in the layout and in the timing').add_argument('--still', type=float, default=25, help='longest time without a change, in seconds')
    c = add('stills', cmd_stills, 'pictures of all slides'); c.add_argument('--steps', action='store_true', help='one picture per step'); c.add_argument('--scale', type=float, default=1, help='2 makes them twice as large')
    c = add('pdf', cmd_pdf, 'a handout'); c.add_argument('--notes', action='store_true', help='with the spoken text'); c.add_argument('-o', '--out')
    add('pptx', cmd_pptx, 'a PowerPoint file').add_argument('-o', '--out')
    add('icons', cmd_icons, 'find an icon', False).add_argument('word', nargs='?', default='')
    c = add('theme', cmd_theme, 'a theme from your colour', False); c.add_argument('--accent', required=True); c.add_argument('--paper', help='background colour'); c.add_argument('--dark', action='store_true'); c.add_argument('--head', help='name of the font for headings, installed or added with @font-face'); c.add_argument('--body', help='name of the font for text'); c.add_argument('-o', '--out', default='brand.css'); c.add_argument('--force', action='store_true', help='replace a theme that is already there')
    args = ap.parse_args(); return args.run(args) or 0


if __name__ == '__main__': sys.exit(main())
