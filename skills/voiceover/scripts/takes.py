"""Every recording a service made is kept in the folder takes/, so that nothing is paid for twice.

One folder per text and voice. Inside it: 1.wav, 1.json, 2.wav, 2.json ... and, when somebody chose a take, the file pick.
"""
from __future__ import annotations

import hashlib
import json
import re
import statistics
import time
from pathlib import Path

import wav
from dialects import text_of
from script import plain
from words import changes, difference, said, tokens

MATTERS = ('stability', 'similarity', 'clone_strength', 'exaggeration', 'speed', 'volume', 'seed', 'expressiveness', 'temperature', 'instructions', 'sample_text', 'base_url', 'output_format', 'language')


def save(folder: Path, n: int, info: dict):
    info = {k: v for k, v in info.items() if k not in ('number', 'file')}
    (folder / f'{n}.json').write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding='utf-8')


def keep(folder: Path, take, about: dict) -> int:
    """Stores what a service sent as the next take in this folder."""
    folder.mkdir(parents=True, exist_ok=True); a, cut = wav.trim(take.samples, take.rate); n = 1
    while (folder / f'{n}.json').exists() or (folder / f'{n}.wav').exists(): n += 1
    end = wav.levels(take.samples[-int(take.rate * .03):], take.rate) or [-120]; top = max(wav.levels(a, take.rate), default=-120)
    wav.write(folder / f'{n}.wav', a, take.rate)
    save(folder, n, {**about, 'seconds': round(len(a) / take.rate, 3), 'dollars': take.dollars, 'abrupt': end[-1] > top - 14, 'clipped': sum(1 for v in a if v > 32700 or v < -32700) > 40,
                     'made': time.strftime('%Y-%m-%d %H:%M'), 'words': [(w, round(s - cut, 3), round(e - cut, 3)) for w, s, e in take.words] if take.words else None})
    return n


class Piece:
    """One request to a voice service: a step of the script, or a part of it when the mood changes inside the step."""

    def __init__(self, step, passages, pause, folder, provider, model, voice):
        self.step, self.passages, self.pause = step, passages, pause
        self.words = [w for p in passages for w in p.items if hasattr(w, 'spoken')]
        self.spoken = plain([w for w in self.words])
        self.text = text_of(passages, provider.dialect(model))
        self.directions = [p.direction for p in passages]
        sample = provider.settings.get('sample')
        mark = [provider.name, model, voice, self.text, [provider.dialect(model).beside(d) for d in self.directions], {k: provider.settings[k] for k in MATTERS if provider.settings.get(k) not in (None, '')},
                hashlib.sha1(Path(sample).read_bytes()).hexdigest() if sample else '']
        self.key = hashlib.sha1(json.dumps(mark, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:14]
        self.folder = folder / self.key

    @property
    def letters(self): return len(''.join(tokens(self.spoken))) or 1

    def takes(self) -> list:
        out = []
        for f in sorted((f for f in self.folder.glob('*.json') if f.stem.isdigit()), key=lambda f: int(f.stem)):
            if f.with_suffix('.wav').exists(): out.append({**json.loads(f.read_text(encoding='utf-8')), 'number': int(f.stem), 'file': f.with_suffix('.wav')})
        return out

    def about(self) -> dict: return {'step': self.step.id, 'text': self.text, 'spoken': self.spoken, 'directions': self.directions}
    def add(self, take, about: dict) -> int: return keep(self.folder, take, {**about, **self.about()})
    def save(self, n, info): save(self.folder, n, info)

    def note_heard(self, n, heard: dict):
        """Stores what the recognizer understood, and when each word was spoken."""
        info = json.loads((self.folder / f'{n}.json').read_text(encoding='utf-8'))
        info['heard'] = heard['text']; text = said(heard['text'], self.words); info['wrong'], info['where'] = difference(self.spoken, text); info['changes'] = changes(self.spoken, text)
        info['heard_words'] = [(w, round(s, 3), round(e, 3)) for w, s, e in heard['words']]
        self.save(n, info)

    # ---- which take is good ----
    def pace(self, t): return self.letters / max(.3, t['seconds'])

    def problems(self, t, usual=None, english=True) -> list:
        out = []
        if 'wrong' in t:
            allowed = (1 + self.letters // 200) if english else max(3, self.letters * .12)
            if t['wrong'] > allowed: out.append(', '.join(t.get('changes', [])[:4]) or f'heard "{t["heard"][:90] or "nothing"}"')
        p = self.pace(t)
        if self.letters > 12 and usual and (p > usual * 1.4 or p < usual * .62): out.append(f'{"fast" if p > usual else "slow"} ({p:.0f} letters a second, usual is {usual:.0f})')
        if t.get('clipped'): out.append('distorted')
        if t.get('abrupt') and any(c.startswith('missing') for c in t.get('changes', [])): out.append('cut off at the end')
        return out

    def score(self, t, usual=None): return -.03 * t.get('wrong', 0) - (.05 if usual and not usual * .62 <= self.pace(t) <= usual * 1.4 else 0) - (.2 if t.get('clipped') else 0)

    def chosen(self, usual=None):
        all_takes = self.takes(); pick = self.folder / 'pick'
        if pick.exists():
            n = int(pick.read_text(encoding='utf-8')); found = next((t for t in all_takes if t['number'] == n), None)
            if found: return {**found, 'picked': True}
        return max(all_takes, key=lambda t: (self.score(t, usual), -t['number']), default=None)

    def pick(self, n):
        if n not in [t['number'] for t in self.takes()]: raise SystemExit(f'Step {self.step.id} has no take {n}')
        (self.folder / 'pick').write_text(str(n), encoding='utf-8')


def usual_pace(pieces) -> float | None:
    v = [p.pace(t) for p in pieces if p.letters > 25 for t in p.takes()]
    return statistics.median(v) if len(v) > 2 else None


def split_long(passages, limit, dialect) -> list:
    """Cuts a request that is too long for the service at the end of a sentence."""
    if len(text_of(passages, dialect)) <= limit: return [passages]
    out, now, size = [], [], 0
    for p in passages:
        items = []
        for i in p.items:
            items.append(i); size += len(getattr(i, 'spoken', '')) + 1
            if size > limit * .6 and re.search(r'[.!?。！？۔।]["\')」』”’]*$', getattr(i, 'spoken', '')) or size > limit * .9:
                out.append([*now, type(p)(p.direction, items)]); now, items, size = [], [], 0
        if items: now.append(type(p)(p.direction, items))
    return out + ([now] if now else [])
