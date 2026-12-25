"""Sound for finished files: cleans a microphone recording, sets the loudness, puts music under a voice, and cuts long pauses."""
from __future__ import annotations

import math
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2] / 'voiceover' / 'scripts')]
import footage
import wav

STRENGTH = {'light': (6, 1.8, 1), 'normal': (12, 2.5, .5), 'strong': (20, 3.5, .25)}     # noise reduction in dB, ratio of the compressor, how far pauses are turned down
LATE = .025                                                       # ffmpeg's noise reduction delays the sound by this much (measured), so it is cut off again


def run(*args): p = subprocess.run([wav.ffmpeg(), '-v', 'error', '-y', *map(str, args)], capture_output=True, encoding='utf-8', errors='replace'); return p.returncode and _stop(p.stderr)
def _stop(t): raise SystemExit('ffmpeg: ' + t.strip()[-400:])


def frames(path) -> list:
    """Loudness of every 10 ms, a little smoothed, in dB."""
    p = subprocess.run([wav.ffmpeg(), '-v', 'error', '-i', str(path), '-map', '0:a:0', '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True)
    if p.returncode or not p.stdout: raise SystemExit(f'{path} has no sound that I can read')
    e = [10 ** (v / 10) for v in wav.levels(wav.from_bytes(p.stdout), 16000)] or [1e-12]; return [10 * math.log10(sum(e[max(0, i - 2):i + 3]) / len(e[max(0, i - 2):i + 3])) for i in range(len(e))]


def master(src: Path, dst: Path, lufs=-16.0, clean=''):
    """Loudness in two passes, on request with cleaning before it. The picture is copied as it is."""
    info = footage.probe(src)
    if not info['audio']: raise SystemExit(f'{src} has no sound')
    with tempfile.TemporaryDirectory() as tmp:
        raw, done = Path(tmp) / 'a.wav', Path(tmp) / 'b.wav'; chain = 'aresample=48000'
        if clean:
            low, voice = wav.two_levels(frames(src)); cut, ratio, rest = STRENGTH[clean]; floor = min(-20, max(-80, low + 12))       # 12 dB above the measured background removes most and harms the voice least
            chain += f',highpass=f=80,afftdn=nr={cut}:nf={floor:.1f},atrim=start={LATE},asetpts=PTS-STARTPTS,apad=pad_dur={LATE},volume={-20 - voice:.1f}dB,agate=threshold=-42dB:ratio=2:range={rest}:attack=10:release=300:detection=rms,deesser=i=0.25:m=0.5:f=0.5,acompressor=threshold=-24dB:ratio={ratio}:attack=8:release=180:knee=6'
        run('-i', src, '-map', '0:a:0', '-af', chain, '-ac', '1' if clean or int(info['audio'].get('channels', 2)) == 1 else '2', raw); wav.master(raw, done, lufs)
        if info['video']: run('-i', src, '-i', done, '-map', '0:v', '-map', '1:a', '-map_metadata', '0', '-map_chapters', '0', '-c:v', 'copy', '-af', footage.both_sides(done), '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', dst)
        else: run('-i', done, *([] if dst.suffix == '.wav' else ['-b:a', '192k']), dst)


def bed(voice: Path, music: Path, out: Path, seconds: float, under=20.0) -> Path:
    """Music under a voice, 20 dB quieter while somebody speaks (the limit that WCAG 1.4.7 names), a little louder in long pauses, faded at both ends."""
    if not Path(music).is_file(): raise SystemExit(f'{music} does not exist')
    a, b = wav.loudness(voice)['lufs'], wav.loudness(music)['lufs']; level = a - under + 7 - b          # 7 dB come back when nobody speaks
    run('-i', voice, '-stream_loop', '-1', '-i', music, '-filter_complex', f"[0:a]aresample=48000,{footage.both_sides(voice)},asplit=2[v][key];[1:a]aresample=48000,{footage.both_sides(music)},volume={level:.2f}dB,afade=t=in:d=1.2,afade=t=out:st={max(0, seconds - 3):.2f}:d=3[m];"
        f"[m][key]sidechaincompress=threshold=0.01:ratio=2.2:attack=150:release=1200:knee=4[low];[v][low]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.84:level=false", '-t', f'{seconds:.3f}', '-ar', '48000', out)
    return out


def cut(src: Path, dst: Path, parts: list, fps: int, info: dict):
    """Keeps only these parts [(first picture, picture after the last)] in picture and sound. They may be out of order, for example when a sentence was recorded again at the very end."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp); whole, kept = tmp / 'whole.raw', tmp / 'kept.raw'; sides = min(2, int(info['audio'].get('channels', 2))); step = 48000 // fps * sides * 2
        run('-i', src, '-map', '0:a:0', '-af', 'aresample=48000:async=1:first_pts=0', '-ac', sides, '-f', 's16le', whole)
        with whole.open('rb') as r, kept.open('wb') as w:           # by hand and not with the filter aselect, because in ffmpeg 8.0 that one lets everything through
            for a, b in parts:
                r.seek(a * step); left = (b - a) * step
                while left > 0: piece = r.read(min(left, 1 << 22)) or bytes(min(left, 1 << 22)); w.write(piece); left -= len(piece)          # after the end of the sound there is silence
        sound = ('-f', 's16le', '-ar', '48000', '-ac', sides, '-i', kept)
        if not info['video']: return run(*sound, dst)
        runs = []
        for p in parts:
            if runs and p[0] >= runs[-1][-1][1]: runs[-1].append(p)
            else: runs.append([p])
        for i, run_parts in enumerate(runs):
            pick = '+'.join(f'between(n\\,{a}\\,{b - 1})' for a, b in run_parts); f = tmp / 'filter.txt'; f.write_text(f"[0:v]fps={fps},tpad=stop_mode=clone:stop_duration={info['duration']:.0f},select='{pick}',setpts=N/{fps}/TB,{footage.PLAIN}[v]", encoding='utf-8')
            run('-i', src, *wav.filters_from(f), '-map', '[v]', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-frames:v', sum(b - a for a, b in run_parts), tmp / f'{i}.mp4')
        listing = tmp / 'list.txt'; listing.write_text(''.join(f"file '{i}.mp4'\n" for i in range(len(runs))), encoding='utf-8')
        run('-f', 'concat', '-safe', '0', '-i', listing, *sound, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', dst)


def pictures(info) -> int: return min((30, 25, 24, 50, 60), key=lambda f: abs(f - footage.rate(info['video']['avg_frame_rate']))) if info['video'] else 30


def tighten(src: Path, dst: Path, longest=.7, keep=.35) -> dict:
    """Shortens every pause that is longer than "longest" seconds to "keep" seconds, in picture and sound. Cuts lie on whole pictures, so both stay in step."""
    info = footage.probe(src); fps, end = pictures(info), info['duration']; at, parts = 0.0, []
    for a, b in [*((a + keep / 2, b - keep / 2) for a, b in wav.pauses(frames(src), longest)), (end, end)]:
        a, b = round(max(at, a) * fps), round(min(end, b) * fps)
        if a > round(at * fps): parts.append((round(at * fps), a))
        at = b / fps
    if len(parts) < 2: return {'before': end, 'after': end, 'cuts': 0}
    cut(src, dst, parts, fps, info); return {'before': end, 'after': sum(b - a for a, b in parts) / fps, 'cuts': len(parts) - 1}


def by_script(src: Path, dst: Path, script, longest=.7) -> dict:
    """Cuts a recording by the text that was spoken: of every sentence only the last complete try stays. Returns the words with their new times as well."""
    import passes, timing
    from script import load
    s = load(script); words, ends, at = [w for x in s.steps for w in x.words], set(), 0
    for x in s.steps: at += len(x.words); ends.add(at - 1)
    info = footage.probe(src); fps, end = pictures(info), info['duration']; a = passes.samples(src); c = passes.cut(words, ends, a, 48000, s.meta.get('language') or 'en'); passes.report(c, words)
    holes, parts, steps, now = wav.pauses(passes.smooth(a, 48000), longest + .2), [], [], 0
    for p in c.parts:                                               # as much of the natural pause as fits, half of it on each side
        x, y = max(0, p.start - min(longest / 2, p.before / 2)), min(end, p.end + min(longest / 2, p.after / 2)); spans = []
        for u, v in holes:
            if p.start < u and v < p.end: spans.append((x, u + longest / 2)); x = v - longest / 2
        where = []
        for u, v in [*spans, (x, y)]:
            u, v = round(u * fps), round(v * fps)
            if parts and u == parts[-1][1] - 1: u += 1              # neighbours share no picture
            parts.append((u, v)); where.append((u / fps, v / fps, now / fps)); now += v - u
        def moved(t): u, v, k = next((w for w in where if t <= w[1]), where[-1]); return k + max(0, min(v, t) - u)
        steps.append({'words': [(w, moved(b), moved(e)) for w, b, e in timing.align(words[p.first:p.last + 1], p.heard) or []]})
    cut(src, dst, parts, fps, info); return {'before': end, 'after': now / fps, 'cuts': len(parts) - 1, 'steps': steps}
