"""Finds text that should not be public: in videos, pictures and files. Says what kind it is and where, never the text itself.

A file private.txt (one word or phrase per line: your name, street, server names) in the folder or a parent adds your own words. A line that starts with + may be shown: "+ 104.20.23.154". Keep the file out of git.
"""
from __future__ import annotations

import csv
import hashlib
import ipaddress
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2] / 'voiceover' / 'scripts')]
import files as texts
import footage
import talk
import wav

KINDS = [
    ('private key', r'-----BEGIN [A-Z ]*PRIVATE KEY'),
    ('API key or token', r'\b(?:sk|pk|rk)[-_](?:live|test|ant|or|proj)?[-_]?[A-Za-z0-9_-]{16,}|\bgh[pousr]_[A-Za-z0-9]{20,}|\bgithub_pat_\w{20,}|\bglpat-[\w-]{16,}|\bAKIA[0-9A-Z]{12,}|\bAIza[\w-]{25,}|\bxox[abeprs]-[\w-]{10,}|\bya29\.[\w-]{20,}|\bnpm_\w{20,}|\bhf_\w{20,}|\bSG\.[\w-]{16,}|\beyJ[\w-]{12,}\.[\w.-]+'),
    ('login in an address', r'\b\w+://[^\s:/@]+:[^\s/@]+@'),
    ('password', r'(?i)\b(?:pass(?:word|wd|phrase)?|pwd|secret|api[-_ ]?key|access[-_ ]?token|auth[-_ ]?token|bearer)\b["\']?\s*(?:[:=]|\bis\b(?=\s+\S*\d))\s*["\']?(?!["\']|\*|•|<|\$|%|\{|your|the\b|my\b|example|changeme|x{3,}|none|null|true|false|process\b|os\.|env\b)[^\s"\',;]{3,}|(?i:\bbearer\s+)[\w.-]{16,}|(?<!\S)--?(?:password|passwd|passphrase|token|secret|api-?key)\s+(?!["\']?(?:\$|<|your|%|\{|-))(?=\S*\d|\S{8,})\S{4,}|(?<=\s)-P\s+(?!["\']?(?:\$|<|your|\d{1,5}\b))\S{3,}'),
    ('e-mail address', r'[\w.+-]+\s?@\s?(?!example\.|[\w.-]*\.(?:png|jpe?g|svg|js|css)\b|\d)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}'),
    ('phone number', r'(?<![\w.])\+\d[\d ()/-]{7,16}\d(?![\w.])'),
    ('card number', r'(?<![\w.-])(?:\d[ -]?){13,18}\d(?![\w.-])'),
    ('hardware address', r'(?<![\w:.-])[\dA-Fa-fOo]{2}\s?([:-])\s?[\dA-Fa-fOo]{2}(?:\s?\1\s?[\dA-Fa-fOo]{2}){4}(?![\w:-])|(?<![\w.:])(?=[\d.]*[A-Fa-f])(?:[\dA-Fa-f]{4}\.){2}[\dA-Fa-f]{4}(?![\w.:])|(?i:(?<![\w:.])[\da-f]{1,4}(?::[\da-f]{0,4}){1,5}:[\da-f]{0,2}ff:fe[\da-f]{2}:[\da-f]{1,4}(?![\w:]))'),      # the last form: an IPv6 address that is made from it
    ('public IP address', r'(?<![\w.])\d{1,3}(?:\s?\.\s?\d{1,3}){3}(?![\w.]*\d)|(?<![\w:.])[23][\dA-Fa-fOo]{3}(?::[\dA-Fa-fOo]{0,4}){2,7}(?![\w:])'),
    ('home folder with a name', r'(?:/Users/|/home/|[A-Z]:\\Users\\)(?!you\b|user\b|username\b|name\b|me\b|runner\b|ubuntu\b|pi\b|Shared\b|Public\b|<|\$|\.\.\.)[\w.-]{2,}'),
    ('account number', r'(?i)\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b'),
]
KINDS = [(k, re.compile(p)) for k, p in KINDS]
MOVIES, PICTURES = {'.mp4', '.mov', '.mkv', '.webm', '.m4v', '.avi', '.gif'}, {'.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tif', '.tiff'}
OTHERS, AGAIN = {'.git', 'node_modules', '__pycache__'}, {'frames', 'clips', 'stills'}          # AGAIN: pictures in build/ that are in the video as well
LARGE, LONG, OVER = 20_000_000, 5000, 400                          # bytes of a file, letters that are searched at once, letters that two pieces share


