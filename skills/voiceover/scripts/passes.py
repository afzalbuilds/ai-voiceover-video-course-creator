"""Cuts a recording by its script. People stop, start again and say a sentence three times. The last complete try of every
sentence is kept, and what lies between the tries is left out. The result is a list of times, so it works for sound and for video."""
from __future__ import annotations

import array
import difflib
import math
import subprocess
import tempfile
from pathlib import Path
from typing import NamedTuple

import listen
import wav
from words import difference, said, tokens

SKIP, EXTRA = .7, .7                    # a word of the script was not said, a said word is not in the script
AGAIN, LEAP = 1.3, 1.6                  # the speaker goes back inside a sentence, or to the beginning of any sentence
BREAK = .45                             # seconds without a voice that separate two pieces of speech


class Part(NamedTuple):
    first: int                          # words of the script, first to last
    last: int
    start: float                        # seconds in the recording, tight around the voice
    end: float
    heard: list                         # [(word, start, end)] as recognized
    before: float                       # seconds without a voice around it, in the recording
    after: float


class Cut(NamedTuple):
    parts: list
    repeated: int                       # sentences with more than one try
    left_out: list                      # [(seconds, text)]: said, but neither in the script nor kept as a try
    missing: list                       # [(first word, last word)] of the script that nobody said


def key(text): return ''.join(tokens(text))


def smooth(a, rate) -> list:
    e = [10 ** (v / 10) for v in wav.levels(a, rate)] or [1e-12]; return [10 * math.log10(sum(e[max(0, i - 2):i + 3]) / len(e[max(0, i - 2):i + 3])) for i in range(len(e))]


# ---- which try is which ----
def follow(units: list, starts: list, heard: list) -> list:
    """Finds the way of the speaker through the script. units: the accepted spellings of each word, starts: where sentences begin,
    heard: spellings. Returns (try, unit, similar) for each heard word, unit is None when the word is not in the script."""
    n, m, big, rows = len(units), len(heard), 1e9, {}
    if not n or not m: return []

    def far(h, forms):
        if h in forms: return 0.0
        near = [f for f in forms if f[0] == h[0] or f[-2:] == h[-2:]]; r = max((difflib.SequenceMatcher(None, h, f, False).ratio() for f in near), default=0); return 1 - r if r >= .6 else 1.3
    ends = [*starts[1:], n]; cost, steps, jumps = [0.0] + [big] * n, [], []
    for h in heard:
        if h not in rows: rows[h] = [far(h, f) for f in units]
        low = min(cost); at = cost.index(low); jump = {}
        for k in starts:
            if low + LEAP < cost[k]: cost[k] = low + LEAP; jump[k] = at
        for a, b in zip(starts, ends):
            best, where = cost[b], b
            for k in range(b - 1, a - 1, -1):
                if best + AGAIN < cost[k]: cost[k] = best + AGAIN; jump[k] = where
                elif cost[k] < best: best, where = cost[k], k
        row, new, op, left = rows[h], [cost[0] + EXTRA], bytearray(n + 1), cost[0] + EXTRA
        for j in range(1, n + 1):
            x, y, z = cost[j - 1] + row[j - 1], cost[j] + EXTRA, left + SKIP
            if x <= y and x <= z: left = x; op[j] = 1
            elif y <= z: left = y
            else: left = z; op[j] = 2
            new.append(left)
        cost = new; steps.append(op); jumps.append(jump)
    good = {n, *starts}; j = min(range(n + 1), key=lambda k: cost[k] + (0 if k in good else LEAP / 2)); out, no = [None] * m, 0
    for i in range(m - 1, -1, -1):
        while steps[i][j] == 2: j -= 1
        if steps[i][j] == 1: out[i] = (no, j - 1, rows[heard[i]][j - 1] < .6); j -= 1
        else: out[i] = (no, None, False)
        while j in jumps[i]: no += 1; j = jumps[i][j]
    return [(no - t, u, s) for t, u, s in out]


