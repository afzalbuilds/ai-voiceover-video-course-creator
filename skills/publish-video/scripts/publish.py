#!/usr/bin/env python3
"""Everything between a finished video and the people who should find it.

    publish.py thumbnail lesson/              pictures from thumbnail.html, and a preview in the sizes in which people really see them
    publish.py text lesson/                   publish.md becomes title, description with chapters and tags for YouTube, checked
    publish.py text landing.md --for udemy    checks the texts of a course page
    publish.py page lesson/ --url https://…   a web page of your own: player, captions, chapters, transcript, data for search engines
    publish.py scorm a/ b/ -o course.zip      a course package for Moodle, Canvas, Blackboard, TalentLMS and other learning platforms
    publish.py stream lesson/                 HLS files: the player picks the quality that fits the connection

A lesson is a folder that "video.py render" has finished, or any video file (captions with the same name next to it are used).
Nothing is uploaded.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent; NEED = HERE.parents[1]; ASSETS = HERE.parent / 'assets'
for other in ('edit-video', 'slides', 'voiceover'):
    if not (NEED / other / 'scripts').is_dir(): raise SystemExit(f'The skill "{other}" must be installed next to this one: {NEED / other} is missing')
sys.path[:0] = [str(HERE), *(str(NEED / x / 'scripts') for x in ('edit-video', 'slides', 'voiceover'))]
import captions
import files
import footage
import wav
from script import side

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, 'reconfigure'): stream.reconfigure(encoding='utf-8', errors='replace')

esc = lambda t: html.escape(str(t), True)
MADE = 'video-course-creator'                                 # stands in every page and stream that is made here, so that nothing else is replaced


def report(rows) -> int:
    for level, what in rows: print(f'  {level.upper():4}  {what}')
    return 1 if any(level == 'fix' for level, _ in rows) else 0


class Movie:
    """A finished lesson folder or a single video, with everything that is known about it."""

    def __init__(self, path, title=''):
        path = Path(path); self.lesson = None; self.sections = []
        if path.is_dir():
            from deck import Lesson
            self.lesson = l = Lesson(path); self.file = l.out / 'lesson.mp4'
            if not self.file.is_file(): raise SystemExit(f'{self.file} does not exist yet. "video.py render {path}" makes it')
            if self.file.stat().st_mtime < (l.out / 'narration.json').stat().st_mtime if (l.out / 'narration.json').is_file() else False: print(f'  LOOK  {self.file} is older than the narration. Render it again')
            self.title, self.language = title or l.title, l.meta.get('language', 'en'); self.folder = path
            if l.timed: self.chapters = captions.chapters(l.scenes, l.duration); self.sections = [(s['title'], s['start'], [x['text'] for x in s['steps']]) for s in l.scenes]
        else:
            if not path.is_file(): raise SystemExit(f'{path} does not exist')
            self.file, self.folder, self.title, self.language = path, path.parent, title or path.stem.replace('_', ' ').replace('-', ' '), 'en'
        self.info = footage.probe(self.file); self.duration = self.info['duration']
        if not self.info['video']: raise SystemExit(f'{self.file} has no picture')
        if not hasattr(self, 'chapters'): self.chapters = [(float(c['start_time']), c.get('tags', {}).get('title', '')) for c in self.info['chapters'] if c.get('tags', {}).get('title')]
        self.subs = next((self.file.with_suffix(e) for e in ('.vtt', '.srt') if self.file.with_suffix(e).is_file()), None); self.rows = captions.read(self.subs) if self.subs else []
        if not self.sections and self.rows: self.sections = [('', 0.0, [' '.join(' '.join(l) for _, _, l in self.rows[i:i + 6]) for i in range(0, len(self.rows), 6)])]
        self.meta, self.about = front(self.folder / 'publish.md') if path.is_dir() and (self.folder / 'publish.md').is_file() else ({}, '')

    @property
    def size(self): return footage.size(self.info)

    def poster(self, out: Path) -> Path:
        ready = self.lesson and self.lesson.out / 'thumbnail-1.jpg'
        if ready and ready.is_file(): shutil.copyfile(ready, out)
        else: subprocess.run([wav.ffmpeg(), '-v', 'error', '-y', '-ss', f'{min(8, self.duration * .3):.2f}', '-i', str(self.file), '-frames:v', '1', '-vf', footage.as_jpg(footage.probe(self.file)['video'], '1280:-2'), '-q:v', '3', str(out)], check=True)
        return out


def front(path: Path) -> tuple:
    """(the lines between --- as a dictionary, the text below them)"""
    t = re.sub(r'<!--.*?-->', '', files.read(path), flags=re.S); m = re.match(r'\s*---\s*\n(.*?)\n---\s*\n?(.*)', t, re.S)
    if not m: return {}, t.strip()
    return {k.strip().lower(): v.strip() for k, _, v in (l.partition(':') for l in m[1].splitlines() if ':' in l)}, m[2].strip()


# ---- thumbnails ----
FIRST = '''<!-- One section is one version. YouTube can test up to three against each other.
     At most four or five words, not the ones from the title. <em> marks the word that counts. The lower right corner stays empty, the running time lies there. -->

<section class="slide thumb side">
  <h1>... <em>...</em>?</h1>
  <svg data-icon="search"></svg>
</section>

<section class="slide thumb side dark">
  <h1>... <em>...</em></h1>
  <svg data-icon="bulb"></svg>
</section>

<section class="slide thumb versus">
  <div><svg data-icon="cross"></svg><h1>...</h1></div>
  <div><svg data-icon="check"></svg><h1>...</h1></div>
  <b class="vs">vs</b>
</section>
'''


def cmd_thumbnail(args):
    import slides
    from chrome import Page
    from deck import ASSETS as DECK, Lesson
    folder = Path(args.lesson); source = folder if folder.suffix == '.html' else folder / 'thumbnail.html'
    if not source.is_file():
        if not folder.is_dir(): raise SystemExit(f'{folder} is not a folder with a lesson and not an .html file' if folder.exists() else f'{folder} does not exist')
        source.write_text(FIRST, encoding='utf-8'); print(f'{source}: three versions to fill in. Replace every "...", then run this again'); return 0
    deck = Lesson(source); deck.need(); n = len(deck.sections)
    if not n: raise SystemExit(f'{source} has no <section class="slide thumb">')
    deck.format, deck.size, deck.timed, deck.css, deck.scenes = 'wide', (1920, 1080), False, (ASSETS / 'thumb.css').read_text(encoding='utf-8'), [{'title': '', 'steps': []} for _ in range(n)]
    page_file = deck.build(None, 'no', 'thumbnail.html'); title = args.title or (front(source.parent / 'publish.md')[0].get('title') if (source.parent / 'publish.md').is_file() else '') or deck.title; found, small = [], []; words = lambda t: re.findall(r"[^\W_]+(?:[.'’-][^\W_]+)*", t.lower())
    if '...' in deck.text: found.append(('fix', '"..." is still in thumbnail.html'))
    with Page(1920, 1080) as page:
        page.open(f'{page_file}?video', 'window.deck && deck.ready'); page.run((DECK / 'audit.js').read_text(encoding='utf-8')); found += [('fix', m) for m in page.run('deck.missing')]
        for i in range(n):
            page.run(f'deck.finish({i})'); texts = page.run(f'visible({i})'); who = f'version {i + 1}: ' if n > 1 else ''; say = [w for t in texts if not t['code'] for w in words(t['text'])]
            if len(say) > 5: found.append(('fix' if len(say) > 9 else 'look', f'{who}{len(say)} words. Four or five can be read at a glance'))
            for t in texts:
                low = 56 if t['code'] else 110
                if t['size'] < low: found.append(('fix' if t['size'] < low * .65 else 'look', f'{who}"{t["text"]}" is {t["size"] * 360 / 1920:.0f} px high on a phone. Make it larger or leave it out'))
                if t['x'] < 20 or t['r'] > 1900 or t['y'] < 16 or t['b'] > 1064: found.append(('fix', f'{who}"{t["text"]}" leaves the picture'))
                if t['r'] > 1500 and t['b'] > 850: found.append(('fix' if t['r'] > 1620 and t['b'] > 930 else 'look', f'{who}"{t["text"]}" lies where the running time is shown'))
                if t['touch']: found.append(('fix', f'{who}"{t["text"]}" runs into the picture beside it. Use class="long" for smaller letters, or shorter words'))
            found += [(level, who + what) for level, what in slides.weak(page, texts, (1920, 1080))]; same = [w for w in say if w in words(title)]
            if title and len(say) > 1 and len(same) > len(say) * .6: found.append(('look', f'{who}says the same as the title. Together they should tell more than one of them'))
            jpg = base64.b64decode(page.call('Page.captureScreenshot', format='jpeg', quality=92, clip=dict(x=0, y=0, width=1920, height=1080, scale=2 / 3))['data']); (deck.out / f'thumbnail-{i + 1}.jpg').write_bytes(jpg); small.append(jpg)
        page.size(1920, 1080, 2)
        for i in range(n): page.run(f'deck.finish({i})'); (deck.out / f'thumbnail-{i + 1}.png').write_bytes(page.shot())
        movie = deck.out / 'lesson.mp4'; long = captions.clock(footage.probe(movie)['duration']) if movie.is_file() else '8:24'; out = preview(page, small, title, long, deck.out / 'thumbnails.png')
    page_file.unlink(); print(f'{deck.out}: thumbnail-1.png' + (f' to thumbnail-{n}.png' if n > 1 else '') + f' (3840 x 2160) and the same as .jpg (1280 x 720)\n{out}: how they look on a phone, in the search and beside a video, on white and on black. Look at it before you choose'); return report(found)


def preview(page, pictures, title, long, out: Path) -> Path:
    def block(jpg, w, side):
        img = f'<span class="pic" style="width:{w}px;height:{w * 9 // 16}px"><img src="data:image/jpeg;base64,{base64.b64encode(jpg).decode()}"><b>{long}</b></span>'
        return f'<div class="{"row" if side else "col"}" style="width:{w + 190 if side else w}px">{img}<p style="font-size:{14 if side else 16}px">{esc(title)}</p></div>'
    rows = ''.join('<section>' + ''.join(f'<div class="{ground}">{block(j, 360, False)}{block(j, 246, False)}{block(j, 168, True)}</div>' for ground in ('white', 'black')) + '</section>' for j in pictures)
    text = f'''<!doctype html><meta charset="utf-8"><style>body{{margin:0;width:2160px;font:500 16px/1.35 Roboto,Arial,sans-serif}}section{{display:flex}}section>div{{display:flex;gap:30px;align-items:flex-start;padding:26px 30px;width:1080px;box-sizing:border-box}}.white{{background:#fff;color:#0f0f0f}}.black{{background:#0f0f0f;color:#f1f1f1}}
.pic{{position:relative;display:block;flex:none}}.pic img{{width:100%;height:100%;border-radius:10px;display:block}}.pic b{{position:absolute;right:6px;bottom:6px;background:rgba(0,0,0,.8);color:#fff;font-size:12px;font-weight:500;padding:1px 5px;border-radius:4px}}p{{margin:9px 0 0;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}}.row{{display:flex;gap:10px}}.row p{{margin:0}}</style>{rows}'''
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / 'preview.html'; f.write_text(text, encoding='utf-8'); page.size(2160, 800); page.open(str(f), '[...document.images].every(i => i.complete)')
        out.write_bytes(page.whole(2160))
    return out


# ---- titles, descriptions, course pages ----
TEXT = '''---
title: {title}
title 2:
title 3:
search: ...
tags:
hashtags:
ai: {ai}
---
<!-- The first two lines are seen before "more": say what the viewer can do afterwards, with the words they would search for.
     "search" is the phrase people type. "ai" says what AI made and is added at the end, for example: the narration is an AI copy of my own voice.
     Chapters are added from the script. -->
...

What you need: ...

Links:
...
'''


def spoken_by(lesson) -> str:
    """What the narration is, for the line about AI: nothing when a person spoke."""
    f = lesson.out / 'narration.json'; voice = json.loads(f.read_text(encoding='utf-8')).get('voice', '') if f.is_file() else ''
    return '' if not voice or voice == 'own recording' else 'the narration is a computer voice' if voice.startswith('system') else 'the narration is an AI voice'


def cmd_text(args):
    path = Path(args.lesson)
    if args.platform == 'udemy': return landing(path if path.suffix == '.md' else path / 'landing.md')
    m = Movie(path) if (path / 'build' / 'lesson.mp4').is_file() or path.is_file() else None; folder = path if path.is_dir() else path.parent; f = folder / 'publish.md'
    from deck import Lesson
    lesson = Lesson(folder)
    if not f.is_file(): f.write_text(TEXT.format(title=lesson.title, ai=spoken_by(lesson)), encoding='utf-8'); print(f'{f}: fill it in, then run this again'); return 0
    meta, body = front(f); out, found = [], []; say = lambda level, what: found.append((level, what)); title, phrase = meta.get('title', ''), meta.get('search', '').strip('. '); tags = [t.strip() for t in meta.get('tags', '').split(',') if t.strip()]; hashes = ['#' + re.sub(r'\W', '', h) for h in meta.get('hashtags', '').replace(',', ' ').split()]
    marks = m.chapters if m else captions.chapters(lesson.scenes, lesson.duration) if lesson.timed else []
    if len(marks) > 2: body += '\n\nChapters:\n' + '\n'.join(f'{captions.clock(a)} {t}' for a, t in marks)
    if meta.get('ai'): body += f'\n\nMade with the help of AI: {meta["ai"].rstrip(".")}.'
    if hashes: body += '\n\n' + ' '.join(hashes)
    titles = [(k, meta[k]) for k in ('title', 'title 2', 'title 3') if meta.get(k)]
    if not title: say('fix', 'there is no title')
    if '...' in files.read(f).split('-->')[-1] or phrase == '' and meta.get('search'): say('fix', '"..." is still in publish.md')
    for k, t in titles:
        if len(t) > 100: say('fix', f'{k} has {len(t)} letters, 100 are allowed')
        elif len(t) > 70: say('look', f'{k} has {len(t)} letters. Lists cut it off, so the important words must come first')
        if re.search(r'[<>]', t): say('fix', f'{k}: YouTube does not accept < and >')
        if len(re.findall(r'\b[A-Z]{4,}\b', t)) > 1: say('look', f'{k}: more than one word in capitals looks like shouting')
        if len(re.findall(r'[\U0001F300-\U0001FAFF\u2600-\u27BF]', t)) > 1: say('look', f'{k}: more than one emoji')
        missing = [w for w in re.findall(r'\w+', phrase.lower()) if len(w) > 2 and not says(t, w)]
        if phrase and k == 'title' and missing: say('look', f'title: people search for "{phrase}", but the title does not say {", ".join(chr(34) + w + chr(34) for w in missing)}')
    if phrase and not all(says(body[:300], w) for w in re.findall(r'\w+', phrase.lower()) if len(w) > 2): say('look', f'the first lines of the description do not say "{phrase}"')
    if len(body.encode()) > 5000: say('fix', f'the description has {len(body.encode())} bytes, 5000 are allowed')
    if re.search(r'[<>]', body): say('fix', 'description: YouTube does not accept < and >')
    if re.search(r'(?<![/\w.@])www\.\w', body): say('look', 'links need https:// at the start, or they cannot be clicked')
    if len(hashes) > 60: say('fix', 'more than 60 hashtags: YouTube then ignores all of them')
    elif len(hashes) > 5: say('look', f'{len(hashes)} hashtags. Three are shown, and too many look like spam')
    size = sum(len(t) + (2 if ' ' in t else 0) for t in tags) + max(0, len(tags) - 1)
    if size > 500: say('fix', f'the tags have {size} letters, 500 are allowed')
    if lesson.timed and not marks: say('look', 'no chapters: YouTube wants at least three of ten seconds or more')
    for at, rows in captions.groups(lesson.scenes, lesson.duration) if lesson.timed and marks else []:
        if len(rows) > 1: name = max(rows, key=lambda r: r[0])[1]; say('look', f'chapters: YouTube wants ten seconds or more, so {" and ".join(chr(34) + t + chr(34) for _, t in rows if t != name)} went into "{name}" ({captions.clock(at)})')
    image = next((folder / 'build' / n for n in ('thumbnail-1.png',) if (folder / 'build' / n).is_file()), None); subs = next((folder / 'build' / n for n in ('lesson.srt',) if (folder / 'build' / n).is_file()), None)
    out = ['# Title\n', *(t for _, t in titles), '\n# Description\n', body, '\n# Tags\n', ', '.join(tags) or '(none)', '\n# In YouTube Studio\n',
           f'- Thumbnail: {image.name if image else "missing, make one with: publish.py thumbnail"}' + ('. With more than one title or thumbnail, use "A/B testing" on a computer' if len(titles) > 1 or (folder / 'build' / 'thumbnail-2.png').is_file() else ''), f'- Captions: {subs.name if subs else "missing"}, language {lesson.meta.get("language", "en")}. Upload them, the automatic ones misspell technical words',
           '- "AI use": answer it truthfully. A copy of your own voice, and help with script, slides or captions, need no label. Realistic pictures or voices of other people, places or events do', '- Audience ("made for kids"): only you can answer this', '- Playlist, end screen, and a pinned comment with your question to the viewers']
    r = folder / 'build' / 'youtube.md'; files.save(r, '\n'.join(out) + '\n', r.parent / 'made.json'); print(f'{r}: ready to copy. {len(title)} letters in the title, {len(body.encode())} of 5000 bytes in the description, {len(marks)} chapters'); return report(found)


COURSE = '''---
title: ...
subtitle: ...
ai: ...
---
<!-- The course page on Udemy or your own site. "ai" says what AI made, Udemy asks for it in the description. -->

## Goals
- ...

## Requirements
- ...

## Audience
- ...

## Description
...
'''


def says(text, word):
    """Is the word in the text? "set up" counts as "setup", "work" as "works"."""
    return (word[:-1] if len(word) > 3 and word.endswith('s') else word) in re.sub(r'[\W_]+', '', text.lower())


def landing(f: Path) -> int:
    if not f.is_file(): f.write_text(COURSE, encoding='utf-8'); print(f'{f}: fill it in, then run this again'); return 0
    meta, body = front(f); found = []; say = lambda level, what: found.append((level, what)); part = {m[1].strip().lower(): m[2].strip() for m in re.finditer(r'^## (.+?)\n(.*?)(?=^## |\Z)', body, re.S | re.M)}; items = lambda k: [l[2:].strip() for l in part.get(k, '').splitlines() if l.startswith('- ')]; text = part.get('description', ''); ai = meta.get('ai', '').strip('. ')
    for k, most in (('title', 60), ('subtitle', 120)):
        if not meta.get(k): say('fix', f'no {k}')
        elif len(meta[k]) > most: say('fix', f'the {k} has {len(meta[k])} letters, {most} are allowed')
    if '...' in re.sub(r'<!--.*?-->', '', files.read(f), flags=re.S): say('fix', f'"..." is still in {f.name}')
    goals = items('goals')
    if len(goals) < 4: say('fix', f'at least 4 goals are needed, there {"is 1" if len(goals) == 1 else f"are {len(goals)}"}')
    for g in goals:
        if len(g) > 160: say('look', f'the goal "{g[:40]}…" has {len(g)} letters, the form takes 160')
        if re.match(r'(?i)(understand|learn|know|be familiar)\b', g): say('look', f'the goal "{g[:40]}…": say what people can do afterwards, for example build, set up, find, explain')
    for k in ('requirements', 'audience'):
        if not items(k): say('look', f'nothing under "{k.capitalize()}"')
    if len(text.split()) < 200: say('look', f'the description has {len(text.split())} words, the form asks for 200')
    if re.search(r'https?://|www\.', text): say('fix', 'Udemy does not allow links in the description')
    if not ai and not re.search(r'\bAI\b|artificial intelligence', text): say('look', 'if AI made the voice, the pictures or the texts, Udemy wants to read that in the description')
    elif ai and not re.search(r'\bAI\b|artificial intelligence', text): say('look', f'add to the description: "This course contains the use of artificial intelligence: {ai}."')
    print(f'{f}: goals {len(goals)}, words of description {len(text.split())}'); return report(found or [('ok', 'nothing to fix')])


# ---- web page, course package, streaming ----
def data(m: Movie, url, video, image, date) -> dict:
    """What search engines read: schema.org VideoObject with the chapters as clips."""
    s = round(m.duration); marks = m.chapters; ends = [a for a, _ in marks[1:]] + [m.duration]
    d = {'@context': 'https://schema.org', '@type': 'VideoObject', 'name': m.title, 'description': about(m), 'thumbnailUrl': [image], 'uploadDate': date, 'duration': f'PT{s // 3600}H{s // 60 % 60}M{s % 60}S', 'contentUrl': video, 'inLanguage': m.language}
    if marks: d['hasPart'] = [{'@type': 'Clip', 'name': t, 'startOffset': int(a), 'endOffset': int(b), 'url': f'{url}{"&" if "?" in url else "?"}t={int(a)}'} for (a, t), b in zip(marks, ends)]
    if m.sections: d['transcript'] = ' '.join(x for _, _, ps in m.sections for x in ps)
    return d


def about(m): return re.sub(r'\s+', ' ', m.about.split('\n\n')[0]).strip() or m.meta.get('description') or (re.sub(r'\s+', ' ', ' '.join(m.sections[0][2]))[:150].rsplit(' ', 1)[0] + ' …' if m.sections else m.title)


def links(t): return re.sub(r'https?://[^\s<]+[^\s<.,;:!?)]', lambda x: f'<a href="{x[0]}">{x[0]}</a>', t)


LABELS = {'en': ('Chapters', 'Transcript'), 'de': ('Kapitel', 'Transkript'), 'fr': ('Chapitres', 'Transcription'), 'es': ('Capítulos', 'Transcripción'), 'pt': ('Capítulos', 'Transcrição'), 'it': ('Capitoli', 'Trascrizione'),
          'nl': ('Hoofdstukken', 'Transcriptie'), 'pl': ('Rozdziały', 'Transkrypcja'), 'tr': ('Bölümler', 'Transkript'), 'ru': ('Главы', 'Расшифровка'), 'id': ('Bab', 'Transkrip'), 'vi': ('Chương', 'Bản chép lời'), 'ar': ('الفصول', 'نص الفيديو'),
          'ur': ('ابواب', 'ویڈیو کا متن'), 'fa': ('فصل‌ها', 'متن ویدیو'), 'he': ('פרקים', 'תמליל'), 'hi': ('अध्याय', 'वीडियो का पाठ'), 'zh': ('章节', '文字稿'), 'ja': ('チャプター', '文字起こし'), 'ko': ('챕터', '스크립트')}


def seal(text: str) -> str:
    """The page with a number that shows later whether somebody changed it by hand."""
    return text.replace(f'content="{MADE}"', f'content="{MADE} {hashlib.sha1(text.encode()).hexdigest()[:12]}"', 1)


def room(m: Movie, folder: Path):
    """A page goes into an empty folder, in the place of an older one, or beside its own video. Nothing else is overwritten."""
    f = folder / 'index.html'; there = [n for n in ('video.mp4', 'poster.jpg', 'captions.vtt') if (folder / n).exists() and not any(x and os.path.samefile(folder / n, x) for x in (m.file, m.subs))]
    if not f.is_file():
        if there: raise SystemExit(f'{folder} already holds {", ".join(there)}. Give an empty folder with -o')
        return
    old = files.read(f, False); sign = re.search(f'content="{MADE}(?: \\w+)?"', old)
    if not sign: raise SystemExit(f'{f} is another page. Give an empty folder with -o')
    if seal(old.replace(sign[0], f'content="{MADE}"', 1)) != old: files.make_room(f)


def write_page(m: Movie, folder: Path, head='', scorm=False) -> list:
    """index.html with the video, captions and poster next to it. Returns the names of the files."""
    folder.mkdir(parents=True, exist_ok=True); names = ['index.html', 'video.mp4', 'poster.jpg']; w, h = m.size; track = ''
    if not ((folder / 'video.mp4').exists() and os.path.samefile(m.file, folder / 'video.mp4')): shutil.copyfile(m.file, folder / 'video.mp4')
    m.poster(folder / 'poster.jpg')
    if m.rows: (folder / 'captions.vtt').write_text(captions.body(m.rows), encoding='utf-8'); names.append('captions.vtt'); track = f'<track kind="captions" src="captions.vtt" srclang="{esc(m.language)}" label="{esc(m.language.upper())}">'
    chapters, transcript = LABELS.get(re.split(r'[-_]', m.language)[0].lower(), LABELS['en'])
    marks = f'<nav aria-label="{chapters}">\n<h2>{chapters}</h2>\n<ol>\n' + '\n'.join(f'<li><button type="button" value="{a:.2f}"><span>{captions.clock(a)}</span>{esc(t)}</button></li>' for a, t in m.chapters) + '\n</ol>\n</nav>' if m.chapters else ''
    words = f'<details class="words">\n<summary>{transcript}</summary>\n' + '\n'.join((f'<h3>{esc(t)}</h3>\n' if t else '') + '\n'.join(f'<p>{esc(p)}</p>' for p in ps) for t, _, ps in m.sections) + '\n</details>' if m.sections else ''
    if scorm: shutil.copyfile(ASSETS / 'scorm.js', folder / 'scorm.js'); names.append('scorm.js')
    fill = {'language': esc(m.language), 'side': side(m.language), 'title': esc(m.title), 'about': esc(about(m)), 'head': head, 'ratio': f'{w}/{h}', 'poster': 'poster.jpg', 'video': 'video.mp4', 'track': track, 'text': f'<p class="about">{links(esc(m.about))}</p>' if m.about else '', 'chapters': marks, 'transcript': words, 'scripts': '<script>window.SCORM = true</script>\n<script src="scorm.js"></script>' if scorm else ''}
    text = (ASSETS / 'player.html').read_text(encoding='utf-8')
    if scorm: text = text.replace('<script>\n(() => {', '<script>window.SCORM = true</script>\n<script>\n(() => {', 1); fill['scripts'] = '<script src="scorm.js"></script>'
    (folder / 'index.html').write_text(seal(re.sub(r'\{\{(\w+)\}\}', lambda x: fill[x[1]], text)), encoding='utf-8'); return names


def cmd_page(args):
    m = Movie(args.lesson, args.title); out = Path(args.out) if args.out else (m.lesson.out if m.lesson else m.folder) / 'web'; url = args.url.rstrip('/') + '/' if args.url and not args.url.endswith('.html') else args.url; head = ''
    if url:
        base = url.rsplit('/', 1)[0] + '/'; date = args.date or datetime.now().astimezone().replace(microsecond=0).isoformat(); d = data(m, url, args.video or base + 'video.mp4', args.image or base + 'poster.jpg', date)
        head = f'<link rel="canonical" href="{esc(url)}">\n<meta property="og:type" content="video.other">\n<meta property="og:title" content="{esc(m.title)}">\n<meta property="og:description" content="{esc(about(m))}">\n<meta property="og:url" content="{esc(url)}">\n<meta property="og:image" content="{esc(d["thumbnailUrl"][0])}">\n<meta property="og:video" content="{esc(d["contentUrl"])}">\n<meta name="twitter:card" content="summary_large_image">\n<script type="application/ld+json">\n{json.dumps(d, ensure_ascii=False, indent=1).replace("</", chr(60) + chr(92) + "/")}\n</script>'
    room(m, out); names = write_page(m, out, head); print(f'{out}: {", ".join(names)}. Open index.html to try it' + ('' if url else '. With --url it also gets the data that search engines need')); return 0 if m.rows else report([('look', 'no captions: many people need them, and search engines read them')])


def cmd_scorm(args):
    movies = [Movie(x) for x in args.lessons]; out = Path(args.out); title = args.title or (movies[0].title if len(movies) == 1 else out.stem.replace('-', ' ')); name = re.sub(r'[^A-Za-z0-9_-]+', '-', args.id or title).strip('-') or 'course'; name = name if name[0].isalpha() else 'c-' + name
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp); items, parts = [], []
        for i, m in enumerate(movies, 1):
            names = write_page(m, root / f'{i:02d}', scorm=True); items.append(f'      <item identifier="item-{i}" identifierref="lesson-{i}" isvisible="true"><title>{esc(m.title)}</title></item>'); parts.append(f'    <resource identifier="lesson-{i}" type="webcontent" adlcp:scormtype="sco" href="{i:02d}/index.html">\n' + '\n'.join(f'      <file href="{i:02d}/{f}"/>' for f in names) + '\n    </resource>')
        (root / 'imsmanifest.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<manifest identifier="' + name + '" version="1.0" xmlns="http://www.imsproject.org/xsd/imscp_rootv1p1p2" xmlns:adlcp="http://www.adlnet.org/xsd/adlcp_rootv1p2" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://www.imsproject.org/xsd/imscp_rootv1p1p2 imscp_rootv1p1p2.xsd http://www.adlnet.org/xsd/adlcp_rootv1p2 adlcp_rootv1p2.xsd">\n  <metadata>\n    <schema>ADL SCORM</schema>\n    <schemaversion>1.2</schemaversion>\n  </metadata>\n  <organizations default="course">\n    <organization identifier="course">\n      <title>' + esc(title) + '</title>\n' + '\n'.join(items) + '\n    </organization>\n  </organizations>\n  <resources>\n' + '\n'.join(parts) + '\n  </resources>\n</manifest>\n', encoding='utf-8')
        if out.is_file() and not (zipfile.is_zipfile(out) and 'imsmanifest.xml' in zipfile.ZipFile(out).namelist()): files.make_room(out)
        out.parent.mkdir(parents=True, exist_ok=True); new = out.with_name(f'.{out.name}.part')
        with zipfile.ZipFile(new, 'w', zipfile.ZIP_DEFLATED) as z:
            for f in sorted(root.rglob('*')): z.write(f, f.relative_to(root).as_posix(), zipfile.ZIP_STORED if f.suffix in ('.mp4', '.jpg') else None) if f.is_file() else None
        files.put(new, out)
    print(f'{out}: SCORM 1.2, {len(movies)} lesson{"s" if len(movies) > 1 else ""}, {out.stat().st_size / 1e6:.1f} MB. A lesson counts as completed after 90 percent. Try it in a test course before you give it to students')


LADDER = ((2160, '16M', 192), (1440, '9M', 192), (1080, '5M', 128), (720, '2800k', 128), (480, '1200k', 128), (360, '700k', 128))


OURS = re.compile(r'master\.m3u8|(\d+|sound|captions)/(index\.m3u8|init\w*\.mp4|\d+\.m4s|captions\.vtt)|(.*/)?(\.DS_Store|Thumbs\.db)')


def clear(out: Path, sure=False):
    """Makes room for a stream. Only the files of an older one are deleted."""
    here = {f: bool(OURS.fullmatch(f.relative_to(out).as_posix())) for f in out.rglob('*') if f.is_file() or f.is_symlink()}; master = out / 'master.m3u8'
    if not sure and (out.exists() and not out.is_dir() or not all(here.values()) or here and not (master.is_file() and MADE in files.read(master, False))): raise SystemExit(f'{out} holds other files. Give an empty folder with -o')
    for f, ours in here.items(): f.unlink() if ours else None
    for d in sorted((d for d in out.rglob('*') if d.is_dir()), reverse=True): d.rmdir() if not any(d.iterdir()) else None


def cmd_stream(args):
    m = Movie(args.lesson, args.title); out = Path(args.out) if args.out else (m.lesson.out if m.lesson else m.folder) / 'stream'; w, h = m.size; steps = [x for x in LADDER if x[0] <= min(w, h)][:4] or [(min(w, h), '700k', 128)]; fps = max(1, round(footage.rate(m.info['video']['avg_frame_rate']))); n = len(steps); shape = (lambda s: f'scale=-2:{s}') if w >= h else (lambda s: f'scale={s}:-2')
    clear(out); out.mkdir(parents=True, exist_ok=True); graph = f'[0:v]fps={fps},split={n}' + ''.join(f'[a{i}]' for i in range(n)) + ';' + ';'.join(f'[a{i}]{shape(s)}:flags=lanczos,format=yuv420p[v{i}]' for i, (s, _, _) in enumerate(steps)); double = lambda r: str(int(r[:-1]) * 2) + r[-1]
    args_v = [y for i, (s, r, _) in enumerate(steps) for y in ('-map', f'[v{i}]', f'-crf:v:{i}', '20', f'-maxrate:v:{i}', r, f'-bufsize:v:{i}', double(r))]; names = ' '.join(f'v:{i},agroup:sound,name:{s}' for i, (s, _, _) in enumerate(steps)) + (' a:0,agroup:sound,name:sound,default:yes' + (f',language:{m.language[:2]}' if m.language else '') if m.info['audio'] else '')
    if not m.info['audio']: names = names.replace(',agroup:sound', '')
    try: p = subprocess.run([wav.ffmpeg(), '-v', 'error', '-y', '-i', str(m.file.resolve()), '-filter_complex', graph, *args_v, *(['-map', '0:a:0', '-c:a', 'aac', '-b:a', '128k', '-ac', '2'] if m.info['audio'] else []), '-c:v', 'libx264', '-preset', 'medium', '-profile:v', 'high', '-g', str(fps * 2), '-keyint_min', str(fps * 2), '-sc_threshold', '0', '-f', 'hls', '-hls_time', '4', '-hls_playlist_type', 'vod', '-hls_segment_type', 'fmp4', '-hls_flags', 'independent_segments', '-hls_fmp4_init_filename', 'init.mp4', '-hls_segment_filename', '%v/%03d.m4s', '-master_pl_name', 'master.m3u8', '-var_stream_map', names, '%v/index.m3u8'], cwd=out, capture_output=True, encoding='utf-8', errors='replace')
    except BaseException: clear(out, True); raise                                         # stopped: half a stream is of no use
    if p.returncode: clear(out, True); raise SystemExit('ffmpeg: ' + p.stderr.strip()[-400:])
    master = out / 'master.m3u8'; t = master.read_text(encoding='utf-8').replace('#EXTM3U\n', f'#EXTM3U\n# {MADE}\n', 1)
    if m.rows:
        (out / 'captions').mkdir(exist_ok=True); (out / 'captions' / 'captions.vtt').write_text(captions.body(m.rows), encoding='utf-8'); (out / 'captions' / 'index.m3u8').write_text(f'#EXTM3U\n#EXT-X-VERSION:3\n#EXT-X-TARGETDURATION:{int(m.duration) + 1}\n#EXT-X-PLAYLIST-TYPE:VOD\n#EXTINF:{m.duration:.3f},\ncaptions.vtt\n#EXT-X-ENDLIST\n', encoding='utf-8')
        t = re.sub(r'(#EXT-X-STREAM-INF:[^\n]*)', r'\1,SUBTITLES="captions"', t).replace('#EXT-X-STREAM-INF', f'#EXT-X-MEDIA:TYPE=SUBTITLES,GROUP-ID="captions",NAME="{m.language.upper()}",LANGUAGE="{m.language}",DEFAULT=NO,AUTOSELECT=YES,URI="captions/index.m3u8"\n#EXT-X-STREAM-INF', 1)
    master.write_text(t, encoding='utf-8')
    print(f'{out}: master.m3u8 with {", ".join(str(s) for s, _, _ in steps)} lines' + (' and captions' if m.rows else '') + f', {sum(f.stat().st_size for f in out.rglob("*") if f.is_file()) / 1e6:.1f} MB. Upload the whole folder. Safari and current Chrome play it as it is, for Firefox and older browsers add hls.js')


def main():
    ap = argparse.ArgumentParser(prog='publish.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest='cmd', required=True, metavar='command')

    def add(name, run, text, *parts):
        c = sub.add_parser(name, help=text, description=text); c.set_defaults(run=run)
        for flags, more in parts: c.add_argument(*flags.split(), **more)
    lesson, title, out = ('lesson', dict(help='a finished lesson folder, or a video file')), ('--title', dict(default='')), ('-o --out', dict())
    add('thumbnail', cmd_thumbnail, 'pictures from thumbnail.html, with a preview', ('lesson', dict(help='the lesson folder, or an .html file')), title)
    add('text', cmd_text, 'title, description and tags from publish.md, checked', ('lesson', dict(help='the lesson folder, or landing.md of a course')), ('--for', dict(dest='platform', choices=['youtube', 'udemy'], default='youtube')))
    add('page', cmd_page, 'a web page of your own with the video', lesson, title, ('--url', dict(default='', help='where the page will be, for example https://example.com/dns/')), ('--video', dict(default='', help='address of the video, if it lies somewhere else')), ('--image', dict(default='', help='address of the preview picture')), ('--date', dict(default='', help='date of publication, 2026-12-31T09:00:00+01:00')), out)
    add('scorm', cmd_scorm, 'a course package for learning platforms', ('lessons', dict(nargs='+', help='lesson folders or videos, in order')), title, ('--id', dict(default='', help='a fixed name for the package, so that a new version replaces the old one')), ('-o --out', dict(default='course.zip')))
    add('stream', cmd_stream, 'HLS files in several qualities', lesson, title, out)
    args = ap.parse_args(); return args.run(args) or 0


if __name__ == '__main__': sys.exit(main())