def luhn(t): d = [int(c) for c in t if c.isdigit()][::-1]; return sum(d[::2]) + sum(sum(divmod(2 * x, 10)) for x in d[1::2])


def harmless(kind: str, t: str) -> bool:
    if kind == 'hardware address':                                  # examples, addresses for everybody, and dates with a time
        n = re.sub(r'[^0-9a-f]', '', t.lower().replace('o', '0')); return len(n) == 12 and (len(set(n)) < 3 or n.startswith(('01005e', '3333', '00005e00', 'deadbeef')) or n in ('aabbccddeeff', '112233445566', '001122334455', '123456789abc', '0123456789ab', 'a1b2c3d4e5f6') or '-' in t and n.isdigit())
    if kind == 'public IP address' and ':' in t:
        try: a = ipaddress.IPv6Address(t.lower().replace('o', '0'))
        except ValueError: return True
        return not a.is_global or str(a).startswith('3fff:') or str(a) in ('2606:4700:4700::1111', '2606:4700:4700::1001', '2001:4860:4860::8888', '2001:4860:4860::8844', '2620:fe::fe', '2620:fe::9')
    if kind == 'public IP address':
        p = [int(x) for x in re.findall(r'\d+', t)]
        return max(p) > 255 or p[0] in (0, 10, 127) or p[0] > 223 or p[:2] in ([192, 168], [169, 254]) or p[0] == 172 and 16 <= p[1] <= 31 or p[:3] in ([192, 0, 2], [198, 51, 100], [203, 0, 113]) or p in ([1, 1, 1, 1], [1, 0, 0, 1], [8, 8, 8, 8], [8, 8, 4, 4], [9, 9, 9, 9]) or max(p) < 30
    if kind == 'card number': n = re.sub(r'\D', '', t); return luhn(n) % 10 != 0 or n[0] not in '23456' or len(set(n)) < 4 or n in ('4242424242424242', '4111111111111111', '5555555555554444')
    if kind == 'account number': return len(set(re.sub(r'\W', '', t))) < 4
    return False


SAME = str.maketrans({'o': '0', 'i': '1', 'l': '1', '|': '1', '!': '1', 's': '5', 'b': '8', 'z': '2', 'g': '9', 'q': '9'})
def plain(t): return ''.join(c.lower()[0] for c in t if not c.isspace()).translate(SAME)       # letters that text recognition mixes up count as the same. One letter stays one letter, so that the places are right
def whole(t): return unicodedata.normalize('NFC', t)                # é is one letter in some files and two in others


def words_in(f: Path) -> list: return [w.strip() for w in whole(texts.read(f)).splitlines() if len(w.strip('+ \t')) > 2 and not w.startswith('#')]


def own_words(near: Path) -> list:
    near = near.resolve(); return next((words_in(d / 'private.txt') for d in [near if near.is_dir() else near.parent, *list(near.parents)[:5]] if (d / 'private.txt').is_file()), [])


