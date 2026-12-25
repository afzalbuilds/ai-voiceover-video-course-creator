"""One picture that shows a whole recording: the moments at which something changes, with their times. For finding the right cuts without watching."""
from __future__ import annotations

import base64
import html
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2] / x / 'scripts') for x in ('slides', 'voiceover')]
import footage
import wav
from chrome import Page


def moments(path, a, b, count, every=.5) -> list:
    """[(seconds, jpg)]: pictures that differ, spread evenly over everything that happens."""
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([wav.ffmpeg(), '-v', 'error', '-ss', f'{a:.3f}', '-t', f'{b - a:.3f}', '-i', str(path), '-an', '-vf', f'fps={1 / every},mpdecimate=hi=1200:lo=500:frac=0.02,' + footage.as_jpg(footage.probe(path)['video'], '640:-2'), '-fps_mode', 'passthrough', '-frame_pts', '1', '-q:v', '4', str(Path(tmp) / '%07d.jpg')], check=True, capture_output=True)
        f = sorted(Path(tmp).glob('*.jpg')); pick = f if len(f) <= count else [f[round(i * (len(f) - 1) / max(1, count - 1))] for i in range(max(1, count))]
        return [(a + int(x.stem) * every, x.read_bytes()) for x in pick]


def draw(rows, out: Path, columns=4, names=None):
    """rows: [(label, jpg)]"""
    cells = ''.join(f'<figure><figcaption>{html.escape(str(t))}</figcaption><img src="data:image/jpeg;base64,{base64.b64encode(j).decode()}"></figure>' for t, j in rows)
    page = f'<!doctype html><meta charset="utf-8"><style>body{{margin:0;padding:10px;background:#777;display:grid;grid-template-columns:repeat({columns},1fr);gap:10px;width:{columns * 480}px;box-sizing:border-box}}figure{{margin:0;background:#000}}img{{width:100%;display:block}}figcaption{{color:#fff;font:700 22px ui-monospace,Menlo,Consolas,monospace;padding:4px 10px}}</style>{cells}'
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / 'sheet.html'; f.write_text(page, encoding='utf-8')
        with Page(columns * 480, 900) as p: p.open(str(f), '[...document.images].every(i => i.complete)'); out.write_bytes(p.whole(columns * 480))
    return out
