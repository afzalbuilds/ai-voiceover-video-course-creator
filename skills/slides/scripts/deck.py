"""Puts a deck together: slides.html + theme + engine + script or narration = one page that needs nothing else."""
from __future__ import annotations

import base64
import hashlib
import html
import json
import mimetypes
import re
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / 'assets'
VOICE = Path(__file__).resolve().parents[2] / 'voiceover' / 'scripts'
if not (VOICE / 'script.py').is_file(): raise SystemExit(f'The skill "voiceover" must be installed next to this one: {VOICE} is missing')
sys.path.insert(0, str(VOICE))
import files
import script as scripts

THEMES = sorted(p.stem for p in (ASSETS / 'themes').glob('*.css'))
FORMATS = {'wide': (1920, 1080), 'tall': (1080, 1920), 'square': (1080, 1080)}
SLIDE = re.compile(r'<section\b[^>]*class="[^"]*\bslide\b.*?</section>', re.S)


class Lesson:
    """A folder with script.md and slides.html. Either of the two may be missing."""

    def __init__(self, path):
        path = Path(path); self.folder = path if path.is_dir() else path.parent; self.out = self.folder / 'build'
        self.source = path if path.suffix == '.html' else self.folder / 'slides.html'
        self.script = scripts.load(self.folder / 'script.md') if (self.folder / 'script.md').is_file() else None
        self.meta = dict(self.script.meta) if self.script else dict(scripts.read_course(self.folder.resolve()))
        self.text = files.read(self.source) if self.source.is_file() else ''
        for k, v in re.findall(r'<!--\s*(title|theme|format|language):\s*(.*?)\s*-->', self.text): self.meta[k] = v
        self.text = re.sub(r'<!--.*?-->', '', self.text, flags=re.S)                 # comments are for the author, they may hold anything
        self.title = self.meta.get('title') or (self.script.title if self.script else self.folder.resolve().name)
        self.format = self.meta.get('format', 'wide')
        if self.format not in FORMATS: raise SystemExit(f'format must be one of {", ".join(FORMATS)}, not "{self.format}"')
        self.size = FORMATS[self.format]; self.warnings = []; self.unspoken = []; self.book = self.out / 'made.json'; self.pieces = None; self.burn = False; self.css = ''; self.scenes, self.timed = self.read_scenes(); self.numbers = list(range(1, len(self.scenes) + 1))

    def need(self):
        if not self.text: raise SystemExit(f'There is no {self.source}. "slides.py new {self.folder}" makes a first version from the script')
        return self

    def part(self, scenes=(), shape=''):
        """Only some scenes (numbers from 1), or another shape. For shorts and trailers."""
        if shape: self.format, self.size = shape, FORMATS[shape]
        if scenes:
            all_sections = self.sections; wrong = [n for n in scenes if not 0 < n <= min(len(all_sections), len(self.scenes))]
            if wrong: raise SystemExit(f'There is no scene {wrong[0]}. The lesson has {len(self.scenes)}')
            self.text = self.around + '\n' + '\n'.join(all_sections[n - 1] for n in scenes); at, new, self.pieces = 0.0, [], []
            for n in scenes:
                s = json.loads(json.dumps(self.scenes[n - 1]))
                if self.timed:
                    move = at - s['start']; self.pieces.append((s['start'], s['start'] + s['duration'])); s['start'] = at; at += s['duration']
                    for x in s['steps']: x['start'] += move; x['end'] += move; x['words'] = [[w, a + move, b + move] for w, a, b in x['words']]
                new.append(s)
            self.scenes = new; self.numbers = list(scenes); self.duration = at
        return self

    @property
    def sections(self): return SLIDE.findall(self.text)

    @property
    def around(self):
        """What stands outside the slides, for example <style> for all of them."""
        return SLIDE.sub('', self.text).strip()

    def mark(self) -> str:
        """Changes when something changes that can be seen or heard in the video, wherever it stands: script, slides, pictures, recordings, course.txt."""
        name = self.meta.get('theme', 'daylight'); f = self.folder / 'footage.json'; clips = json.loads(files.read(f)) if f.is_file() else {}; used = {k: clips[k] for s in self.sections for k in re.findall(r'data-clip="([^"]+)"', s) if k in clips}
        song = next((p for p in (Path(self.meta['music']), self.folder / self.meta['music']) if p.is_file()), None) if self.meta.get('music') else None
        parts = [self.title, self.meta.get('language', 'en'), self.format, name if name in THEMES else self.theme(), self.body() if self.text else '', self.scenes, used, [files.mark(p) for p in [*(self.folder / c['file'] for c in used.values() if 'file' in c), self.out / 'narration.wav', song] if p and p.is_file()]]
        return hashlib.sha1(json.dumps(parts, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]

    def made_from(self, name: str, mark='') -> str:
        """The mark of the lesson at the time when build/<name> was begun. With a mark: writes it down."""
        key = f'{name} was made from'
        if mark: files.remember(self.book, **{key: mark})
        return files.made(self.book).get(key, '')

    def read_scenes(self):
        f = self.out / 'narration.json'; script = [{'title': s.title, 'steps': [{'id': x.id, 'text': x.shown} for x in s.steps]} for s in self.script.scenes] if self.script else []
        if f.is_file():
            n = json.loads(f.read_text(encoding='utf-8')); same = [[x['text'] for x in s['steps']] for s in n['scenes']] == [[x['text'] for x in s['steps']] for s in script]
            for s, x in zip(n['scenes'], script) if same else []: s['title'] = x['title']               # a new title needs no new voice
            if same or not script: self.duration = n['duration']; self.unspoken = [x['step'] for x in n.get('problems', []) if x['problem'] == 'no recording']; return n['scenes'], True
            self.warnings.append('build/narration.json is older than script.md, so the times are not used. Run "voice.py speak" again')
        if script: return script, False
        notes = []                                               # a deck without a script: <aside class="notes"> holds what the speaker says
        for s in self.sections: m = re.search(r'<aside class="notes">(.*?)</aside>', s, re.S); t = re.split(r'</p>|\n\s*\n|<br\s*/?>', m[1]) if m else []; notes.append({'title': '', 'steps': [{'id': '', 'text': html.unescape(re.sub(r'<[^>]+>|\s+', ' ', x)).strip()} for x in t if re.sub(r'<[^>]+>|\s+', '', x)]})
        return notes, False

    # ---- parts of the page ----
    def theme(self) -> str:
        name = self.meta.get('theme', 'daylight'); f = ASSETS / 'themes' / f'{name}.css'
        if not f.is_file(): f = next((d / name for d in [self.folder.resolve(), *list(self.folder.resolve().parents)[:3]] if (d / name).is_file()), None)
        if not f: raise SystemExit(f'There is no theme "{name}". Built in: {", ".join(THEMES)}. A file of your own is written with its name, for example theme: brand.css')

        def font(m):
            p = next((d / m[1] for d in (f.parent, ASSETS) if (d / m[1]).is_file()), None)
            if not p: raise SystemExit(f'{f}: the font {m[1]} is missing')
            return 'url(data:font/woff2;base64,' + base64.b64encode(p.read_bytes()).decode() + ')'
        return re.sub(r'url\((fonts/[^)]+)\)', font, files.read(f))

    def body(self) -> str:
        text = re.sub(r'<aside class="notes">.*?</aside>', '', self.text, flags=re.S)

        def lines(m):                                            # data-file="run/out.txt" data-lines="1-5": what is on the slide is what really ran
            tag, before, name, after = m[1], m[2], m[3], m[4]; f = self.folder / name
            if not f.is_file(): raise SystemExit(f'{self.source.name}: {name} does not exist')
            rows = files.read(f, False).rstrip('\n').split('\n'); rest = before + after; want = re.search(r'\bdata-lines="(\d+)(?:-(\d+))?"', rest); first = 1
            if want: first = int(want[1]); rows = rows[first - 1:int(want[2] or want[1])]
            if tag == 'p': return ''.join(f'<p{(before + after) if i == 0 else re.sub(chr(32) + r"data-(?:step|word|after)=" + chr(34) + "[^" + chr(34) + "]*" + chr(34), "", before + after)}>{html.escape(r, False)}</p>' for i, r in enumerate(rows))
            return f'<{tag}{rest} data-first="{first}">\n{html.escape(chr(10).join(rows), False)}</{tag}>'
        text = re.sub(r'<(pre|p)\b([^>]*?)\s+data-file="([^"]+)"([^>]*)>\s*</\1>', lines, text)

        def picture(m):
            f = self.folder / html.unescape(m[2])
            if re.match(r'(data:|https?:|#)', m[2]): return m[0]
            if not f.is_file(): raise SystemExit(f'{self.source.name}: the picture {m[2]} does not exist')
            return f'{m[1]}data:{mimetypes.guess_type(f.name)[0] or "image/png"};base64,{base64.b64encode(f.read_bytes()).decode()}{m[3]}'
        text = re.sub(r'(<img\b[^>]*?\bsrc=")([^"]+)(")', picture, text)
        return re.sub(r'(url\([\'"]?)((?!data:|#|https?:)[^\'")]+\.(?:png|jpe?g|webp|gif|svg|avif))([\'"]?\))', picture, text)

    def page(self, clips: dict | None = None, voice='link') -> str:
        """voice: 'link' names narration.wav, 'inside' puts the sound into the page, 'no' leaves it out."""
        data = {'title': self.title, 'language': self.meta.get('language', 'en'), 'format': self.format, 'timed': self.timed, 'burn': self.burn, 'scenes': self.scenes, 'clips': clips or {}}
        if self.timed and voice != 'no' and (self.out / 'narration.wav').is_file():
            data['audio'] = 'narration.wav'
            if voice == 'inside':
                import subprocess, wav
                sound = subprocess.run([wav.ffmpeg(), '-v', 'error', '-i', str(self.out / 'narration.wav'), '-c:a', 'aac', '-b:a', '96k', '-ac', '1', '-movflags', 'frag_keyframe+empty_moov', '-f', 'mp4', '-'], capture_output=True, check=True).stdout; data['audio'] = 'data:audio/mp4;base64,' + base64.b64encode(sound).decode()
        lesson = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
        read = lambda n: (ASSETS / n).read_text(encoding='utf-8')
        return (f'<!doctype html>\n<html lang="{html.escape(data["language"])}" dir="{scripts.side(data["language"])}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{html.escape(self.title)}</title>\n'
                f'<style>{self.theme()}\n{read("base.css")}{self.css}</style></head>\n<body><main id="stage">\n{self.body()}\n</main>\n<script>window.LESSON={lesson}</script>\n<script>{read("icons.js")}\n{read("engine.js")}</script></body></html>\n')

    def build(self, clips=None, voice='link', name='slides.html') -> Path:
        self.need(); self.out.mkdir(parents=True, exist_ok=True); f = self.out / name; f.write_text(self.page(clips, voice), encoding='utf-8'); return f