def find(text: str, own=()) -> list:
    """[(kind, start, end)]"""
    out, fine, own = [], tuple(plain(w[1:]) for w in own if w[0] == '+'), [w for w in own if w[0] != '+']
    for kind, p in KINDS: out += [(kind, m.start(), m.end()) for m in p.finditer(text) if not harmless(kind, m[0]) and not any(a <= m.start() < b for _, a, b in out) and not (fine and plain(m[0]).endswith(fine))]
    if own:
        where = [i for i, c in enumerate(text) if not c.isspace()]; p = plain(text)
        for w in map(plain, own):
            at = p.find(w)
            while at >= 0: out.append(('one of your own words', where[at], where[at + len(w) - 1] + 1)); at = p.find(w, at + 1)
    return out


# ---- reading pictures ----
def tesseract() -> str:
    """The program. Its installer for Windows does not add the folder to the PATH."""
    places = [Path(os.environ[v], p) for v, p in (('ProgramFiles', 'Tesseract-OCR/tesseract.exe'), ('LOCALAPPDATA', 'Programs/Tesseract-OCR/tesseract.exe')) if os.environ.get(v)]
    return shutil.which('tesseract') or next((str(p) for p in places if p.is_file()), '')


def reader() -> str: return 'apple' if sys.platform == 'darwin' and shutil.which('swiftc') else 'tesseract' if tesseract() else ''