def choose(starts: list, n: int, way: list) -> tuple:
    """The best try of every sentence: [(first unit, last unit, first heard, last heard, try)] in the order of the script, and how many sentences had several tries."""
    tries, out, repeated = {}, [], 0
    for i, (t, u, similar) in enumerate(way):
        if u is not None: tries.setdefault(t, {})[u] = (i, similar)
    for a, b in zip(starts, [*starts[1:], n]):
        good = {t: sum(1 for u in range(a, b) if x.get(u, (0, False))[1]) for t, x in tries.items()}; good = {t: v for t, v in good.items() if v}; repeated += len(good) > 1
        whole = [t for t, v in good.items() if v >= .8 * (b - a) and any(u in tries[t] for u in range(max(a, b - 2), b))]
        if whole: t = max(whole); at = [u for u in range(a, b) if u in tries[t]]; out.append((a, b - 1, tries[t][at[0]][0], tries[t][at[-1]][0], t)); continue
        u, parts = b - 1, []                                                # nobody said it in one go: put it together, the latest words first
        while u >= a:
            can = [t for t in good if u in tries[t]]
            if not can: u -= 1; continue
            t = max(can); j = u
            while j - 1 >= a and (j - 1 in tries[t] or j - 2 >= a and j - 2 in tries[t]): j -= 1
            parts.append((j, u, tries[t][min(k for k in tries[t] if k >= j)][0], tries[t][u][0], t)); u = j - 1
        out += parts[::-1]
    return out, repeated


# ---- the recording ----
def pieces(a, rate) -> list:
    """[(start, end)] of everything between two pauses, in seconds."""
    e = smooth(a, rate); out, at = [], 0.0
    for x, y in [*wav.pauses(e, BREAK), (len(e) / 100, len(e) / 100)]:
        if x - at > .12: out.append((at, x))
        at = y
    return out


def listen_to(a, rate, language) -> tuple:
    """Every piece is recognized alone. In one go, a recognizer tends to write a broken-off sentence only once."""
    ps, words = pieces(a, rate), []
    with tempfile.TemporaryDirectory() as tmp:
        files = []
        for i, (x, y) in enumerate(ps): f = Path(tmp) / f'{i}.wav'; wav.write(f, a[int(max(0, x - .12) * rate):int((y + .12) * rate)], rate); files.append(f)
        for i, r in (x for part in listen.in_portions(files, language, 'pieces heard') for x in part):
            x, y = ps[i]; w = [(t, max(x, s + max(0, x - .12)), min(y, max(s + .02, e) + max(0, x - .12))) for t, s, e in r['words'] if key(t)]
            for k, (t, s, e) in enumerate(w): words.append((t, x if k == 0 else s, y if k == len(w) - 1 else e, i))
    return ps, words


