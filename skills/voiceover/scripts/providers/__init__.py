"""Voice services behind one small interface. To add one, copy a file of this folder and add it to NAMES.

    key names, default model, dialect(model)      what it needs and how it takes directions
    speak(passages, voice, model, before, after)  -> Take(samples, rate, words or None, dollars or None)
    voices(search, model), models()               -> [(id, description)]
    clone(sample, name, transcript, language, consent) -> voice id
    price(model, letters, seconds)                -> dollars or None
    size(text, model)                             -> how many letters the service bills, when it counts in its own way
"""
from __future__ import annotations

import importlib
import re
from typing import NamedTuple, Optional

import keys
from dialects import Dialect, text_of

NAMES = ['elevenlabs', 'gemini', 'openrouter', 'fish', 'minimax', 'cartesia', 'heygen', 'inworld', 'azure', 'openai-compatible', 'system']


class Take(NamedTuple):
    samples: object
    rate: int
    words: Optional[list] = None            # [(word, start, end)] in seconds, when the service knows them
    dollars: Optional[float] = None


class Provider:
    name = ''
    keys: tuple = ()                        # environment variables that may hold the key
    default_model = ''
    default_voice = ''
    at_once = 3                             # requests at the same time
    longest = 3000                          # letters in one request
    tested = 'against the documented answers'
    clones = False
    signup = ''

    def __init__(self, settings=None):
        self.settings = settings or {}
        self._key = None

    @property
    def key(self):
        if self._key is None: self._key = keys.find(self.name, self.keys) if self.keys else ''
        if not self._key and self.keys: raise SystemExit(f'No key for {self.name}. {keys.how_to_store(self.name, self.keys)}\nGet a key: {self.signup}')
        return keys.checked(self._key, self.name)

    def has_key(self): return not self.keys or bool(keys.find(self.name, self.keys))
    def dialect(self, model) -> Dialect: return Dialect()
    def text(self, passages, model): return text_of(passages, self.dialect(model))
    def speak(self, passages, voice, model, before='', after='') -> Take: raise NotImplementedError
    def voices(self, search='', model=''): raise SystemExit(f'{self.name} has no list of voices here. Look at its website: {self.signup}')
    def models(self): return [(self.default_model, '')]
    def price(self, model, letters, seconds): return None
    def size(self, text, model): return len(text)
    def clone(self, sample, name, transcript='', language='en', consent=None): raise SystemExit(f'Cloning with {self.name} is not possible here. See the page of this service in references/')

    def number(self, name, default=None):
        v = self.settings.get(name)
        try: return default if v in (None, '') else float(v)
        except ValueError: raise SystemExit(f'"{name}" has to be a number, not "{v}"') from None


def get(name: str, settings=None) -> Provider:
    name = (name or '').strip().lower()
    if name not in NAMES: raise SystemExit(f'Unknown service "{name}". Choose one of: {", ".join(NAMES)}')
    return importlib.import_module('providers.' + name.replace('-', '_')).Service(settings)


def words_from_letters(letters: list) -> list:
    """[(letter, start, end)] -> [(word, start, end)]. Marks in [brackets] and <tags> are not spoken."""
    out, word, a, b, depth = [], '', 0.0, 0.0, 0
    for c, s, e in [*letters, (' ', 0, 0)]:
        if c in '[<': depth += 1
        if depth or c.isspace():
            if word and re.search(r'\w', word): out.append((word, a, b))
            word = ''
        else:
            if not word: a = s
            word += c; b = e
        if c in ']>': depth = max(0, depth - 1)
    return out
