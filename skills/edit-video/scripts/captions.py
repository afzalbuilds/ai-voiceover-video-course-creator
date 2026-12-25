"""Captions: cuts spoken words into readable lines, writes and reads SRT and VTT, and finds what is wrong with a caption file."""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2] / 'voiceover' / 'scripts')]
import files
from script import NO_SPACE, join

WIDTH, FASTEST, SHORTEST, LONGEST = 42, 20, 5 / 6, 7            # letters per line, letters per second, seconds: the limits of the large streaming services
BEFORE = set('and but or nor so because although though while when where whether if unless until since than that which who whose what how why as to for in on at by with without of from into onto over under between about before after through'.split())
NEVER_AFTER = set('a an the my your his her its our their this these those to of in on at for with by from and or but not no very is are was were be will can i you he she it we they'.split())


def bare(w): return re.sub(r'[^\w]', '', w).lower()


def cost(a: str, b: str, pause: float) -> float:
    """How bad it is to separate word a from word b."""
    if ENDS.search(a): return 0
    c = 1.5 if re.search(r'[,;:，、；：،؛]["\')\]”’»」]*$', a) else 3.5 if bare(b) in BEFORE else 8
    return max(0, c + (7 if bare(a) in NEVER_AFTER else 0) + (6 if re.search(r'\d$', a) and re.match(r'\d|[a-z%]', b) else 0) - (3 if pause > .25 else 0))


ENDS = re.compile(r'[.!?…。！？؟۔।]["\')\]”’»」]*$')
BROAD = re.compile(r'[\u1100-\u11ff\u2e80-\u9fff\uac00-\ud7af\uff00-\uff60]')


def size(t: str) -> float:
    """Length of a text. A Chinese, Japanese or Korean sign counts as much as 2.6 letters: 16 of them fill a line."""
    return len(t) + 1.6 * len(BROAD.findall(t))


def split(words, width=WIDTH, lines=2):
    """The best way to put these words on at most so many lines: (cost, [[word, ...], ...]) or None if they do not fit."""
    texts = [w[0] for w in words]
    if size(join(texts)) <= width: return 0, [words]
    if lines < 2: return None
    best = None
    for k in range(1, len(words)):
        a, b = join(texts[:k]), join(texts[k:])
        if size(a) > width: break
        rest = split(words[k:], width, lines - 1)
        if rest is None: continue
        c = 1 + rest[0] + cost(texts[k - 1], texts[k], 0) * .8 + abs(size(a) - size(b) / len(rest[1])) / width * 6
        if best is None or c < best[0]: best = c, [words[:k], *rest[1]]
    return best


def cut(words, width=WIDTH, lines=2, longest=LONGEST, shortest=SHORTEST, most=99) -> list:
    """[(word, start, end)] of one step into cues: [[line, ...], ...], a line is a list of words. Looks for the cheapest cuts of all."""
    n = len(words); best = [(0.0, 0)] + [(float('inf'), 0)] * n; keep = {}
    for j in range(1, n + 1):
        for i in range(j - 1, -1, -1):
            part = words[i:j]; long = part[-1][2] - part[0][1]
            if j - i > 1 and (long > longest or j - i > most): break
            s = split(part, width, lines)
            if s is None:
                if j - i > 1: break
                s = 0, [part]                                    # one word longer than a line has to stand
            letters = size(join([w[0] for w in part])); room = (words[j][1] if j < n else part[-1][2] + .8) - part[0][1]
            c = best[i][0] + 4 + s[0] + (cost(words[j - 1][0], words[j][0], words[j][1] - words[j - 1][2]) if j < n else 0) + max(0, shortest - room) * 20 + max(0, letters / max(room, .1) - FASTEST) * 1.5 + (4 if j - i < 3 and n > 3 else 0) + sum(5 if k < len(l) - 1 else 2 for l in s[1] for k, w in enumerate(l) if ENDS.search(w[0]) and w is not part[-1])
            if c < best[j][0]: best[j] = c, i; keep[j] = s[1]
    out, j = [], n
    while j: out.append(keep[j]); j = best[j][1]
    return out[::-1]


def cues(scenes, end: float, **how) -> list:
    """Cues for a whole narration: [{'from', 'to', 'lines': [[[word, start], ...], ...]}]"""
    out = []
    for scene in scenes:
        for step in scene['steps']:
            for lines in cut([tuple(w) for w in step['words']], **how) if step['words'] else []:
                flat = [w for l in lines for w in l]; out.append({'from': max(0, flat[0][1] - .04), 'to': flat[-1][2], 'lines': [[[w, a] for w, a, _ in l] for l in lines]})
    for a, b in zip(out, out[1:] + [None]):                      # stay a little longer than the voice, and leave no short gaps, they flicker
        limit = b['from'] - 1 / 12 if b else end; want = max(a['to'] + .3, a['from'] + max(1.0, sum(size(w) + 1 for l in a['lines'] for w, _ in l) / FASTEST))
        a['to'] = round(max(a['from'] + .3, limit if limit - want < .5 else want), 3); a['from'] = round(a['from'], 3)
    return out


def text(cue): return [join([w for w, _ in l]) for l in cue['lines']]


# ---- files ----
def stamp(t: float, sign=','): ms = round(t * 1000); return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}{sign}{ms % 1000:03d}'