def ocr(files: list) -> dict:
    """{file: [[[word, left, top, width, height], ...], ...]}, places in parts of the picture. A picture that cannot be read is not in it."""
    which = reader()
    if not which: raise SystemExit('No text recognition found. On a Mac install the command line tools ("xcode-select --install"), elsewhere tesseract ("sudo apt install tesseract-ocr", "winget install tesseract-ocr.tesseract")')
    if not files: return {}
    workers = 1 if which == 'apple' else max(1, min(4, (os.cpu_count() or 2) // 2)); groups = [files[i:i + 30] for i in range(0, len(files), 30)]; tell, out = talk.progress(len(files), 'pictures read'), {}      # several of Apple's recognizers at once can block each other for ever
    if which == 'apple':
        src = Path(__file__).with_name('ocr.swift'); exe = Path(tempfile.gettempdir()) / f'video-course-creator-{hashlib.sha1(src.read_bytes()).hexdigest()[:10]}'
        if not exe.is_file(): tmp = exe.with_suffix(f'.{os.getpid()}'); subprocess.run(['swiftc', '-O', str(src), '-o', str(tmp)], check=True, capture_output=True); tmp.replace(exe)

        def work(group):
            with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False, encoding='utf-8') as t: t.write('\n'.join(map(str, group)))
            try: p = subprocess.run([str(exe), t.name], capture_output=True, text=True, encoding='utf-8', timeout=90 + 3 * len(group))
            except subprocess.TimeoutExpired: raise SystemExit('The text recognition of macOS does not answer. Try it again, a restart of the Mac helps if it stays that way')
            finally: os.unlink(t.name)
            if p.returncode: raise SystemExit(f'The text recognition of macOS stopped: {p.stderr.strip()[-200:] or p.returncode}')
            return {d['file']: d['rows'] for d in map(json.loads, p.stdout.splitlines())}
    else:
        program = tesseract()

        def work(group):
            out = {}
            for f in group:
                p = subprocess.run([program, str(f), '-', '--psm', '11', 'tsv'], capture_output=True, text=True, encoding='utf-8', errors='replace', env={**os.environ, 'OMP_THREAD_LIMIT': '1'}); rows, w, h = {}, 1, 1
                if p.returncode or not p.stdout.strip(): continue
                for r in csv.DictReader(p.stdout.splitlines(), delimiter='\t', quoting=csv.QUOTE_NONE):
                    if r['level'] == '1': w, h = int(r['width']), int(r['height'])
                    if r['level'] == '5' and (r.get('text') or '').strip(): rows.setdefault((r['block_num'], r['par_num'], r['line_num']), []).append([r['text'], int(r['left']) / w, int(r['top']) / h, int(r['width']) / w, int(r['height']) / h])
                out[str(f)] = list(rows.values())
            return out
    with ThreadPoolExecutor(workers) as pool:
        for i, d in enumerate(pool.map(work, groups), 1): out.update(d); tell(min(len(files), 30 * i))
    return out


def joined(rows) -> list:
    """Text recognition tears some lines into pieces, and half an address looks like nothing. Pieces at the same height with less than three letters between them become one line again."""
    out = []
    for row in sorted((r for r in rows if r), key=lambda r: r[0][1]):
        _, left, top, _, high = row[0]; letter = sum(w[3] for w in row) / max(1, sum(len(w[0]) for w in row))
        before = next((o for o in out if abs(o[-1][2] + o[-1][4] / 2 - top - high / 2) < max(high, o[-1][4]) / 2 and -letter < left - o[-1][1] - o[-1][3] < 3 * letter), None)
        if before: before.extend(row)
        else: out.append(list(row))
    return out


def in_rows(rows, own) -> list:
    """[(kind, [left, top, width, height])]"""
    out = []
    for row in joined(rows):
        text, spans = '', []
        for w in row: word = whole(w[0]); spans.append((len(text), len(text) + len(word), w)); text += word + ' '
        for kind, a, b in find(text, own):
            hit = [w for x, y, w in spans if x < b and y > a]
            if hit: l, t = min(w[1] for w in hit), min(w[2] for w in hit); out.append((kind, [l, t, max(w[1] + w[3] for w in hit) - l, max(w[2] + w[4] for w in hit) - t]))
    return out


# ---- what can be scanned ----
def movie(path: Path, every=1.0, own=(), tell=lambda t: None) -> list:
    """[(kind, from, to, box)] in a video. Reads one picture every so many seconds, but only when something has changed."""
    with tempfile.TemporaryDirectory() as tmp:
        rate = 1 / every; p = subprocess.run([wav.ffmpeg(), '-v', 'error', '-i', str(path), '-an', '-vf', f'fps={rate:.4f},mpdecimate=hi=600:lo=200:frac=0.02', '-fps_mode', 'passthrough', '-frame_pts', '1', '-q:v', '2', str(Path(tmp) / '%07d.jpg')], capture_output=True, encoding='utf-8', errors='replace')
        if not p.returncode and not any(Path(tmp).iterdir()): subprocess.run([wav.ffmpeg(), '-v', 'error', '-i', str(path), '-frames:v', '1', '-update', '1', str(Path(tmp) / '0000000.jpg')], capture_output=True)      # a very short clip
        files = sorted(Path(tmp).glob('*.jpg'))
        if p.returncode or not files: raise SystemExit(f'{path} cannot be read as a video')
        tell(f'{len(files)} different pictures to read'); end = footage.probe(path)['duration']; read = ocr([str(f) for f in files]); lost = [f for f in files if str(f) not in read]
        if lost: raise SystemExit(f'{path}: the text recognition could not read {len(lost)} of {len(files)} pictures, so I cannot say that nothing is there')
        times = [int(f.stem) * every for f in files] + [end]; open_, out = [], []
        for f, a, b in zip(files, times, times[1:]):
            now = in_rows(read.get(str(f), []), own); still = []
            for kind, box in now:
                same = next((o for o in open_ if o[0] == kind and all(abs(x - y) < .02 for x, y in zip(o[3], box))), None)
                if same: open_.remove(same); same[2] = b; same[3] = [min(same[3][0], box[0]), min(same[3][1], box[1]), max(same[3][2], box[2]), max(same[3][3], box[3])]; still.append(same)
                else: still.append([kind, a, b, box])
            out += open_; open_ = still
    return sorted((tuple(x) for x in out + open_), key=lambda x: x[1])


def masks(hits, end, every=1.0) -> list:
    """The same finds as entries for "hide" in footage.json, a little larger on every side. They begin one look earlier, because the text came at some time between two looks."""
    out = []
    for _, a, b, (x, y, w, h) in hits:
        box = [max(0, x - .006), max(0, y - .008), min(1, w + .012), min(1, h + .016)]; out.append({'from': round(max(0, a - every), 2), 'to': round(min(end, b + .25), 2), 'box': [round(v, 4) for v in box], 'how': 'fill'})
    return out


def text_of(raw: bytes):
    """The text in these bytes, or None when they are something else, for example sound."""
    head = raw[:4000]
    if raw[:2] in (b'\xff\xfe', b'\xfe\xff'): return raw.decode('utf-16', 'replace')
    if b'\0' in head:                                               # UTF-16 without a mark has a zero beside every Latin letter
        for code, zeros in (('utf-16-le', head[1::2]), ('utf-16-be', head[::2])):
            if zeros.count(0) > .4 * len(head) / 2 and head.count(0) < .6 * len(head) and not re.search(r'[\0-\x06\x0e-\x1a\x1c-\x1f]', head.decode(code, 'replace')): return raw.decode(code, 'replace')      # quiet sound looks similar, but it has signs that no text has
        return None
    return raw.decode('utf-8-sig', 'replace')


def inside(name: str, raw: bytes, own) -> list:
    """[(kind, line)] of one text. Long lines are searched in pieces."""
    t = text_of(raw)
    if t is None: return None
    if raw[:5] == b'<?xml' and 'schemas.openxmlformats.org' in t[:3000]: t = re.sub(r'</(?:w:p|a:p|row|si)>', '\n', t); t = re.sub(r'<[^>]+>', '', t)     # Word and PowerPoint cut words into pieces
    out = []
    for i, line in enumerate(whole(t).splitlines(), 1):
        for at in range(0, max(1, len(line) - OVER), LONG - OVER): out += [(kind, i) for kind, _, _ in find(line[at:at + LONG], own) if (kind, i) not in out[-20:]]
    return out


def things(path: Path) -> list:
    """The files of a folder that are worth a look."""
    keep = lambda f: f.is_file() and f.name not in ('private.txt', '.DS_Store') and not OTHERS & set(f.relative_to(path).parts) and not any(a == 'build' and b in AGAIN for a, b in zip(f.relative_to(path).parts, f.relative_to(path).parts[1:]))
    return [path] if path.is_file() else [f for f in sorted(path.rglob('*')) if keep(f)]


def files(path: Path, own=()) -> tuple:
    """([(kind, file, line)], [files that could not be read]) for everything that is not a picture or a video. Looks into zip and Office files as well."""
    out, unread = [], []
    for f in things(path):
        if f.suffix.lower() in MOVIES | PICTURES: continue
        if path.is_dir(): name = whole(f.relative_to(path).as_posix()); out += [(f'{kind}, in the name of the file', f, 0) for kind in {k for t in (name, re.sub(r'[-_.]+', ' ', name)) for k, _, _ in find(t, own)}]
        if f.stat().st_size > LARGE and not zipfile.is_zipfile(f): unread.append(f); continue
        if zipfile.is_zipfile(f):
            try:
                with zipfile.ZipFile(f) as z:
                    for x in z.infolist():
                        if x.is_dir(): continue
                        r = None if x.file_size > LARGE or x.flag_bits & 1 else inside(x.filename, z.read(x), own); place = Path(f'{f}/{x.filename}')
                        if r is None and place.suffix.lower() not in ('.xml', '.rels', '.bin'): unread.append(place)
                        out += [(kind, place, line) for kind, line in r or []]
            except (zipfile.BadZipFile, OSError, RuntimeError, NotImplementedError): unread.append(f)
            continue
        raw = f.read_bytes()
        if raw[:5] == b'%PDF-' and shutil.which('pdftotext'): raw = subprocess.run(['pdftotext', '-layout', '-enc', 'UTF-8', str(f), '-'], capture_output=True).stdout or raw
        r = None if raw[:5] == b'%PDF-' else inside(f.name, raw, own)
        if r is None: unread.append(f)
        out += [(kind, f, line) for kind, line in r or []]
    return out, unread
