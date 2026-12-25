"""Screen recordings and camera pictures: reads footage.json, cuts and speeds up the parts, covers what must not be seen."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2] / x / 'scripts') for x in ('slides', 'voiceover')]
import files
import wav

LEAD = .35                                                        # the same as in engine.js: the picture changes this much before the words
FASTEST = 3.0                                                     # beyond this speed nobody can follow a mouse


def seconds(t) -> float:
    """'1:02.5', '0:12', 12 -> seconds"""
    if isinstance(t, (int, float)): return float(t)
    if not re.fullmatch(r'(\d+:){0,2}\d+(\.\d+)?', str(t).strip()): raise SystemExit(f'"{t}" is not a time. Write 75, 1:15 or 1:15.5')
    n = 0.0
    for p in str(t).split(':'): n = n * 60 + float(p)
    return n


def probe(path) -> dict:
    """What a file contains: {'duration', 'video': {...} or None, 'audio': {...} or None, 'format', 'bytes'}"""
    exe = shutil.which('ffprobe') or str(Path(wav.ffmpeg()).with_name('ffprobe' + Path(wav.ffmpeg()).suffix))
    p = subprocess.run([exe, '-v', 'error', '-show_streams', '-show_format', '-show_chapters', '-of', 'json', str(path)], capture_output=True, encoding='utf-8', errors='replace')
    if p.returncode: raise SystemExit(f'{path} cannot be read: {p.stderr.strip()[:200]}')
    d = json.loads(p.stdout); s = d.get('streams', []); pick = lambda k: next((x for x in s if x['codec_type'] == k and not x.get('disposition', {}).get('attached_pic')), None)
    return {'duration': float(d['format'].get('duration', 0)), 'video': pick('video'), 'audio': pick('audio'), 'format': d['format'].get('format_name', ''), 'bytes': int(d['format'].get('size', 0)), 'chapters': d.get('chapters', []), 'comment': (d['format'].get('tags') or {}).get('comment', '')}


def both_sides(path) -> str:
    """Filter that puts a mono voice on both sides at full strength. ffmpeg's own "-ac 2" makes it 3 dB quieter."""
    return 'pan=stereo|c0=c0|c1=c0' if int((probe(path)['audio'] or {}).get('channels', 2)) == 1 else 'aformat=channel_layouts=stereo'


PLAIN = 'scale=out_range=limited,format=yuv420p'                    # colours that every player understands


def as_jpg(video: dict, to='iw:ih') -> str:
    """Filter from the colours of a video to those of a JPEG. A large video without a mark is BT.709 for every player, but BT.601 for ffmpeg."""
    known = video.get('color_space') not in (None, '', 'unknown', 'unspecified', 'reserved'); return f"scale={to}:flags=lanczos+accurate_rnd+full_chroma_int:in_color_matrix={'auto' if known or int(video['height']) < 720 else 'bt709'}:out_color_matrix=bt601:out_range=full,format=yuvj420p"


def rate(r: str) -> float: a, _, b = r.partition('/'); return float(a) / float(b or 1) if float(b or 1) else 0.0


def size(info) -> tuple:
    """Width and height as they are shown: phones store upright video lying on its side."""
    v = info['video']; w, h = int(v['width']), int(v['height']); turn = next((abs(int(float(x.get('rotation', 0)))) for x in v.get('side_data_list', []) if 'rotation' in x), 0)
    return (h, w) if turn % 180 == 90 else (w, h)


