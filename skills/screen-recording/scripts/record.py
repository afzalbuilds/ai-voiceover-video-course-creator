#!/usr/bin/env python3
"""Recordings that can be repeated: when the program changes, run the same file again instead of recording by hand.

    record.py browser demos/login.txt     plays a written demo in a browser: moving pointer, clicks, typing, zoom. Makes footage/login.mp4
    record.py run "dig example.com" -o run/dig.txt     runs a command and keeps its real output for the slides (data-file="run/dig.txt")
    record.py again run/                  runs all kept commands once more and shows what changed since

A demo, one action per line. "Words in quotes" are found by what can be read on the page, everything else is a CSS selector:

    size 1280x720            phone and dark are possible too
    open https://example.com
    click "Sign in"          "Edit#2" is the second one
    type #name "ada"         type #password env:DEMO_PASSWORD keeps the password out of the file
    press Enter              Control+K, Tab, Escape
    wait "Welcome"           until this can be read, or a number of seconds
    step 2                   from here on the recording belongs to step 2 of the slide
    zoom .chart              closer, "zoom out" goes back
    ring "Total"             a frame around something for a moment
    hide .account            covers it in grey, for private things. hide "Ada Lovelace" covers these words wherever they are
    remove .cookie-banner    takes it out of the page
    point, double, scroll 600, scroll "Prices", scroll top
"""
from __future__ import annotations

import argparse
import base64
import difflib
import html
import json
import os
import re
import shlex
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent; NEED = HERE.parents[1]
for other in ('edit-video', 'slides', 'voiceover'):
    if not (NEED / other / 'scripts').is_dir(): raise SystemExit(f'The skill "{other}" must be installed next to this one: {NEED / other} is missing')
sys.path[:0] = [str(HERE), *(str(NEED / x / 'scripts') for x in ('edit-video', 'slides', 'voiceover'))]
import files
import footage
import wav

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, 'reconfigure'): stream.reconfigure(encoding='utf-8', errors='replace')

FPS, MADE = 30, 'record.py'                                   # the second one stands in the file, so that a recording made by hand is not replaced
ACTIONS = ('open', 'size', 'phone', 'dark', 'click', 'double', 'point', 'type', 'press', 'wait', 'scroll', 'zoom', 'ring', 'hide', 'remove', 'step')
KEYS = {'Enter': ('\r', 13), 'Tab': ('', 9), 'Escape': ('', 27), 'Backspace': ('', 8), 'Delete': ('', 46), 'ArrowLeft': ('', 37), 'ArrowUp': ('', 38), 'ArrowRight': ('', 39), 'ArrowDown': ('', 40), 'Home': ('', 36), 'End': ('', 35), 'PageUp': ('', 33), 'PageDown': ('', 34), 'Space': (' ', 32)}
SHIFT = {'Alt': 1, 'Control': 2, 'Ctrl': 2, 'Meta': 4, 'Cmd': 4, 'Command': 4, 'Shift': 8}


def target(t: str):
    """"words" -> {'text': 'words', 'nth': 1}, anything else is a CSS selector"""
    t = t.strip(); m = re.fullmatch(r'"(.+?)(?:#(\d+))?"', t)
    return {'text': m[1], 'nth': int(m[2] or 1)} if m else {'css': t}


def read(path: Path) -> list:
    """The demo as [(line number, action, rest)]. Mistakes are named with their line."""
    out = []
    for n, line in enumerate(files.read(path).splitlines(), 1):
        line = line.strip()
        if not line or re.match(r'#(\s|$)', line): continue
        act, _, rest = line.partition(' '); rest = rest.strip()
        if act not in ACTIONS: raise SystemExit(f'{path}, line {n}: "{act}" is not known. Possible: {", ".join(ACTIONS)}')
        if not rest and act not in ('phone', 'dark'): raise SystemExit(f'{path}, line {n}: "{act}" needs something after it')
        if act == 'size' and not re.fullmatch(r'\d+x\d+', rest): raise SystemExit(f'{path}, line {n}: write the size as 1280x720')
        if act == 'type' and not re.search(r'("(?:[^"\\]|\\.)*"|env:\w+)$', rest): raise SystemExit(f'{path}, line {n}: write the text in quotes: type #name "ada"')
        if act == 'step' and not rest.isdigit(): raise SystemExit(f'{path}, line {n}: step needs a number')
        if act == 'remove' and rest[0] == '"': raise SystemExit(f'{path}, line {n}: remove needs a CSS selector, for example .cookie-banner. The words alone do not say how much of the page has to go')
        out.append((n, act, rest))
    if not any(a == 'open' for _, a, _ in out): raise SystemExit(f'{path}: a demo begins with "open" and an address')
    return out


