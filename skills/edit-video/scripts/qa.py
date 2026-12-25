"""The last look at a finished video: format, picture, sound, captions, and the rules of the platform."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2] / 'voiceover' / 'scripts')]
import captions
import footage
import wav

PLATFORMS = ('any', 'youtube', 'shorts', 'udemy', 'web')


def fast_start(path) -> bool:
    """True when the index of an MP4 file stands before the pictures, so that it plays while it loads."""
    with open(path, 'rb') as f:
        while True:
            head = f.read(8)
            if len(head) < 8: return False
            size, kind = int.from_bytes(head[:4], 'big'), head[4:]
            if kind == b'moov': return True
            if kind == b'mdat': return False
            if size == 1: size = int.from_bytes(f.read(8), 'big'); f.seek(size - 16, 1)
            elif size < 8: return False
            else: f.seek(size - 8, 1)


def look(path, still) -> dict:
    """One pass through the whole file: loudness, both channels, silence, black and frozen pictures."""
    info = footage.probe(path); args = []
    if info['audio']: args += ['-map', '0:a:0', '-af', 'silencedetect=noise=-50dB:d=2,astats=metadata=0:measure_perchannel=RMS_level:measure_overall=none,ebur128=peak=true:dualmono=true']
    if info['video']: args += ['-map', '0:v:0', '-vf', f'scale=480:-2,blackdetect=d=0.4:pic_th=0.99:pix_th=0.03,freezedetect=n=0.0002:d={still}']
    p = subprocess.run([wav.ffmpeg(), '-hide_banner', '-nostats', '-i', str(path), *args, '-f', 'null', '-'], capture_output=True, encoding='utf-8', errors='replace'); t = p.stderr; tail = t[t.rfind('Summary:'):]
    number = lambda e: float(m[1]) if (m := re.search(e, tail)) and m[1] != '-inf' else float('-inf'); f = lambda e: [float(x) for x in re.findall(e, t)]
    a, b = f(r'silence_start: (-?[\d.]+)'), f(r'silence_end: (-?[\d.]+)'); c, d = f(r'freeze_start: (-?[\d.]+)'), f(r'freeze_end: (-?[\d.]+)')
    return {**info, 'lufs': number(r'I:\s+(-?[\d.]+|-inf) LUFS'), 'peak': number(r'Peak:\s+(-?[\d.]+|-inf) dBFS'), 'sides': [float('-inf') if x == '-inf' else float(x) for x in re.findall(r'RMS level dB: (-?[\d.]+|-inf)', t)],
            'silent': list(zip(a, b + [info['duration']] * (len(a) - len(b)))), 'black': [(float(x), float(y)) for x, y in re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', t)], 'frozen': list(zip(c, d + [info['duration']] * (len(c) - len(d))))}


def check(path, caption_file=None, platform='any', lufs=-16.0, still=30, longest_pause=4.0, draft='fix') -> list:
    """[(level, what)]: 'ok', 'look' or 'fix'"""
    path = Path(path); r = look(path, still); out = []; say = lambda level, what: out.append((level, what)); v, a = r['video'], r['audio']; end = r['duration']; at = captions.clock
    if r['comment'] == 'draft': say('look' if platform == 'any' else draft, 'this is a draft. Render it again without --draft before you publish it')
    if v:
        w, h = footage.size(r); fps, mean = footage.rate(v['r_frame_rate']), footage.rate(v['avg_frame_rate']); upright = h > w
        say('ok' if v['codec_name'] == 'h264' and v.get('pix_fmt') == 'yuv420p' and 'mp4' in r['format'] else 'look', f'{w} x {h}, {fps:g} pictures per second, {v["codec_name"]} {v.get("pix_fmt", "")}' + ('' if v['codec_name'] == 'h264' and v.get('pix_fmt') == 'yuv420p' and 'mp4' in r['format'] else '. H.264 with yuv420p in an MP4 file plays everywhere'))
        if min(w, h) < 720: say('fix', f'the picture is only {min(w, h)} high, 1080 is normal today')
        elif min(w, h) < 1080: say('look', f'{min(w, h)} lines: small text on a screen recording gets blurred, use 1080 or more')
        if abs(fps - mean) > .05: say('look', f'the number of pictures per second changes ({mean:.2f} on average). Editors and captions can drift, render it with a fixed rate')
        if v.get('color_transfer') in ('smpte2084', 'arib-std-b67'): say('look', 'HDR video looks pale on many screens')
        if 'mp4' in r['format'] and not fast_start(path): say('look', 'the index is at the end of the file, so a web page has to load all of it first (-movflags +faststart)')
        if platform == 'shorts' and not upright and w != h: say('fix', 'a Short has to be upright or square')
        if platform == 'shorts' and end > 180: say('fix', f'a Short may be 3 minutes long, this one is {at(end)}')
        if platform in ('youtube', 'udemy') and abs(w / h - 16 / 9) > .02: say('look', f'{w} x {h} is not 16:9')
        for x, y in r['black']: say('look', f'black picture from {at(x)} to {at(y)}')
        for x, y in r['frozen']: say('look', f'nothing moves for {y - x:.0f} seconds from {at(x)}')
    else: say('ok', f'sound only, {r["format"]}')
    if not a: say('fix', 'there is no sound'); return out
    if v and v.get('duration') and a.get('duration') and abs(float(v['duration']) - float(a['duration'])) > .12: say('fix', f'picture and sound have different lengths: {float(v["duration"]):.2f} and {float(a["duration"]):.2f} s')
    if r['lufs'] == float('-inf'): say('fix', 'the sound is silent'); return out
    good = abs(r['lufs'] - lufs) <= 1.5; say('ok' if good else 'fix' if abs(r['lufs'] - lufs) > 4 else 'look', f'loudness {r["lufs"]:.1f} LUFS' + ('' if good else f', the goal is {lufs:g}. "video.py sound" sets it')); say('ok' if r['peak'] <= -.9 else 'fix', f'highest peak {r["peak"]:.1f} dB' + ('' if r['peak'] <= -.9 else '. Above -1 dB it can crackle after the upload'))
    if len(r['sides']) == 1 and platform == 'udemy': say('look', 'one channel only. Udemy wants sound on both sides')
    if len(r['sides']) > 1 and abs(r['sides'][0] - r['sides'][1]) > 6: say('fix', 'one side is much quieter than the other. A microphone was probably recorded on one channel')
    for x, y in r['silent']:
        if y - x > longest_pause: say('look', f'{y - x:.1f} seconds without sound from {at(x)}')
    if caption_file: bad = captions.problems(captions.read(caption_file), end); out.extend(bad[:12]); say('ok' if not bad else 'look', f'{Path(caption_file).name}: {len(captions.read(caption_file))} captions' + (f', {len(bad)} with a problem' if bad else ''))
    elif v: say('look', 'no captions file given')
    return out


def in_step(path, caption_file, language='en') -> list:
    """Listens to the video and compares the spoken words with the captions."""
    import listen, statistics
    from words import tokens
    import difflib
    print('  Listening to the whole video. This can take some minutes'); heard = listen.hear([path], language)[0]['words']; rows = captions.read(caption_file); a = [(t, s) for w, s, _ in heard for t in tokens(w)]; b, first = [], []
    for x, _, lines in rows: ts = [t for w in ' '.join(lines).split() for t in tokens(w)]; first.append((len(b), x)); b += ts
    where = {y + k: a[x + k][1] for x, y, n in difflib.SequenceMatcher(None, [t for t, _ in a], b, autojunk=False).get_matching_blocks() for k in range(n)}
    late = [x - where[i] for i, x in first if i in where]; same = len(where) / max(1, len(b))
    if not late: return [('fix', 'the captions and the voice have no words in common')]
    mid, far = statistics.median(late), [(x, d) for (i, x), d in zip([f for f in first if f[0] in where], late) if abs(d) > .8]
    return [('ok' if same > .93 else 'look', f'{same:.0%} of the caption words were heard'), ('ok' if abs(mid) < .35 else 'fix', f'captions come {abs(mid):.2f} s {"after" if mid > 0 else "before"} the voice (middle value)')] + [('look', f'the caption at {captions.clock(x)} is {abs(d):.1f} s {"late" if d > 0 else "early"}') for x, d in far[:6]]
