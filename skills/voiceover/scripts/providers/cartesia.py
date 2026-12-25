"""Cartesia Sonic. Docs: https://docs.cartesia.ai/api-reference/tts/sse"""
from __future__ import annotations

import base64
import re
from pathlib import Path

import wav
import web
from dialects import Cartesia

from . import Provider, Take

BASE = 'https://api.cartesia.ai'
VERSION = '2026-08-14'


class Service(Provider):
    name = 'cartesia'
    keys = ('CARTESIA_API_KEY',)
    default_model = 'sonic-3.6'
    at_once = 2
    longest = 2000
    clones = True
    signup = 'https://play.cartesia.ai/keys'

    def dialect(self, model): return Cartesia()
    def head(self): return {'Authorization': 'Bearer ' + self.key, 'Cartesia-Version': VERSION}
    def price(self, model, letters, seconds): return letters * 5 / 100000       # Pro plan: $5 for 100,000 letters

    def speak(self, passages, voice, model, before='', after=''):
        config = {k: self.number(k) for k in ('speed', 'volume') if self.number(k) is not None}
        emotion = self.dialect(model).beside(passages[0].direction)
        if emotion: config['emotion'] = emotion
        body = {'model_id': model, 'transcript': self.text(passages, model), 'voice': voice, 'language': (self.settings.get('language') or 'en').split('-')[0], 'add_timestamps': True,
                'output_format': {'container': 'raw', 'encoding': 'pcm_s16le', 'sample_rate': 44100}}
        if config: body['generation_config'] = config
        raw, _ = web.request(BASE + '/tts/sse', body, self.head()); sound, words = b'', []
        for e in web.events(raw):
            if e.get('type') == 'chunk': sound += base64.b64decode(e.get('data') or '')
            elif e.get('type') == 'timestamps': t = e['word_timestamps']; words += list(zip(t['words'], t['start'], t['end']))
            elif e.get('type') == 'error': raise web.ServiceError(e.get('status_code', 0), 'Cartesia: ' + str(e.get('error') or e.get('message')))
        if not sound: raise web.ServiceError(0, 'Cartesia sent no sound')
        return Take(wav.from_bytes(sound), 44100, [w for w in words if re.search(r'\w', w[0])] or None, self.price(model, len(body['transcript']), 0))

    def voices(self, search='', model=''):
        r = web.get_json(f'{BASE}/voices?limit=100' + (f'&q={web.quote(search)}' if search else ''), self.head())
        return [(v['id'], ', '.join(x for x in ('your own' if v.get('is_owner') else '', v.get('name'), v.get('language')) if x)) for v in (r.get('data', r) if isinstance(r, dict) else r)]

    def models(self): return [('sonic-3.6', 'the newest stable version'), ('sonic-3.6-2026-08-27', 'a fixed version that never changes')]

    def clone(self, sample, name, transcript='', language='en', consent=None):
        p = Path(sample); body, kind = web.form({'name': name, 'language': language.split('-')[0]}, {'clip': (p.name, p.read_bytes(), 'audio/mpeg' if p.suffix == '.mp3' else 'audio/wav')})
        return web.post_json(BASE + '/voices/clone', body, {**self.head(), 'Content-Type': kind})['id']
