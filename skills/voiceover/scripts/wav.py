"""Small sound tools without extra packages. Samples are an array of 16-bit numbers, one channel. ffmpeg does the heavy work."""
from __future__ import annotations

import array
import functools
import json
import math
import random
import re
import shutil
import subprocess
import sys
from operator import mul
from pathlib import Path

OLDEST = (5, 1)                                               # of ffmpeg, from the year 2022


@functools.lru_cache(maxsize=None)
def version() -> tuple:
    """(7, 1) for ffmpeg 7.1. A build that has no number is a new one."""
    f = shutil.which('ffmpeg')
    if not f: return (0, 0)
    m = re.search(r'version n?(\d+)\.(\d+)', subprocess.run([f, '-version'], capture_output=True, encoding='utf-8', errors='replace').stdout); return (int(m[1]), int(m[2])) if m else (99, 0)


def ffmpeg() -> str:
    f = shutil.which('ffmpeg')
    if not f: raise SystemExit('ffmpeg is missing. Install it: "brew install ffmpeg" (Mac), "winget install ffmpeg" (Windows), "sudo apt install ffmpeg" (Linux)')
    if version() < OLDEST: raise SystemExit(too_old())
    return f


def too_old() -> str: return '{} has the version {}.{}, and {}.{} or newer is needed. Get one from https://ffmpeg.org/download.html'.format(shutil.which('ffmpeg'), *version(), *OLDEST)


def filters_from(file) -> list: return ['-filter_complex_script' if version() < (7, 0) else '-/filter_complex', str(file)]