def cut(script_words: list, step_ends: set, a, rate, language='en') -> Cut:
    """script_words: script.Word in order. step_ends: numbers of the words that end a step. a: samples."""
    units, back, starts, fresh = [], [], [], True
    for i, w in enumerate(script_words):
        forms = {k for k in (key(w.spoken), key(w.shown)) if k}
        if forms:
            if fresh: starts.append(len(units)); fresh = False
            units.append(forms); back.append(i)
        if i in step_ends or w.spoken.rstrip('"\'”’)').endswith(('.', '!', '?')): fresh = True
    ps, heard = listen_to(a, rate, language); way = follow(units, starts, [key(h[0]) for h in heard]); chosen, repeated = choose(starts, len(units), way)
    if not chosen or sum(b - x + 1 for x, b, *_ in chosen) < .4 * len(units): raise SystemExit('The recording and the script have too little in common. Is it the right file, and the right language?')
    e = smooth(a, rate); parts, used, said_words = [], set(), set(range(len(units)))

    def quiet(x, y): x, y = int(x * 100), max(int(x * 100) + 1, int(y * 100)); return min(range(x, y), key=lambda i: e[i] if i < len(e) else 0) / 100
    joined = []
    for p in chosen:                                                        # sentences that were said in one go stay together
        q = joined[-1] if joined else None; between = heard[q[3] + 1:p[2]] if q and p[4] == q[4] and p[2] > q[3] else None
        if between is not None and back[q[1]] not in step_ends and (not between or between[0][3] == heard[q[3]][3] == heard[p[2]][3]): joined[-1] = (q[0], p[1], q[2], p[3], p[4])
        else: joined.append(p)
    for u, v, f, l, _ in joined:
        used |= set(range(f, l + 1)); said_words -= set(range(u, v + 1)); w = heard[f:l + 1]; one, two = f == 0 or heard[f - 1][3] != heard[f][3], l == len(heard) - 1 or heard[l + 1][3] != heard[l][3]
        start = w[0][1] if one else quiet(min(heard[f - 1][2], w[0][1] - .06), w[0][1] + .02); end = w[-1][2] if two else quiet(w[-1][2] - .02, max(heard[l + 1][1], w[-1][2] + .06)); p, q = heard[f][3], heard[l][3]
        parts.append(Part(back[u], back[v], start, end, [x[:3] for x in w], ps[p][0] - (ps[p - 1][1] if p else 0) if one else 0, (ps[q + 1][0] if q + 1 < len(ps) else len(a) / rate) - ps[q][1] if two else 0))
    rest, now = [], []
    for i, h in enumerate([*heard, None]):
        if h and i not in used and way[i][1] is None: now.append(h)
        elif now: rest.append((now[0][1], ' '.join(x[0] for x in now))) if len(now) > 2 else None; now = []
    gone, last = [], None
    for u in sorted(said_words):
        if last is not None and u == last + 1: gone[-1][1] = back[u]
        else: gone.append([back[u], back[u]])
        last = u
    return Cut(parts, repeated, rest, [(x, y) for x, y in gone if y - x > 1 or ''.join(sorted(units[back.index(x)])).isalpha() and y > x])


def room(a, rate, ps, seconds):
    """Silence as it sounds in this room: the longest pause of the recording, forwards and backwards. Made-up silence between real sentences is heard as a hole."""
    e = smooth(a, rate); holes = sorted(((y - x, x, y) for x, y in wav.pauses(e, .4)), reverse=True); n = int(seconds * rate)
    if not holes: return wav.quiet(rate, seconds)
    _, x, y = holes[0]; bit = a[int((x + .12) * rate):int(min(y - .12, x + 3) * rate)]
    if len(bit) < rate * .1: return wav.quiet(rate, seconds)
    out = array.array('h')
    while len(out) < n: out.extend(bit); out.extend(bit[::-1])
    return out[:n]


def samples(file, rate=48000):
    """The sound of any recording, also of a video, as one channel."""
    p = subprocess.run([wav.ffmpeg(), '-v', 'error', '-i', str(file), '-map', '0:a:0', '-ac', '1', '-ar', str(rate), '-f', 's16le', '-'], capture_output=True)
    if p.returncode or not p.stdout: raise SystemExit(f'{file} has no sound that I can read')
    return wav.from_bytes(p.stdout)


def together(files, rate=48000):
    """Several recordings as one: a sentence that was forgotten is recorded alone and named at the end."""
    out = array.array('h')
    for f in files:
        a = samples(f, rate)
        if out: out.extend(wav.quiet(rate, .6, wav.two_levels(smooth(a, rate))[0]))
        out.extend(a)
    return out


def report(c: Cut, script_words: list):
    text = lambda x, y: ' '.join(w.shown for w in script_words[x:y + 1] if w.shown); clock = lambda t: f'{int(t // 60)}:{t % 60:04.1f}'
    if c.repeated: print(f'  {c.repeated} sentence(s) were said more than once. The last complete try is used')
    for t, x in c.left_out[:12]: print(f'  left out at {clock(t)}, not in the script: "{x[:90]}"')
    for x, y in c.missing[:12]: print(f'  NOT FOUND in the recording: "{text(x, y)[:90]}"')
    for p in c.parts:
        w = script_words[p.first:p.last + 1]; n, where = difference(' '.join(x.spoken for x in w), said(' '.join(h[0] for h in p.heard), w))
        if n > 4 + len(w) // 12: print(f'  said differently at {clock(p.start)}: "{" ".join(h[0] for h in p.heard)[:90]}"')