def covers(hide: list, start=0.0) -> str:
    """ffmpeg filters that cover boxes. A box is [left, top, width, height] in parts of the picture, times are those of the recording."""
    out = []
    for i, m in enumerate(hide):
        x, y, w, h = (min(1, max(0, float(v))) for v in m['box']); a = seconds(m.get('from', 0)) - .25 - start; b = seconds(m.get('to', 1e6)) + .25 - start; on = f"enable='between(t,{a:.3f},{b:.3f})'"
        if m.get('how', 'fill') == 'blur':
            cw, ch = f'max(4\\,2*floor(iw*{w:.5f}/2))', f'max(4\\,2*floor(ih*{h:.5f}/2))'
            out.append(f"split[a{i}][b{i}];[b{i}]crop={cw}:{ch}:iw*{x:.5f}:ih*{y:.5f}:exact=1,scale=max(2\\,trunc(iw/28)):max(2\\,trunc(ih/28)):flags=area,scale=iw*28:ih*28:flags=bilinear[c{i}];[a{i}][c{i}]overlay=W*{x:.5f}:H*{y:.5f}:{on}")
        elif m.get('how', 'fill') == 'fill': out.append(f"drawbox=x=iw*{x:.5f}:y=ih*{y:.5f}:w=iw*{w:.5f}:h=ih*{h:.5f}:color={m.get('colour', '0x3A3F47')}:t=fill:{on}")
        else: raise SystemExit(f'"how" is "fill" or "blur", not "{m["how"]}"')
    return ','.join(out)


def spec(lesson) -> dict:
    f = lesson.folder / 'footage.json'
    if not f.is_file(): return {}
    try: return json.loads(files.read(f))
    except ValueError as e: raise SystemExit(f'{f}: {e}') from None


