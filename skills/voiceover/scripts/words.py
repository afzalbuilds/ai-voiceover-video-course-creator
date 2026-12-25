"""Compares what a voice should say with what a speech recognizer heard. `python3 words.py` runs the tests.

The recognizer writes "Port 1883, 20%" where the script says "port eighteen eighty-three, twenty percent". Both are
brought to one form first, so that only real differences are left: missing words, wrong words, added words.
"""
from __future__ import annotations

import difflib
import re
import unicodedata

ONES = {w: i for i, w in enumerate('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split())}
TENS = {w: 10 * i for i, w in enumerate('twenty thirty forty fifty sixty seventy eighty ninety'.split(), 2)}
SCALE = {'thousand': 10**3, 'million': 10**6, 'billion': 10**9}
ORDINAL = {'first': '1st', 'second': '2nd', 'third': '3rd', 'fourth': '4th', 'fifth': '5th', 'sixth': '6th', 'seventh': '7th', 'eighth': '8th', 'ninth': '9th', 'tenth': '10th'}
# Written differently, spoken the same, or a matter of spelling. Not a mistake of the voice.
SAME = {
    'okay': 'ok', 'gonna': 'goingto', 'cannot': 'cant', 'dot': '', 'point': '', 'oh': 'o', 'ctrl': 'control', 'colour': 'color', 'grey': 'gray', 'centre': 'center',
    'behaviour': 'behavior', 'favourite': 'favorite', 'licence': 'license', 'programme': 'program', 'cheque': 'check', 'yml': 'yaml', 'usr': 'user',
    'kb': 'kilobytes', 'kilobyte': 'kilobytes', 'mb': 'megabytes', 'megabyte': 'megabytes', 'gb': 'gigabytes', 'gigabyte': 'gigabytes', 'tb': 'terabytes', 'terabyte': 'terabytes',
    'khz': 'kilohertz', 'mhz': 'megahertz', 'ghz': 'gigahertz', 'ms': 'milliseconds', 'millisecond': 'milliseconds', 'kg': 'kilograms', 'kilogram': 'kilograms', 'km': 'kilometers',
    'kilometer': 'kilometers', 'kilometres': 'kilometers', 'cm': 'centimeters', 'centimetres': 'centimeters', 'mm': 'millimeters', 'millimetres': 'millimeters', 'vs': 'versus',
    'write': 'right', 'writes': 'rights', 'their': 'there', 'theyre': 'there', 'hear': 'here', 'buy': 'by', 'bye': 'by', 'know': 'no', 'knew': 'new', 'weather': 'whether',
    'weak': 'week', 'brake': 'break', 'too': 'two', 'four': 'for', 'its': 'its', 'youre': 'your', 'whos': 'whose', 'mail': 'male', 'sale': 'sail', 'plane': 'plain', 'piece': 'peace', 'wait': 'weight', 'waste': 'waist',
}
LETTERS = {'u': 'you', 'r': 'are', 'y': 'why', 'b': 'be', 'bee': 'be', 'c': 'see', 'sea': 'see'}      # a letter that stands alone sounds like a word
SIGNS = {'%': ' percent ', '$': ' dollar ', '#': ' hash ', '+': ' plus ', '°': ' degrees ', '&': ' and ', '@': ' at ', '€': ' euro ', '£': ' pound ', '=': ' equals '}


def tokens(text: str) -> list:
    """Lower-case words. Number words become digits, so "eighty-eight eighty-three" and "8883" are the same."""
    s = unicodedata.normalize('NFKC', text).lower().replace('’', "'").replace("'", '')
    s = re.sub(r'\bhundred and (?=(?:' + '|'.join([*list(ONES)[1:], *TENS]) + r')\b)', 'hundred ', s)
    s = re.sub(r'\ba (?=(?:hundred|thousand|million|billion)\b)', 'one ', s)
    for a, b in SIGNS.items(): s = s.replace(a, b)
    s = re.sub(r'(?<=\d)[, ](?=\d{3}\b)', '', s)
    s = re.sub(r'\b[a-z]\b(?:[ .-]+\b[a-z]\b)+', lambda m: re.sub(r'[ .-]', '', m[0]), s)            # D N S and D.N.S. are DNS
    out, total, cur, last = [], 0, 0, None

    def flush():
        nonlocal total, cur, last
        if last is not None: out.append(str(total + cur))
        total, cur, last = 0, 0, None
    for w in re.findall(r'[^\W\d_]+|\d+(?:st|nd|rd|th)\b|\d+|[.,;:?!]', s):
        if w in ONES or w in TENS:
            v = ONES.get(w, TENS.get(w))
            if not (last in (None, 'hundred', 'scale') or (last == 'tens' and 1 <= v <= 9)): flush()
            cur += v; last = 'tens' if w in TENS else 'ones'
        elif w == 'hundred' and last in ('ones', 'tens') and 0 < cur < 100: cur *= 100; last = 'hundred'
        elif w in SCALE and last in ('ones', 'tens', 'hundred') and cur: total += cur * SCALE[w]; cur = 0; last = 'scale'
        elif w in SCALE and out and out[-1].isdigit() and last is None: out[-1] = str(int(out[-1]) * SCALE[w])
        elif w in ORDINAL and last == 'tens': cur += int(ORDINAL[w][:-2]); total += cur; cur = 0; out.append(str(total) + ORDINAL[w][-2:]); total, last = 0, None
        else:
            flush(); w = ORDINAL.get(w, w); w = LETTERS.get(w, w); w = SAME.get(w, w)
            if w and w not in '.,;:?!': out.append('4' if w == 'for' else '2' if w == 'two' else w)
    flush()
    return out


def said(heard: str, words) -> str:
    """Where the recognizer writes a word as it stands in the captions ("nginx"), put what the voice was told to say ("engine x"). Then only real mistakes are left."""
    for shown, spoken in {(w.shown.strip('.,;:?!()"\'“”‘’'), w.spoken.strip('.,;:?!()"\'“”‘’')) for w in words if w.shown and w.spoken and w.shown != w.spoken}:
        if shown and shown.lower() != spoken.lower(): heard = re.sub(r'(?<!\w)' + re.escape(shown) + r'(?!\w)', lambda m: spoken, heard, flags=re.I)
    return heard


def compare(want: str, heard: str):
    a, b = ''.join(tokens(want)), ''.join(tokens(heard))
    a, b = a.replace('to', '2') if '2' in b else a, b.replace('to', '2') if '2' in a else b
    wrong, where = 0, []
    for op, i, j, x, y in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op != 'equal':
            wrong += max(j - i, y - x); where.append(f'{a[max(0, i - 8):i]}[{a[i:j]}>{b[x:y]}]{a[j:j + 8]}')
    return wrong, where


SIGN = re.compile(r'(?:(?<=[\s("\'“‘])|^)(?:--|[-–—−])\s?(?=[A-Za-z]\b|\d)|(?:(?<=\s)|^)--(?=\s|[a-z])|%|/')


def difference(want: str, heard: str):
    """(number of wrong letters, readable list). A recognizer may write a sign for a word: "-c" for "minus c", "home/room"
    for "home slash room". Every sign is read the way that fits the script best."""
    parts, signs = SIGN.split(heard), SIGN.findall(heard)
    best = compare(want, heard)
    if not signs or best[0] == 0 or len(signs) > 12: return best
    choices = [{'%': [' percent ', ' '], '/': [' slash ', ' ']}.get(q.strip(), [' ', ' minus ', ' dash ', ' two dashes ']) for q in signs]
    now = [c[0] for c in choices]

    def text(c): return parts[0] + ''.join(x + y for x, y in zip(c, parts[1:]))
    r = compare(want, text(now))
    if r[0] < best[0]: best = r
    for i, options in enumerate(choices):
        for q in options[1:]:
            new = now[:i] + [q] + now[i + 1:]; r = compare(want, text(new))
            if r[0] < best[0]: best, now = r, new
    return best


def differ(a: list, b: list) -> tuple:
    """Cuts off what is said the same at the beginning and at the end of two short lists of words."""
    if len(a) > 8 or len(b) > 8: return a, b
    same = lambda x, y: x and y and difference(' '.join(x), ' '.join(y))[0] == 0
    a, b = next(((a[:i], b[:j]) for i in range(len(a)) for j in range(len(b)) if (i or j) and same(a[i:], b[j:])), (a, b))
    return next(((a[i:], b[j:]) for i in range(len(a), 0, -1) for j in range(len(b), 0, -1) if (i < len(a) or j < len(b)) and same(a[:i], b[:j])), (a, b))


def changes(want: str, heard: str) -> list:
    """The differences in whole words, for a readable message: missing "not", added "and", "port" became "part"."""
    def whole(text):                                                    # as they are written. D N S is one word here
        out = []
        for w in (w.strip('.,;:?!()"“”‘’') for w in text.split()):
            one = len(w) == 1 and w.isalpha()
            if one and out and out[-1][1]: out[-1] = (out[-1][0] + w, True)
            elif tokens(w): out.append((w, one))
        return [w for w, _ in out]
    a, b, out = whole(want), whole(heard), []
    for op, i, j, x, y in difflib.SequenceMatcher(None, [''.join(tokens(w)) for w in a], [''.join(tokens(w)) for w in b], autojunk=False).get_opcodes():
        if op == 'equal' or difference(' '.join(a[i:j]), ' '.join(b[x:y]))[0] == 0: continue
        left, right = (' '.join(k) for k in differ(a[i:j], b[x:y]))
        out.append(f'missing "{left}"' if not right else f'added "{right}"' if not left else f'"{left}" became "{right}"')
    return out


if __name__ == '__main__':
    same = [
        ('Port eighty-eight eighty-three, and port eighteen eighty-three.', 'Port 8883 and port 1883'),
        ('In two thousand nine and twenty ten, then twenty twenty-six.', 'In 2009 and 2010, then 2026.'),
        ('Eight thousand six hundred forty messages, or one thousand times.', '8,640 messages or 1000 times'),
        ('Version three point one point one and TLS one point two.', 'version 3.1.1 and TLS 1.2'),
        ('It starts with one ninety-two dot one sixty-eight.', 'It starts with 192.168.'),
        ('Room one, then room two, twenty percent, thirty.', 'room 1 then room 2, 20%, 30'),
        ('With minus c, the tool makes a new file.', 'With -c, the tool makes a new file.'),
        ('Here it is home, slash, room one, slash, temperature.', 'Here it is home/room1/temperature.'),
        ('Three hundred and thirty ohms is a good value.', '330 ohms is a good value.'),
        ('It costs two million dollars, or a hundred.', 'It costs 2 million dollars or 100.'),
        ('The second lesson of the third part.', 'The 2nd lesson of the 3rd part.'),
        ('We need sixteen gigabytes and 2.4 gigahertz.', 'We need 16 GB and 2.4 GHz.'),
        ('I want to go there for you.', 'I want to go their for you'),
        ("Don't stop, it's the user's choice.", 'Dont stop its the users choice'),
        ('It is the twenty-first century.', 'It is the 21st century.'),
        ('Two dashes and the word help.', 'Two dashes and the word help'),
    ]
    for want, heard in same:
        n, where = difference(want, heard); assert n == 0, (want, heard, tokens(want), tokens(heard), where)
    for want, heard in [('Do not use it.', 'Do use it.'), ('In 2023 it closed.', 'In 2019 it closed.'), ('Use port 8883.', 'Use port 8083.'), ('Plug in the board.', 'Plug in the port.')]:
        assert difference(want, heard)[0] > 0, (want, heard)
    assert changes('Do not use it now', 'Do use it') == ['missing "not"', 'missing "now"']
    assert changes('So D N S translates it.', 'And so DNS translators it') == ['added "And"', '"translates" became "translators"']
    assert changes('To stash new files too, add dash you, port eighty-eight eighty-three.', 'to stash new files to add dash u, port 8883') == []
    assert changes('Open port eighteen eighty-three now.', 'Open part 1883 now.') == ['"port" became "part"'], changes('Open port eighteen eighty-three now.', 'Open part 1883 now.')
    assert difference('Look at the U R L, not at the U.R.I.', 'Look at the URL, not at the URI')[0] == 0
    print('words: all tests ok')
