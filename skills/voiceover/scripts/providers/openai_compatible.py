"""Any server that copies OpenAI's address /v1/audio/speech: Kokoro-FastAPI, mlx-audio, Chatterbox servers and others.
Set the address with --base-url or TTS_BASE_URL. A key is optional: TTS_API_KEY."""
from __future__ import annotations

import os
from urllib.parse import urlsplit

import keys as store
import wav
import web
from dialects import Dialect, Instructions

from . import Provider, Take


class Service(Provider):
    name = 'openai-compatible'
    default_model = 'kokoro'
    default_voice = 'af_heart'
    at_once = 1                             # a local model works on one piece at a time
    longest = 1500
    tested = 'against a test server with the documented form'
    signup = 'your own server, for example http://localhost:8880/v1'

    @property
    def base(self):
        b = self.settings.get('base_url') or os.environ.get('TTS_BASE_URL', '')
        if not b: raise SystemExit('Say where the server is: --base-url http://localhost:8880/v1')
        if urlsplit(b).scheme not in ('http', 'https'): raise SystemExit(f'The address of the server starts with http:// or https://, not "{b.split("/")[0][:40]}"')
        if '@' in urlsplit(b).netloc: raise SystemExit('The address of the server holds a user name or a password. Write only the address, and put the key into TTS_API_KEY')
        return b.rstrip('/')

    def head(self):
        k = store.checked(store.find(self.name, ('TTS_API_KEY',)), self.name); return {'Authorization': 'Bearer ' + k} if k else {}

    def dialect(self, model): return Instructions() if self.settings.get('instructions', '').lower() in ('yes', 'true', '1') else Dialect()
    def has_key(self): return bool(self.settings.get('base_url') or os.environ.get('TTS_BASE_URL'))
    def price(self, model, letters, seconds): return 0.0 if web.local(self.base) else None

    def speak(self, passages, voice, model, before='', after=''):
        body = {'model': model, 'input': self.text(passages, model), 'voice': voice, 'response_format': 'wav', 'speed': self.number('speed', 1.0)}
        if self.dialect(model).field and passages[0].direction: body['instructions'] = passages[0].direction
        raw, _ = web.request(self.base + '/audio/speech', body, self.head(), timeout=600)
        return Take(*wav.decode(raw), None, self.price(model, len(body['input']), 0))

    def voices(self, search='', model=''):
        r = web.get_json(self.base + '/audio/voices', self.head()); v = r.get('voices', r.get('data', r)) if isinstance(r, dict) else r
        rows = [(x if isinstance(x, str) else x.get('id') or x.get('name'), '') for x in v]
        return [r for r in rows if search.lower() in r[0].lower()]

    def models(self): return [(m['id'], '') for m in web.get_json(self.base + '/models', self.head()).get('data', [])]