def from_bytes(raw: bytes) -> array.array:
    a = array.array('h'); a.frombytes(raw[:len(raw) // 2 * 2])
    if sys.byteorder == 'big': a.byteswap()
    return a


def to_bytes(a: array.array) -> bytes:
    if sys.byteorder == 'big': a = array.array('h', a); a.byteswap()
    return a.tobytes()


def chunks(data: bytes):
    """(rate, channels, bits, sound) of a WAV file. Only the 'data' part is sound: some services add a certificate after it,
    which would play as a burst of noise."""
    rate, channels, bits, sound, at = 0, 1, 16, b'', 12
    while at + 8 <= len(data):
        name, size = data[at:at + 4], int.from_bytes(data[at + 4:at + 8], 'little'); at += 8
        if name == b'fmt ':
            channels = int.from_bytes(data[at + 2:at + 4], 'little'); rate = int.from_bytes(data[at + 4:at + 8], 'little'); bits = int.from_bytes(data[at + 14:at + 16], 'little')
        elif name == b'data':
            if size >= 0xFFFFFF00 or at + size > len(data): size = len(data) - at      # a stream that did not know its length
            sound += data[at:at + size]
        at += size + (size & 1)
    return rate, channels, bits, sound


def decode(data: bytes, kind: str = '', rate: int = 0):
    """Any sound file as (samples, rate). kind 'pcm' means raw 16-bit samples at the given rate."""
    if not data: raise ValueError('the service sent no sound')
    if data[:4] == b'RIFF':
        r, ch, bits, sound = chunks(data)
        if bits == 16 and r:
            a = from_bytes(sound)
            return (a if ch == 1 else array.array('h', (sum(a[i:i + ch]) // ch for i in range(0, len(a) - ch + 1, ch)))), r
    elif kind == 'pcm':
        return from_bytes(data), rate
    out = rate or 44100
    p = subprocess.run([ffmpeg(), '-v', 'error', '-i', 'pipe:0', '-ac', '1', '-ar', str(out), '-f', 's16le', 'pipe:1'], input=data, capture_output=True)
    if p.returncode or not p.stdout: raise ValueError('the sound could not be read: ' + p.stderr.decode(errors='replace')[:200])
    return from_bytes(p.stdout), out


def read(path):
    if not Path(path).is_file(): raise SystemExit(f'There is no file {path}')
    with open(path, 'rb') as f: first = f.read(4)
    if first == b'RIFF': return decode(Path(path).read_bytes())
    p = subprocess.run([ffmpeg(), '-v', 'error', '-i', str(path), '-map', '0:a:0', '-ac', '1', '-c:a', 'pcm_s16le', '-f', 'wav', 'pipe:1'], capture_output=True)      # keeps the rate of the recording
    if p.returncode or not p.stdout: raise SystemExit(f'{path} has no sound that I can read')
    return decode(p.stdout)


def write(path, a: array.array, rate: int):
    raw = to_bytes(a)
    head = b'RIFF' + (36 + len(raw)).to_bytes(4, 'little') + b'WAVEfmt ' + (16).to_bytes(4, 'little') + (1).to_bytes(2, 'little') + (1).to_bytes(2, 'little') \
        + rate.to_bytes(4, 'little') + (rate * 2).to_bytes(4, 'little') + (2).to_bytes(2, 'little') + (16).to_bytes(2, 'little') + b'data' + len(raw).to_bytes(4, 'little')
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.part'); tmp.write_bytes(head + raw); tmp.replace(path)


def resample(a, rate, new):
    if rate == new: return a
    p = subprocess.run([ffmpeg(), '-v', 'error', '-f', 's16le', '-ar', str(rate), '-ac', '1', '-i', 'pipe:0', '-ar', str(new), '-f', 's16le', 'pipe:1'], input=to_bytes(a), capture_output=True, check=True)
    return from_bytes(p.stdout)


def levels(a, rate, step=.01) -> list:
    """Loudness of every 10 ms in dB below full scale."""
    n = max(1, int(rate * step)); out = []
    for i in range(0, len(a) - n + 1, n):
        b = a[i:i + n]; out.append(10 * math.log10(sum(map(mul, b, b)) / n / 1073741824 + 1e-12))
    return out


def trim(a, rate, before=.04, after=.12, below=42):
    """Cuts the silence at both ends. Returns (samples, seconds cut at the start)."""
    e = levels(a, rate)
    if not e: return a, 0.0
    on = [i for i, v in enumerate(e) if v > max(e) - below]
    first, last = max(0, on[0] - round(before * 100)), min(len(e), on[-1] + 1 + round(after * 100)); n = int(rate * .01)
    return a[first * n:last * n], first * .01


def speech_level(a, rate) -> float:
    """Average loudness of the parts with speech, in dB."""
    e = levels(a, rate); top = max(e, default=-120); loud = [10 ** (v / 10) for v in e if v > top - 30]
    return 10 * math.log10(sum(loud) / len(loud)) if loud else -120.0


def gain(a, db: float):
    f = 10 ** (db / 20); peak = max(max(a, default=0), -min(a, default=0)) or 1
    f = min(f, 32000 / peak)
    return a if abs(f - 1) < .001 else array.array('h', [int(v * f) for v in a])


def fade(a, rate, seconds=.01):
    n = min(int(rate * seconds), len(a) // 2); a = array.array('h', a)
    for i in range(n): a[i] = int(a[i] * i / n); a[-1 - i] = int(a[-1 - i] * i / n)
    return a


def quiet(rate, seconds, db=-76):
    """A pause with a trace of room noise. Digital silence between sentences sounds like a fault in headphones."""
    n = int(rate * seconds)
    if db <= -96: return array.array('h', bytes(2 * n))
    top = max(1, round(32768 * 10 ** (db / 20) * 1.7)); r = random.Random(n)
    return array.array('h', [r.randint(-top, top) for _ in range(n)])


def gaps(a, rate, shortest=.16, below=34) -> list:
    """Pauses inside the speech: [(start, end)] in seconds."""
    e = levels(a, rate); top = max(e, default=0); out, start = [], None
    for i, v in enumerate(e + [0]):
        if v < top - below and i < len(e):
            if start is None: start = i
        elif start is not None:
            if (i - start) * .01 >= shortest and start > 5 and i < len(e) - 5: out.append((start * .01, i * .01))
            start = None
    return out


def two_levels(e) -> tuple:
    """(background, voice) in dB. A clear recording has 45 dB or more between them."""
    low = sorted(e)[len(e) // 10]; top = max(e); loud = [10 ** (v / 10) for v in e if v > max(top - 25, (low + top) / 2)]; return low, 10 * math.log10(sum(loud) / len(loud)) if loud else top


def pauses(e, shortest=.6) -> list:
    """[(start, end)] where nobody speaks. The limit lies between the noise of the room and the voice, and both are measured."""
    low, voice = two_levels(e); limit = low + min(20, max(5, (voice - low) * .35)); out, start = [], None
    for i, v in enumerate(e + [99]):
        if v < limit: start = i if start is None else start
        elif start is not None: out.append((start / 100, i / 100)) if (i - start) / 100 >= shortest else None; start = None
    return out


def faster(a, rate, factor):
    """Shorter without a higher voice."""
    if factor < 1.005: return a
    p = subprocess.run([ffmpeg(), '-v', 'error', '-f', 's16le', '-ar', str(rate), '-ac', '1', '-i', 'pipe:0', '-af', f'atempo={factor:.4f}', '-f', 's16le', 'pipe:1'], input=to_bytes(a), capture_output=True, check=True)
    return from_bytes(p.stdout)


def loudness(path) -> dict:
    """Integrated loudness (LUFS), loudness range and true peak (dBTP) of a file."""
    p = subprocess.run([ffmpeg(), '-hide_banner', '-nostats', '-i', str(path), '-map', '0:a:0', '-af', 'ebur128=peak=true:dualmono=true', '-f', 'null', '-'], capture_output=True, encoding='utf-8', errors='replace')
    tail = p.stderr[p.stderr.rfind('Summary:'):]

    def number(pattern): m = re.search(pattern, tail); return float(m[1]) if m else float('nan')
    return dict(lufs=number(r'I:\s+(-?[\d.]+) LUFS'), range=number(r'LRA:\s+(-?[\d.]+) LU'), peak=number(r'Peak:\s+(-?[\d.]+|-inf) dBFS'))


def master(src, dst, lufs=-16.0, peak=-1.5, rate=48000):
    """Brings a file to a loudness target in two passes: measure, then correct evenly."""
    want = f'loudnorm=I={lufs}:TP={peak}:LRA=11:dual_mono=true'     # one channel is heard on two loudspeakers, which counts as 3 dB more
    p = subprocess.run([ffmpeg(), '-hide_banner', '-nostats', '-i', str(src), '-af', want + ':print_format=json', '-f', 'null', '-'], capture_output=True, encoding='utf-8', errors='replace')
    m = re.search(r'\{[^{}]*"input_i"[^{}]*\}', p.stderr, re.S)
    if not m: raise SystemExit('ffmpeg could not measure ' + str(src))
    v = json.loads(m[0])
    second = f"{want}:measured_I={v['input_i']}:measured_TP={v['input_tp']}:measured_LRA={v['input_lra']}:measured_thresh={v['input_thresh']}:offset={v['target_offset']}:linear=true"
    subprocess.run([ffmpeg(), '-v', 'error', '-y', '-i', str(src), '-af', second, '-ar', str(rate), '-c:a', 'pcm_s16le', str(dst)], check=True)
