"""Slides, narration and recordings become a video. Only pictures that differ from the one before are taken, and scenes that did not change are not made again."""
from __future__ import annotations

import hashlib
import json
import math
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2] / x / 'scripts') for x in ('slides', 'voiceover')]
import captions
import files
import footage
import wav
from chrome import Page
from deck import ASSETS, SLIDE

HEIGHTS = {'720': 720, '1080': 1080, '1440': 1440, '2160': 2160}


def wanted(busy, clip_times, frames, fps) -> list:
    """The numbers of the frames that differ from the frame before."""
    out = {0}
    for a, b in busy: out.update(range(min(frames, max(0, math.ceil(a * fps - 1e-6))), min(frames - 1, math.ceil(b * fps - 1e-6)) + 1))
    for t in clip_times: k = math.ceil(t * fps - 1e-6); out.add(k) if 0 <= k < frames else None
    return sorted(k for k in out if k < frames)


def shoot(page_file, todo, size, scale, tell):
    """Takes all pictures, with several browsers at the same time. todo: [(scene, time, file)]"""
    jobs, bad, done, lock = queue.Queue(), [], [0], threading.Lock(); chunk = 45
    for i in range(0, len(todo), chunk): jobs.put(todo[i:i + chunk])
    workers = min(jobs.qsize(), int(os.environ.get('RENDER_WORKERS') or max(1, min(4, (os.cpu_count() or 2) // 2))))

    def work():
        try:
            with Page(*size, scale=scale) as page:
                page.open(f'{page_file}?video', 'window.deck && deck.ready')
                while not bad:
                    try: part = jobs.get_nowait()
                    except queue.Empty: break
                    for scene, t, file in part:
                        page.run(f'deck.finish({scene}, {t:.5f})'); tmp = file.with_suffix('.part'); tmp.write_bytes(page.shot('jpeg', 95)); tmp.replace(file)
                    with lock: done[0] += len(part); tell(f'{done[0]} of {len(todo)} pictures')
                    if page.errors: raise SystemExit('The slides report a mistake: ' + page.errors[0][:300])
        except BaseException as e: bad.append(e)
    threads = [threading.Thread(target=work, daemon=True) for _ in range(workers)]
    for t in threads: t.start()
    for t in threads:
        while t.is_alive(): t.join(.2)
    if bad: raise bad[0]


ONE_LINE = {'wide': dict(width=56, most=12), 'square': dict(width=30, most=7), 'tall': dict(width=24, most=5)}


def cues(lesson):
    """Gives every scene its captions, with times counted from the start of the scene."""
    for c in captions.cues(lesson.scenes, lesson.duration, lines=1, longest=4, shortest=.5, **ONE_LINE[lesson.format]):
        s = next(s for s in reversed(lesson.scenes) if s['start'] <= c['from'] + .05); z = s['start']; s.setdefault('cues', []).append({'from': round(max(0, c['from'] - z), 3), 'to': round(min(s['duration'], c['to'] - z), 3), 'lines': [[[w, round(a - z, 3)] for w, a in l] for l in c['lines']]})


def sound(lesson, folder: Path) -> Path:
    """The narration, or the pieces of it that belong to the chosen scenes."""
    src = lesson.out / 'narration.wav'
    if not lesson.pieces: return src
    a, rate = wav.read(src); new = a[:0]
    for x, y in lesson.pieces: new += wav.fade(a[int(x * rate):int(y * rate)], rate, .02)
    f = folder / 'voice.wav'; wav.write(f, new, rate); return f


def render(lesson, out: Path, *how, **more):
    """Everything that is needed on the way lies in a folder of its own, and goes with it. Next to the result nothing is touched."""
    lesson.out.mkdir(parents=True, exist_ok=True); out.parent.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='render-', dir=lesson.out)); page_file, tmp = lesson.out / f'{folder.name}.html', out.with_name(f'.{folder.name}.mp4')      # the page stands beside the clips, the new video beside the old one
    try: return _render(lesson, out, folder, page_file, tmp, *how, **more)
    finally: page_file.unlink(missing_ok=True); tmp.unlink(missing_ok=True); shutil.rmtree(folder, ignore_errors=True)


def _render(lesson, out, folder, page_file, tmp, height=1080, fps=30, burn=False, draft=False, music=None, tell=print):
    began = time.time(); live = sys.stderr.isatty(); progress = (lambda t: print(f'\r  {t}   ', end='', file=sys.stderr, flush=True)) if live else (lambda t: None)
    if not lesson.timed: raise SystemExit('There is no narration that fits the script yet. Run "voice.py speak" first')
    if lesson.unspoken and not draft: raise SystemExit(f'There is no recording yet for step {", ".join(dict.fromkeys(lesson.unspoken))}. "voice.py speak" orders what is missing. With --draft you get a video without it')
    if len(lesson.sections) != len(lesson.scenes): raise SystemExit(f'{len(lesson.sections)} slides for {len(lesson.scenes)} scenes. Run "slides.py check"')
    mark = lesson.mark(); clips = footage.prepare(lesson, fps, tell); w, h = lesson.size; scale = height / min(w, h)       # the mark now: what somebody changes from here on is not in the video
    if burn: lesson.burn = True; cues(lesson)
    lesson.build(clips, 'no', page_file.name); body = lesson.body(); sections = SLIDE.findall(body); base = hashlib.sha1(''.join([lesson.theme(), SLIDE.sub('', body).strip(), *[(ASSETS / n).read_text(encoding='utf-8') for n in ('base.css', 'engine.js', 'icons.js')], str((fps, scale, lesson.format, burn))]).encode())
    with Page(w, h) as page:
        page.open(f'{page_file}?video', 'window.deck && deck.ready'); busy = page.run('deck.busy()'); bad = page.run('deck.missing')
        if burn:
            page.run((ASSETS / 'audit.js').read_text(encoding='utf-8')); top = lesson.size[1] - {'wide': 125, 'square': 130, 'tall': 440}[lesson.format]
            for i in range(len(lesson.scenes)):
                for t in page.run(f'covered({i}, {top})')[:2]: tell(f'  LOOK  scene {lesson.numbers[i]}: the captions cover "{t}". Show less on this slide, or make an own slide for the short')
    if bad: raise SystemExit('The slides are not finished: ' + '; '.join(bad[:3]))
    store = lesson.out / 'frames'; todo, rows, keep, total = [], [], set(), 0; starts = [round(s['start'] * fps) for s in lesson.scenes] + [round(lesson.duration * fps)]
    for i, s in enumerate(lesson.scenes):
        n = max(1, starts[i + 1] - starts[i]); times = [t if not c['sync'] else t - s['start'] for name, c in clips.items() if f'data-clip="{name}"' in sections[i] for t, _ in c['frames']]
        about = json.dumps([sections[i], n, [[round(x['start'] - s['start'], 3), round(x['end'] - s['start'], 3), [[a, round(b - s['start'], 3)] for a, b, _ in x['words']]] for x in s['steps']], s.get('cues'), {k: c['folder'] for k, c in clips.items() if f'data-clip="{k}"' in sections[i]}, [round(s['start'], 3) if any(c['sync'] for c in clips.values()) else 0]])
        key = base.copy(); key.update(about.encode()); shots = store / key.hexdigest()[:14]; shots.mkdir(parents=True, exist_ok=True); keep.add(shots.name); ks = wanted(busy[i], times, n, fps); total += len(ks)
        for j, k in enumerate(ks):
            f = shots / f'{k:06d}.jpg'; rows.append((f, (ks[j + 1] if j + 1 < len(ks) else n) - k))
            if not f.is_file(): todo.append((i, k / fps, f))
    if todo: shoot(page_file, todo, (w, h), scale, progress)
    if live: print('\r' + ' ' * 40 + '\r', end='', file=sys.stderr)
    listing = folder / 'pictures.txt'; line = lambda f: files.listed(f, pattern_type='none', framerate=fps); listing.write_text('ffconcat version 1.0\n' + ''.join(f'{line(f)}duration {k / fps:.6f}\n' for f, k in rows) + line(rows[-1][0]), encoding='utf-8')
    voice = sound(lesson, folder)
    if music:
        import sound as mixer
        voice = mixer.bed(voice, music, folder / 'mix.wav', lesson.duration)
    esc = lambda t: re_escape(t); chapters = captions.chapters(lesson.scenes, lesson.duration); info = folder / 'chapters.txt'; ends = [t for t, _ in chapters[1:]] + [lesson.duration]
    info.write_text(';FFMETADATA1\n' + f'title={esc(lesson.title)}\n' + ('comment=draft\n' if draft else '') + ''.join(f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={int(a * 1000)}\nEND={int(b * 1000)}\ntitle={esc(t)}\n' for (a, t), b in zip(chapters, ends)), encoding='utf-8')
    quality = ['-preset', 'veryfast', '-crf', '26'] if draft else ['-preset', 'medium', '-crf', '17']
    p = subprocess.run([wav.ffmpeg(), '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(listing), '-i', str(voice), '-i', str(info), '-map', '0:v', '-map', '1:a', '-map_metadata', '2', '-map_chapters', '2',
                        '-vf', f'scale=in_color_matrix=bt601:in_range=full:out_color_matrix=bt709:out_range=limited:flags=bicubic+accurate_rnd+full_chroma_int,format=yuv420p,fps={fps},trim=end_frame={starts[-1]}', '-c:v', 'libx264', *quality, '-profile:v', 'high', '-g', str(fps * 2), '-bf', '2', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                        '-af', footage.both_sides(voice), '-c:a', 'aac', '-b:a', '128k' if draft else '320k', '-ar', '48000', '-t', f'{starts[-1] / fps:.6f}', '-movflags', '+faststart', str(tmp)], capture_output=True, encoding='utf-8', errors='replace')          # no -frames:v here: before ffmpeg 6 it ends the sound as well
    if p.returncode: raise SystemExit('ffmpeg could not write the video: ' + p.stderr.strip()[-400:])
    files.make_room(out, lesson.book); files.put(tmp, out); files.note(out, lesson.book)
    if out.resolve() == (lesson.out / 'lesson.mp4').resolve(): lesson.made_from('lesson.mp4', mark)
    marks = store / 'used.json'; used = json.loads(marks.read_text(encoding='utf-8')) if marks.is_file() else {}; used[out.name] = sorted(keep); marks.write_text(json.dumps(used), encoding='utf-8'); alive = {k for v in used.values() for k in v}
    for old in store.iterdir():
        if old.is_dir() and old.name not in alive and time.time() - old.stat().st_mtime > 3600: shutil.rmtree(old, ignore_errors=True)      # a second render may be using a new one
    tell(f'{out}: {captions.clock(lesson.duration)} min, {round(w * scale)} x {round(h * scale)}, {fps} fps, {out.stat().st_size / 1e6:.1f} MB. {len(todo)} pictures taken, {total - len(todo)} reused, {time.time() - began:.0f} s')
    return out


def re_escape(t: str) -> str:
    for c in '\\=;#': t = t.replace(c, '\\' + c)
    return t.replace('\n', ' ')