def body(rows, vtt=True) -> str:
    """The text of a caption file from [(from, to, [line, ...])]."""
    safe = (lambda t: t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')) if vtt else (lambda t: t)
    return ('WEBVTT\n\n' if vtt else '') + '\n'.join((f'{i}\n' if not vtt else '') + f'{stamp(a, "." if vtt else ",")} --> {stamp(b, "." if vtt else ",")}\n' + '\n'.join(map(safe, lines)) + '\n' for i, (a, b, lines) in enumerate(rows, 1))


def write(path, rows, book=None):
    """The ending .srt or .vtt decides the format. Captions that somebody corrected by hand are kept."""
    files.save(path, body(rows, str(path).lower().endswith('.vtt')), book)


def read(path) -> list:
    """[(from, to, [line, ...])] of an .srt or .vtt file."""
    out = []
    for block in re.split(r'\n\s*\n', files.read(path)):
        m = re.search(r'(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})\s*-->\s*(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})[^\n]*\n?(.*)', block, re.S)
        if not m: continue
        sec = lambda h, mi, s, f: int(h or 0) * 3600 + int(mi) * 60 + int(s) + int(f.ljust(3, '0')) / 1000
        lines = [re.sub(r'</?(?:[biucv]|lang|ruby|rt|font|[\d:.]+)(?:[ .][^>]*)?>|\{\\an?\d\}', '', l).replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&').strip() for l in m[9].split('\n') if l.strip()]; out.append((sec(*m.group(1, 2, 3, 4)), sec(*m.group(5, 6, 7, 8)), lines))
    return out


def wrap(rows, width=WIDTH) -> list:
    """Breaks the lines again where they are too long, for example after a translation. The times stay."""
    out = []
    for a, b, lines in rows:
        if lines and max(map(size, lines)) > width:
            t = ' '.join(lines); words = [(w, 0, 0) for w in (re.findall(r'[A-Za-z0-9.,%/_-]+|\S', t) if len(NO_SPACE.findall(t)) > len(t) / 3 else t.split())]
            for n in (2, 3, 4):
                s = split(words, width, n)
                if s: lines = [join([w[0] for w in l]) for l in s[1]]; break
        out.append((a, b, lines))
    return out


def problems(rows, end: float | None = None, width=WIDTH, lines=2) -> list:
    """[(level, what)]: 'fix' breaks the captions, 'look' makes them hard to read."""
    out, at = [], lambda t: f'{int(t) // 60}:{t % 60:04.1f}'
    if not rows: return [('fix', 'there are no captions in the file')]
    for i, (a, b, ls) in enumerate(rows):
        t = ' '.join(ls); long = b - a; name = f'{at(a)} "{t[:40]}"'
        if not ls: out.append(('fix', f'{at(a)} an empty caption')); continue
        if long <= 0: out.append(('fix', f'{name} ends before it starts')); continue
        if i and a < rows[i - 1][1] - .001: out.append(('fix', f'{name} starts while the one before is still there'))
        if len(ls) > lines: out.append(('look', f'{name} has {len(ls)} lines'))
        if max(map(size, ls)) > width: out.append(('look', f'{name} has a line of {max(map(size, ls)):.0f} letters, {width} is the limit'))
        if size(t) / long > FASTEST * 1.25: out.append(('look', f'{name} needs {size(t) / long:.0f} letters per second, {FASTEST} is comfortable'))
        if long < .7: out.append(('look', f'{name} is gone after {long:.1f} s'))
        if long > LONGEST * 1.15: out.append(('look', f'{name} stays {long:.0f} s'))
    if end is not None and rows[-1][1] > end + .05: out.append(('fix', f'the last caption ends at {at(rows[-1][1])}, after the end of the video ({at(end)})'))
    if end is not None and end - rows[-1][1] > 30: out.append(('look', f'the captions stop {end - rows[-1][1]:.0f} s before the end of the video'))
    return out


# ---- what else the narration gives ----
def clock(t: float, hours=False): t = int(t + .001); return f'{t // 3600}:{t // 60 % 60:02d}:{t % 60:02d}' if hours or t >= 3600 else f'{t // 60}:{t % 60:02d}'


def groups(scenes, end: float, shortest=10) -> list:
    """[(start, [(seconds, title)])]: scenes, put together until each group has at least ten seconds."""
    rows = [s for s in scenes if s['title']]; out = []
    for s, stop in zip(rows, [x['start'] for x in rows[1:]] + [end]):
        if out and s['start'] - out[-1][0] < shortest: out[-1][1].append((stop - s['start'], s['title']))
        else: out.append((s['start'] if out else 0.0, [(stop - s['start'], s['title'])]))
    if len(out) > 1 and end - out[-1][0] < shortest: last = out.pop(); out[-1][1].extend(last[1])
    return out


def chapters(scenes, end: float, shortest=10) -> list:
    """[(start, title)] as YouTube wants them: from 0:00, at least three, each ten seconds or longer. Fewer than three means none.
    Short scenes are put together and take the title of the longest one."""
    out = [(at, max(rows, key=lambda r: r[0])[1]) for at, rows in groups(scenes, end, shortest)]
    return out if len(out) > 2 else []


def transcript(title, scenes) -> str:
    return f'# {title}\n' + ''.join((f'\n## {s["title"]} ({clock(s["start"])})\n' if s['title'] else '') + ''.join(f'\n{x["text"]}\n' for x in s['steps']) for s in scenes)
