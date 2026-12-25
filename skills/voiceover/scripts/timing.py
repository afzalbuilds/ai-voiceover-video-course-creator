"""When each word is spoken. Works with the times of a voice service, with the times of a speech recognizer, or with neither."""
from __future__ import annotations

import difflib

from words import tokens


def align(words, heard: list) -> list | None:
    """Gives the script's words the times of the heard words. words: script.Word, heard: [(word, start, end)].
    Returns [(shown, start, end)], or None when the two texts have too little in common."""
    a, owner = '', []
    for i, w in enumerate(words):
        t = ''.join(tokens(w.spoken)); a += t; owner += [i] * len(t)
    b, when = '', []
    for w, s, e in heard:
        t = ''.join(tokens(w)); b += t
        when += [(s + (e - s) * k / len(t), s + (e - s) * (k + 1) / len(t)) for k in range(len(t))]
    start, end, found = [None] * len(words), [None] * len(words), 0
    for block in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(block.size):
            i, (s, e) = owner[block.a + k], when[block.b + k]; found += 1
            start[i] = s if start[i] is None else min(start[i], s); end[i] = e if end[i] is None else max(end[i], e)
    if not a or found < len(a) * .5: return None
    i = 0
    while i < len(words):                              # words that were not found share the time between their neighbours
        if start[i] is None:
            j = i
            while j < len(words) and start[j] is None: j += 1
            left = end[i - 1] if i else (heard[0][1] if heard else 0); right = start[j] if j < len(words) else max(left, heard[-1][2]); step = max(0, right - left) / (j - i)
            for k in range(i, j): start[k], end[k] = left + step * (k - i), left + step * (k - i + 1)
            i = j
        else: i += 1
    out, last = [], 0.0
    for w, s, e in zip(words, start, end): s = max(s, last); e = max(e, s + .02); out.append((w.shown, s, e)); last = s
    out = [(w, s, min(e, out[k + 1][1]) if k + 1 < len(out) and out[k + 1][1] > s else e) for k, (w, s, e) in enumerate(out)]
    return [x for x in out if x[0]]


def estimate(words, a: float, b: float) -> list:
    """Spreads the words over the time from a to b by their length. Good enough for a draft."""
    weight = [len(w.spoken) + 1.5 + (6 if w.spoken.rstrip('"\')').endswith(('.', '!', '?', ':')) else 3 if w.spoken.endswith((',', ';')) else 0) for w in words]
    total, at, out = sum(weight) or 1, a, []
    for w, n in zip(words, weight):
        d = (b - a) * n / total
        if w.shown: out.append((w.shown, at, at + d * (len(w.spoken) + 1) / n))
        at += d
    return out
