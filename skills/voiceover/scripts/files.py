"""Files: reads what people wrote in any editor, and never writes over something that the scripts did not make."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


def read(path, strict=True) -> str:
    """The text of a file that a person or a program wrote. Some editors on Windows put a mark in front of it or write UTF-16."""
    raw = Path(path).read_bytes(); wide = raw[:2] in (b'\xff\xfe', b'\xfe\xff')
    if strict and not wide and b'\0' in raw[:4096]: raise SystemExit(f'{path} is not a text file')
    try: text = raw.decode('utf-16' if wide else 'utf-8-sig', 'strict' if strict else 'replace')
    except UnicodeDecodeError: raise SystemExit(f'{path} is not saved as UTF-8. Open it in your editor and save it again with the encoding UTF-8') from None
    return text.replace('\r\n', '\n').replace('\r', '\n')


def listed(path, **options) -> str:
    """One file for a list that ffmpeg reads, with options for this file. A picture needs pattern_type='none', otherwise a % in the name of its folder stands for a number."""
    return "file '" + Path(path).resolve().as_posix().replace("'", "'\\''") + "'\n" + ''.join(f'option {k} {v}\n' for k, v in options.items())


def put(new: Path, place: Path):
    """The finished file takes its place. Windows refuses this while a player has the old one open."""
    try: new.replace(place)
    except PermissionError: spare = place.with_name(f'{place.stem}.new{place.suffix}'); new.replace(spare); raise SystemExit(f'{place} is open in another program, so I could not replace it. The new one is {spare}') from None


# A "book" is a small file in the folder build/. It says what the scripts wrote for a lesson, so that they replace only their own files.
def mark(f: Path) -> str:
    """Is a file still the one that was written? Of a large one the size and both ends are enough."""
    n = f.stat().st_size; h = hashlib.sha1(str(n).encode())
    with open(f, 'rb') as o:
        h.update(o.read(1 << 20))
        if n > 1 << 20: o.seek(max(1 << 20, n - (1 << 20))); h.update(o.read())
    return h.hexdigest()


def made(book) -> dict:
    try: return json.loads(book.read_text(encoding='utf-8')) if book and book.is_file() else {}
    except ValueError: return {}                                    # a broken book only means that nothing is overwritten


def remember(book: Path, **rows):
    """Adds to the book in one go, because another command may be reading it at this moment."""
    rows = {**made(book), **rows}; book.parent.mkdir(parents=True, exist_ok=True); new = book.with_name(f'.{book.name}.{os.getpid()}'); new.write_text(json.dumps(rows, indent=1), encoding='utf-8')
    try: new.replace(book)
    except PermissionError: new.unlink(); book.write_text(json.dumps(rows, indent=1), encoding='utf-8')


def name(place: Path, book: Path) -> str:
    try: return Path(os.path.relpath(place.resolve(), book.parent.resolve())).as_posix()
    except ValueError: return str(place.resolve())                  # another drive on Windows


def make_room(place: Path, book: Path | None = None):
    """A file that the scripts did not write, or that somebody changed since, is not overwritten. It gets another name."""
    if not place.is_file() or book and made(book).get(name(place, book)) == mark(place): return
    n, kept = 1, place.with_name(f'{place.stem}.old{place.suffix}')
    while kept.exists(): n += 1; kept = place.with_name(f'{place.stem}.old{n}{place.suffix}')
    try: place.rename(kept)
    except PermissionError: raise SystemExit(f'{place} is open in another program. Close it there and try again') from None
    print(f'  LOOK  {place.name} was there already and I did not write it like that. I kept it as {kept}')


def note(place: Path, book: Path | None):
    if book: remember(book, **{name(place, book): mark(place)})


def save(place, text: str, book: Path | None = None):
    """Writes a text that the scripts made, for example captions. Corrections that somebody made by hand are kept."""
    place = Path(place); place.parent.mkdir(parents=True, exist_ok=True)
    if not (place.is_file() and place.read_bytes().decode('utf-8', 'replace').replace('\r\n', '\n') == text): make_room(place, book); place.write_text(text, encoding='utf-8')
    note(place, book)