def cover(rest: str) -> dict:
    """hide "words" means these words wherever they are, everything else is a CSS selector."""
    m = re.fullmatch(r'"(.+)"', rest); return {'text': m[1]} if m else {'css': rest}


def selector(act: str, rest: str) -> str:
    """The CSS selector in a line of the demo, if there is one."""
    if act in ('hide', 'remove'): return cover(rest).get('css', '')
    if act == 'type': m = re.match(r'(.+?)\s+(?:"(?:[^"\\]|\\.)*"|env:\w+)$', rest); return target(m[1]).get('css', '') if m else ''
    if act in ('click', 'double', 'point', 'ring') or act == 'zoom' and rest not in ('out', '1') or act == 'wait' and not re.fullmatch(r'\d+(\.\d+)?|\.\d+', rest) or act == 'scroll' and not re.fullmatch(r'-?\d+|top|bottom', rest): return target(rest).get('css', '')
    return ''


ease = lambda t: t * t * t * (10 + t * (6 * t - 15))


class Demo:
    patience = 20                                             # seconds to wait for something on the page

    def __init__(self, path, out, scale=0.0, pace=1.0, tell=print):
        from chrome import Page
        self.path, self.tell, self.pace = Path(path), tell, pace; self.steps = read(self.path); size = next((r for _, a, r in self.steps if a == 'size'), ''); phone = any(a == 'phone' for _, a, _ in self.steps); self.w, self.h = map(int, size.split('x')) if size else (390, 844) if phone else (1280, 720)
        self.scale = scale or (1080 / self.w if phone else max(1.0, 1920 / self.w)); self.W, self.H = (round(v * self.scale / 2) * 2 for v in (self.w, self.h)); self.at = [self.w * .62, self.h * .72]; self.view = [0.0, 0.0, float(self.w)]; self.shown = False; self.count = 0; self.last = b''; self.marks = []; self.frame = None; self.press = None; self.big = 34 if not phone else 30; self.taken = 0; self.same = 0
        # Without the walls between sites the covers also work in pages inside the page. The browser is empty and closed afterwards.
        self.page = Page(self.w, self.h, flags=['--disable-site-isolation-trials', '--disable-features=IsolateOrigins,site-per-process']); p = self.page; p.size(self.w, self.h, self.scale, phone); self.rules = [(n, a, r) for n, a, r in self.steps if a in ('hide', 'remove')]; self.hits = set()
        for n, a, r in self.steps:
            css = selector(a, r)
            if css and not p.run(f'(() => {{ try {{ document.createDocumentFragment().querySelector({json.dumps(css)}); return true }} catch (e) {{ return false }} }})()'): raise SystemExit(f'{path}, line {n}: {css} is not a CSS selector. Words that can be read on the page stand in quotes: {a} "Sign in"')
        if phone:
            p.call('Emulation.setTouchEmulationEnabled', enabled=True, maxTouchPoints=5); version = re.search(r'/(\d+)', p.call('Browser.getVersion')['product'])
            p.call('Emulation.setUserAgentOverride', userAgent=f'Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{version[1] if version else 150}.0.0.0 Mobile Safari/537.36', platform='Linux armv81')
        if any(a == 'dark' for _, a, _ in self.steps): p.call('Emulation.setEmulatedMedia', features=[{'name': 'prefers-color-scheme', 'value': 'dark'}])
        p.call('Page.setBypassCSP', enabled=True); p.call('Page.addScriptToEvaluateOnNewDocument', source=(HERE.parent / 'assets' / 'stage.js').read_text(encoding='utf-8') + '\n' + ''.join(f'window.__demo&&__demo.{a}({json.dumps(cover(r))});' for _, a, r in self.rules) + ('window.__demo&&(__demo.finger=true);' if phone else ''))
        out.parent.mkdir(parents=True, exist_ok=True); self.film = subprocess.Popen([wav.ffmpeg(), '-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', str(FPS), '-i', '-', '-vf', f'scale={self.W}:{self.H}:flags=lanczos+accurate_rnd+full_chroma_int:in_range=pc:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-metadata', f'comment={MADE}', '-movflags', '+faststart', '-f', 'mp4', str(out)], stdin=subprocess.PIPE)

    def ask(self, code):
        for _ in range(40):                                  # while a page changes there is a moment without one
            try: return self.page.run(code)
            except RuntimeError as e:
                if not re.search(r'context|__demo|navigat', str(e)): raise
                time.sleep(.1)
        raise SystemExit(f'{self.path}: the page did not answer any more')

    def picture(self, moving=True, keep=True):
        """One picture later. Without a change the last one is used again."""
        f = json.dumps(self.frame); changed = self.ask(f'window.__demo ? (__demo.show({self.at[0] if self.shown else "null"},{self.at[1]},{self.big},{json.dumps(self.press)},{f}), __demo.tick({1000 / FPS})) : true')
        if not keep: return
        self.same = 0 if changed or moving else self.same + 1
        if self.same % 8 == 0 or not self.last:                # without a sign of change a picture now and then is enough
            x, y, w = self.view; part = {} if w > self.w - .5 else {'clip': {'x': x, 'y': y, 'width': w, 'height': w * self.h / self.w, 'scale': self.w / w}}
            self.last = base64.b64decode(self.page.call('Page.captureScreenshot', format='jpeg', quality=94, optimizeForSpeed=True, **part)['data']); self.taken += 1
        self.film.stdin.write(self.last); self.count += 1

    def hold(self, seconds):
        for i in range(round(seconds * FPS)): self.picture(moving=i == 0)

    def find(self, t, n):
        end = time.time() + self.patience; q = json.dumps(t)
        while True:
            b = self.ask(f'__demo.find({q})')
            if b: return b
            if time.time() > end: raise SystemExit(f'{self.path}, line {n}: {t.get("text") or t.get("css")} was not found on the page' + self.instead(t))
            self.picture(keep=self.count > 0)

    def instead(self, t) -> str:
        words = self.ask('__demo.words()'); want = (t.get('text') or '').lower(); near = [w for w in words if want and want in w.lower()] or [w for w in words if difflib.get_close_matches(want, [w.lower()], 1, .55)] or words
        return '. What can be clicked there: ' + ', '.join(f'"{w}"' for w in near[:12]) if near else ''

    def bring(self, t, n):
        """Scrolls until the element is in view. Returns its box."""
        self.find(t, n)
        if self.ask(f'__demo.reach({json.dumps(t)})'): self.glide(.7)
        return self.find(t, n)

    def glide(self, seconds):
        k = max(2, round(seconds / self.pace * FPS))
        for i in range(1, k + 1): self.ask(f'__demo.scroll({ease(i / k)})'); self.picture()

    def move(self, x, y):
        self.shown = True; a, b = self.at; far = ((x - a) ** 2 + (y - b) ** 2) ** .5; k = max(1, round((.3 + min(.6, far / 1800)) / self.pace * FPS)) if far > 2 else 0; bend = .06 * (1 if x > a else -1)
        for i in range(1, k + 1):
            t = ease(i / k); side = 4 * t * (1 - t) * bend; self.at = [a + (x - a) * t + (y - b) * side, b + (y - b) * t - (x - a) * side]; self.page.call('Input.dispatchMouseEvent', type='mouseMoved', x=self.at[0], y=self.at[1]); self.picture()

    def go(self, t, n):
        b = self.bring(t, n); self.camera(b); self.move(b[0] + b[2] * (.5 if b[2] < 260 else .3), b[1] + b[3] * .55); c = self.find(t, n)
        if abs(c[0] - b[0]) + abs(c[1] - b[1]) > 4: self.move(c[0] + c[2] * (.5 if c[2] < 260 else .3), c[1] + c[3] * .55)

    def click(self, times=1):
        x, y = self.at
        for i in range(times): self.page.call('Input.dispatchMouseEvent', type='mousePressed', x=x, y=y, button='left', clickCount=i + 1); self.page.call('Input.dispatchMouseEvent', type='mouseReleased', x=x, y=y, button='left', clickCount=i + 1)
        for i in range(10): self.press = i / 10; self.picture()
        self.press = None

    def camera(self, b):
        """While zoomed in, the view follows to where something happens."""
        x, y, w = self.view; h = w * self.h / self.w
        if w < self.w - 1 and (b[0] < x + w * .05 or b[0] + b[2] > x + w * .95 or b[1] < y + h * .05 or b[1] + b[3] > y + h * .95): self.look(b, w)

    def look(self, b, w):
        w = min(float(self.w), max(w, b[2] * 1.25, b[3] * 1.4 * self.w / self.h)); h = w * self.h / self.w; to = [min(max(0, b[0] + b[2] / 2 - w / 2), self.w - w), min(max(0, b[1] + b[3] / 2 - h / 2), self.h - h), w]; a = self.view; k = max(2, round(.8 / self.pace * FPS))
        for i in range(1, k + 1): t = ease(i / k); self.view = [p + (q - p) * t for p, q in zip(a, to)]; self.picture()

    def key(self, name, shift=0):
        text, code = KEYS.get(name, (name if len(name) == 1 and not shift & 7 else '', ord(name.upper()) if len(name) == 1 else 0)); more = dict(modifiers=shift, key=' ' if name == 'Space' else name, code=name if name in KEYS else f'Key{name.upper()}' if name.isalpha() and len(name) == 1 else '', windowsVirtualKeyCode=code)
        self.page.call('Input.dispatchKeyEvent', type='keyDown' if text else 'rawKeyDown', **more, **({'text': text} if text else {})); self.page.call('Input.dispatchKeyEvent', type='keyUp', **more)

    def write(self, text):
        gap = min(.085, 3.2 / max(1, len(text))) / self.pace; owed = 0.0
        for i, c in enumerate(text):
            if c == '\n': self.key('Enter')
            else: self.page.call('Input.dispatchKeyEvent', type='keyDown', text=c, key=c, unmodifiedText=c); self.page.call('Input.dispatchKeyEvent', type='keyUp', key=c)
            owed += gap * (.7 + (i * 7 % 10) / 15 + (.5 if c == ' ' else 0))
            while owed >= 1 / FPS: self.picture(); owed -= 1 / FPS

    def open(self, address, n):
        if '://' not in address:
            name, mark, more = address.partition('?'); f = (self.path.parent / name).resolve()
            if not f.exists(): raise SystemExit(f'{self.path}, line {n}: {name} does not exist. Addresses begin with https:// or http://')
            address = f.as_uri() + mark + more
        r = self.page.call('Page.navigate', url=address)
        if r.get('errorText'): raise SystemExit(f'{self.path}, line {n}: could not open {address}: {r["errorText"]}')
        end = time.time() + 40; calm = 0
        while calm < 6:
            ok = self.ask('window.__demo ? (__demo.tick(33), __demo.ready()) : document.readyState === "complete"'); calm = calm + 1 if ok else 0
            if time.time() > end: raise SystemExit(f'{self.path}, line {n}: {address} did not finish loading')
            if not ok: time.sleep(.03)

    def play(self):
        for n, act, rest in self.steps:
            if act == 'open': self.open(rest, n); self.view = [0.0, 0.0, float(self.w)]; self.hold(.5)
            elif act in ('click', 'double'): self.go(target(rest), n); self.hold(.1); self.click(2 if act == 'double' else 1); self.hold(.25)
            elif act == 'point': self.go(target(rest), n); self.hold(.3)
            elif act == 'type':
                m = re.match(r'(?:(.+?)\s+)?("(?:[^"\\]|\\.)*"|env:\w+)$', rest); text = m[2]
                if text.startswith('env:'):
                    if text[4:] not in os.environ: raise SystemExit(f'{self.path}, line {n}: the variable {text[4:]} is not set')
                    text = os.environ[text[4:]]
                else: text = re.sub(r'\\(.)', lambda x: '\n' if x[1] == 'n' else x[1], text[1:-1])
                if m[1]: self.go(target(m[1]), n); self.click()
                self.write(text); self.hold(.3)
            elif act == 'press': *mods, name = rest.split('+'); self.key(name, sum(SHIFT.get(x, 0) for x in mods)); self.hold(.35)
            elif act == 'wait':
                q = json.dumps(target(rest)); end = time.time() + self.patience * 2; k = 0; calm = float(rest) if re.fullmatch(r'\d+(\.\d+)?|\.\d+', rest) else None
                while calm is None and not self.ask(f'window.__demo && __demo.wait({q})'):
                    k += 1; self.picture(moving=False, keep=k <= FPS)                      # nobody wants to watch waiting: more than a second is cut out
                    if time.time() > end: raise SystemExit(f'{self.path}, line {n}: waited {self.patience * 2} seconds for {rest}')
                self.hold(.4 if calm is None else calm)
            elif act == 'scroll':
                if re.fullmatch(r'-?\d+|top|bottom', rest): far = self.ask(f'__demo.by({json.dumps(rest) if rest.isalpha() else rest})'); self.glide(.5 + min(1.2, far / 1500))
                else: self.bring(target(rest), n)
                self.hold(.3)
            elif act == 'zoom':
                if rest in ('out', '1'): self.look([0, 0, self.w, self.h], self.w)
                else: b = self.bring(target(rest), n); self.look(b, self.w * .4)
                self.hold(.3)
            elif act == 'ring':
                b = self.bring(target(rest), n); self.camera(b)
                for i in range(round(1.8 * FPS)): self.frame = [*b, min(1, i / 6, (1.8 * FPS - i) / 6)]; self.picture()
                self.frame = None; self.picture()
            elif act == 'step': self.marks.append((int(rest), self.count / FPS))
            if self.rules: self.hits.update(self.ask('window.__demo ? __demo.hits() : []'))
        self.hold(.6)

    def close(self):
        self.film.stdin.close(); bad = self.film.wait(); self.page.close(); return bad