def prepare(lesson, fps=30, tell=print) -> dict:
    """Makes the pictures of every recording that the slides use. Returns what the slides need to know about them."""
    want = spec(lesson); used = {}
    for i, s in enumerate(lesson.sections):
        for name in re.findall(r'data-clip="([^"]+)"', s): used.setdefault(name, []).append(i)
    missing = [n for n in used if n not in want]
    if missing: raise SystemExit(f'slides.html uses the recording "{missing[0]}", but footage.json does not have it')
    if used and not lesson.timed: raise SystemExit('Recordings need the times of the narration. Run "voice.py speak" (or "voice.py use" for your own voice) first')
    root = lesson.out / 'clips'; out = {}
    for name, scenes in used.items():
        c = want[name]; f = lesson.folder / c['file']
        if not f.is_file(): raise SystemExit(f'footage.json: {f} does not exist')
        info = probe(f)
        if not info['video']: raise SystemExit(f'{f} has no picture')
        w, h = size(info); hide = c.get('hide', []); tone = (info['video'].get('color_transfer') or '')
        if tone in ('smpte2084', 'arib-std-b67'): tell(f'  LOOK  {name}: this is HDR video, its colours can look pale. Switch HDR off in the camera')
        jobs = []                                                  # (seconds on the clip's own clock, from, to, speed)
        if c.get('sync'):
            for i in scenes: s = lesson.scenes[i]; off = seconds(c.get('offset', 0)); jobs.append((s['start'], s['start'] + off, s['start'] + s['duration'] + off, 1.0))
        else:
            if len(scenes) > 1: raise SystemExit(f'The recording "{name}" is used on slides {" and ".join(str(i + 1) for i in scenes)}. Give each slide its own entry in footage.json, they can share the file')
            s = lesson.scenes[scenes[0]]; parts = c.get('parts') or [{'step': 1}]; begin = lambda k: max(0, s['steps'][k - 1]['start'] - s['start'] - LEAD)
            for j, p in enumerate(parts):
                if not 1 <= p['step'] <= len(s['steps']): raise SystemExit(f'footage.json: {name} uses step {p["step"]}, but scene {scenes[0] + 1} has {len(s["steps"])}')
                at = (0 if j == 0 and p['step'] == 1 else begin(p['step'])) + p.get('after', 0); until = begin(parts[j + 1]['step']) + parts[j + 1].get('after', 0) if j + 1 < len(parts) else s['duration']
                a, b, room = seconds(p.get('from', 0)), min(seconds(p.get('to', info['duration'])), info['duration']), until - at
                if b <= a or room <= 0: raise SystemExit(f'footage.json: part {j + 1} of {name} has no length')
                speed = float(p.get('speed') or max(1.0, (b - a) / room)); jobs.append((at, a, min(b, a + room * speed), speed))
                if speed > FASTEST and not p.get('speed'): tell(f'  LOOK  {name}, step {p["step"]}: {b - a:.0f} s of recording in {room:.0f} s, that is {speed:.1f} times as fast. Show less, or say more')
                if (b - a) / speed < room - 6: tell(f'  LOOK  {name}, step {p["step"]}: the recording ends {room - (b - a) / speed:.0f} s before the words, its last picture stays')
        views = [p['view'] for p in c.get('parts') or [] if p.get('view')]; wide = min(w, 2560) if min([v[2] for v in views] or [1]) > .74 else min(w, 3840)
        key = hashlib.sha1(json.dumps([2, str(f), f.stat().st_mtime, f.stat().st_size, jobs, hide, fps, wide]).encode()).hexdigest()[:12]; folder = root / f'{name}-{key}'; listing = folder / 'frames.json'
        if not listing.is_file():
            shutil.rmtree(folder, ignore_errors=True); folder.mkdir(parents=True); rows = []
            for j, (at, a, b, speed) in enumerate(jobs):
                chain = ','.join(x for x in (covers(hide, a), f'setpts=(PTS-STARTPTS)/{speed:.6f}', f'fps={fps}', 'mpdecimate', as_jpg(info['video'], f'{wide}:-2' if wide != w else 'iw:ih')) if x)
                p = subprocess.run([wav.ffmpeg(), '-v', 'error', '-ss', f'{a:.3f}', '-t', f'{b - a:.3f}', '-i', str(f.resolve()), '-an', '-vf', chain, '-fps_mode', 'passthrough', '-frame_pts', '1', '-q:v', '2', f'{j}-%06d.jpg'], cwd=str(folder), capture_output=True, encoding='utf-8', errors='replace')      # inside the folder, because its path may hold a % as well
                if p.returncode: raise SystemExit(f'ffmpeg could not read {f}: {p.stderr.strip()[-300:]}')
                for x in sorted(folder.glob(f'{j}-*.jpg')): rows.append([round(at + int(x.stem.split('-')[1]) / fps, 4), x.name])
            if not rows: raise SystemExit(f'{name}: there is no picture between the given times')
            listing.write_text(json.dumps(rows), encoding='utf-8')
        rows = json.loads(listing.read_text(encoding='utf-8')); movie = folder / 'clip.mp4'
        if not c.get('sync') and not movie.is_file():               # for the page in the browser
            joined = folder / 'list.txt'; end = lesson.scenes[scenes[0]]['duration']; joined.write_text('ffconcat version 1.0\n' + ''.join(f"file '{n}'\noption framerate {fps}\nduration {max(1 / fps, (rows[k + 1][0] if k + 1 < len(rows) else max(end, t + .1)) - t):.6f}\n" for k, (t, n) in enumerate(rows)) + f"file '{rows[-1][1]}'\noption framerate {fps}\n", encoding='utf-8')
            subprocess.run([wav.ffmpeg(), '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(joined), '-vf', f'scale=trunc(min(iw\\,1920)/2)*2:-2:flags=bicubic+accurate_rnd+full_chroma_int:in_color_matrix=bt601:in_range=full:out_color_matrix=bt709:out_range=limited,fps={fps},format=yuv420p', '-c:v', 'libx264', '-crf', '23', '-preset', 'fast', '-movflags', '+faststart', str(movie)], check=True)
        out[name] = {'about': c.get('about', ''), 'ratio': f'{w}/{h}', 'sync': bool(c.get('sync')), 'parts': [{'step': p['step'], 'view': p.get('view')} for p in c.get('parts') or []], 'folder': f'clips/{folder.name}/', 'frames': rows, 'poster': f'clips/{folder.name}/{rows[0][1]}', **({'src': f'clips/{folder.name}/clip.mp4'} if movie.is_file() else {})}
    if (out or root.is_dir()) and not lesson.pieces:               # a short or a few scenes leave the files of the whole lesson alone
        root.mkdir(parents=True, exist_ok=True); (root / 'clips.json').write_text(json.dumps(out), encoding='utf-8'); now = {Path(c['folder']).name for c in out.values()}
        for old in root.iterdir():
            if old.is_dir() and old.name not in now and time.time() - old.stat().st_mtime > 3600: shutil.rmtree(old, ignore_errors=True)
    return out