def cmd_browser(args):
    path = Path(args.demo)
    if not path.is_file(): raise SystemExit(f'{path} does not exist')
    base = path.resolve().parent; lesson = next((d for d in (base, base.parent) if (d / 'script.md').is_file() or (d / 'slides.html').is_file()), None); out = Path(args.out) if args.out else (lesson or base) / 'footage' / f'{path.stem}.mp4'; began = time.time(); raw = out.with_name(f'.{out.name}.{os.getpid()}.part'); demo = Demo(path, raw, args.scale, args.pace); done = False
    try: demo.play(); done = True
    finally:
        bad = demo.close()
        if not done or bad: raw.unlink(missing_ok=True)                     # an older recording stays as it is
    if bad: raise SystemExit('ffmpeg could not write the video')
    if out.is_file() and footage.probe(out)['comment'] != MADE: files.make_room(out)       # somebody recorded this one by hand
    files.put(raw, out)
    long = demo.count / FPS; print(f'{out}: {int(long) // 60}:{long % 60:04.1f}, {demo.W} x {demo.H}, {demo.taken} pictures taken for {demo.count} frames in {time.time() - began:.0f} s')
    for e in demo.page.errors[:3]: print(f'  LOOK  the page reported an error: {e.splitlines()[0][:160]}')
    ends = [t for _, t in demo.marks[1:]] + [round(long, 2)]; parts = [{'step': s, 'from': round(a, 2), 'to': round(b, 2)} for (s, a), b in zip(demo.marks, ends)]
    if lesson:
        f = lesson / 'footage.json'; all_ = json.loads(files.read(f)) if f.is_file() else {}; old = all_.get(path.stem, {}); all_[path.stem] = {**{'about': f'Recording: {path.stem}'}, **old, 'file': out.resolve().relative_to(lesson).as_posix() if lesson in out.resolve().parents else str(out.resolve())}
        if parts: all_[path.stem]['parts'] = [{**next((o for o in old.get('parts', []) if o.get('step') == p['step']), {}), **p} for p in parts]
        f.write_text(json.dumps(all_, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'); print(f'{f}: "{path.stem}"' + (f' with {len(parts)} steps' if parts else '') + f'. Show it with <div class="shot" data-clip="{path.stem}"></div>')
    elif parts: print('steps: ' + ', '.join(f'{p["step"]} at {p["from"]} s' for p in parts))
    nothing = [(n, a, r) for i, (n, a, r) in enumerate(demo.rules) if i not in demo.hits]
    for n, a, r in nothing: print(f'  {"FIX " if a == "hide" else "LOOK"}  line {n}: {a} {r}: there was nothing like this on any page' + (', so nothing is covered' if a == 'hide' else ''))
    print('Before you publish it: video.py scan ' + shlex.quote(str(out))); return 1 if any(a == 'hide' for _, a, _ in nothing) else 0


# ---- real output of real commands ----
PLAIN = re.compile(r'\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[\[(][0-?]*[ -/]*[@-~]|\x1b[@-Z\\-_=>]')


def settle(raw: str) -> str:
    """What would stand on the screen in the end: no colours, progress lines only in their last state."""
    rows = []
    for line in PLAIN.sub('', raw.replace('\r\n', '\n')).split('\n'):
        row = ''
        for part in line.split('\r'): row = part + row[len(part):]
        while '\b' in row: i = row.index('\b'); row = row[:max(0, i - 1)] + row[i + 1:]
        rows.append(row.rstrip())
    return '\n'.join(rows).strip('\n') + '\n'


def execute(command: str, width: int, folder: Path, limit: float) -> tuple:
    env = {**os.environ, 'COLUMNS': str(width), 'LINES': '40', 'TERM': 'xterm-256color', 'PAGER': 'cat', 'GIT_PAGER': 'cat'}
    if os.name == 'nt': p = subprocess.run(command, shell=True, cwd=folder, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=limit); return p.returncode, settle(p.stdout.decode('utf-8', 'replace'))
    import fcntl
    import pty
    import select
    import struct
    import termios
    here, there = pty.openpty(); fcntl.ioctl(there, termios.TIOCSWINSZ, struct.pack('HHHH', 40, width, 0, 0)); p = subprocess.Popen(command, shell=True, cwd=folder, env=env, stdin=there, stdout=there, stderr=there, start_new_session=True); os.close(there); raw, end = b'', time.time() + limit
    while True:
        if select.select([here], [], [], .1)[0]:
            try: got = os.read(here, 65536)
            except OSError: break
            if not got: break
            raw += got
        elif p.poll() is not None: break
        if time.time() > end: os.killpg(p.pid, 15); p.wait(); os.close(here); return 124, settle(raw.decode('utf-8', 'replace'))
    os.close(here); return p.wait(), settle(raw.decode('utf-8', 'replace'))


def tidy(text: str, swaps) -> str:
    for s in swaps:
        real, sign, shown = s.partition('=')
        if not sign or not real: raise SystemExit('--replace wants real=shown, for example --replace 203.0.113.7=192.0.2.1')
        text = text.replace(os.environ.get(real[4:], '\0') if real.startswith('env:') else real, shown)
    return text


def private(text: str, near: Path) -> list:
    """[(line, kind)] of everything that should not be seen"""
    import privacy
    own = privacy.own_words(near); return [(i, k) for i, row in enumerate(text.split('\n'), 1) for k in sorted({k for k, _, _ in privacy.find(row, own)})]


def cmd_run(args):
    out = Path(args.out); bad = private(args.command, out.parent)
    if bad: raise SystemExit(f'The command itself holds something private ({bad[0][1]}). It would be kept in commands.json. Put it into a variable, for example $BROKER_PASSWORD')
    code, text = execute(args.command, args.width, Path.cwd(), args.limit); text = tidy(text, args.replace); out.parent.mkdir(parents=True, exist_ok=True); rows = text.rstrip('\n').split('\n'); log = out.parent / 'commands.json'; kept = json.loads(log.read_text(encoding='utf-8')) if log.is_file() else {}
    if out.name not in kept: files.make_room(out)
    out.write_text(text, encoding='utf-8'); kept[out.name] = {'command': args.command, 'width': args.width, 'exit': code, 'date': date.today().isoformat(), 'folder': os.path.relpath(Path.cwd().resolve(), out.parent.resolve())}; log.write_text(json.dumps(kept, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'{out}: {len(rows)} line{"s" if len(rows) > 1 else ""}, longest {max(map(len, rows))} letters' + ('' if code == 0 else f'. The command ended with {"a time-out" if code == 124 else code}') + f'\n  <p class="cmd">{html.escape(args.command, False)}</p>\n  <p class="out" data-file="{out.parent.name}/{out.name}" data-lines="1-{min(len(rows), 10)}"></p>'); found = private(text, out.parent)
    for i, kind in found: print(f'  FIX   line {i}: {kind}. Take it out with --replace real=shown')
    if max(map(len, rows)) > 86: print('  LOOK  more than 86 letters do not fit into a window at a readable size. Use fewer columns, or show only the part that matters')
    return 1 if found else 0


def cmd_again(args):
    f = Path(args.folder); log = f / 'commands.json' if f.is_dir() else f
    if not log.is_file(): raise SystemExit(f'{log} does not exist. "record.py run" writes it')
    changed = left = 0
    try: kept = json.loads(files.read(log)); commands = [c['command'] for c in kept.values()]
    except (ValueError, AttributeError, TypeError, KeyError): raise SystemExit(f'{log} is not the list that "record.py run" writes') from None
    if not args.yes: print('These commands would run again:\n' + '\n'.join(f'  {c}' for c in commands) + '\nAdd --yes to run them'); return 0
    for name, c in kept.items():
        at = (log.parent.resolve() / c['folder']).resolve()
        if not at.is_dir(): print(f'  SKIPPED {c["command"]}: its folder {at} is not there any more'); changed += 1; left += 1; continue
        code, text = execute(c['command'], c['width'], at, args.limit); text = tidy(text, args.replace); old = (log.parent / name).read_text(encoding='utf-8') if (log.parent / name).is_file() else ''; same = shape(old) == shape(text) and code == c['exit']; print(f'  {"ok     " if same else "CHANGED"} {c["command"]}'); changed += not same
        if not same: print('\n'.join('      ' + x for x in difflib.unified_diff(old.splitlines(), text.splitlines(), c['date'], 'today', lineterm='', n=1)))
        if not same and args.keep:
            bad = private(text, log.parent)
            if bad: print(f'  FIX   not kept: line {bad[0][0]} of the new answer holds something private ({bad[0][1]}). Use --replace real=shown again'); left += 1
            else: (log.parent / name).write_text(text, encoding='utf-8'); c.update(exit=code, date=date.today().isoformat())
    if args.keep: log.write_text(json.dumps(kept, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'{len(kept)} commands, {changed} with another answer than in the lesson' + ('. The new answers are kept, look at the slides that show them' if changed > left and args.keep else '')); return 1 if changed else 0


def shape(t): return re.sub(r'\d+', '0', re.sub(r'[ \t]+', ' ', t)).strip()                              # numbers change every time: dates, times, counters


def main():
    ap = argparse.ArgumentParser(prog='record.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest='cmd', required=True, metavar='command')

    def add(name, run, text, *parts):
        c = sub.add_parser(name, help=text, description=text); c.set_defaults(run=run)
        for flags, more in parts: c.add_argument(*flags.split(), **more)
    limit, swap = ('--limit', dict(type=float, default=60, help='seconds a command may take')), ('--replace', dict(action='append', default=[], metavar='REAL=SHOWN', help='writes something else instead of a private value'))
    add('browser', cmd_browser, 'plays a written demo in a browser and records it', ('demo', dict(help='a text file with one action per line')), ('--pace', dict(type=float, default=1.0, help='1.3 is faster, 0.8 is slower')), ('--scale', dict(type=float, default=0, help='pictures per page pixel. Without it the video is 1920 wide')), ('-o --out', dict()))
    add('run', cmd_run, 'runs a command and keeps its real output', ('command', dict()), ('-o --out', dict(required=True)), ('--width', dict(type=int, default=80, help='letters per line')), limit, swap)
    add('again', cmd_again, 'runs the kept commands again and shows what changed', ('folder', dict()), ('--yes', dict(action='store_true', help='really run them')), ('--keep', dict(action='store_true', help='keep the new answers')), limit, swap)
    args = ap.parse_args(); return args.run(args) or 0


if __name__ == '__main__': sys.exit(main())
