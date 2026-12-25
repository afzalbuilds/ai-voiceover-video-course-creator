"""HeyGen Voice. Docs: https://developers.heygen.com/docs/voices/heygen-voice-speech"""
from __future__ import annotations

import base64
import time
import uuid
from pathlib import Path

import wav
import web
from dialects import HeyGen

from . import Provider, Take, words_from_letters

BASE = 'https://api.heygen.com/v3/models/audio'


class Service(Provider):
    name = 'heygen'
    keys = ('HEYGEN_API_KEY',)
    default_model = 'heygen-voice-1'
    at_once = 3
    longest = 5000
    clones = True
    signup = 'https://platform.heygen.com/api-keys'

    def dialect(self, model): return HeyGen()
    def head(self): return {'X-Api-Key': self.key}
    def price(self, model, letters, seconds): return 0.0 if model.endswith('free') else letters * (4e-6 if 'turbo' in model else 15e-6)

    def speak(self, passages, voice, model, before='', after=''):
        body = {'model': model, 'voice_id': voice, 'text': self.text(passages, model), 'language': (self.settings.get('language') or 'en').split('-')[0], 'with_timestamps': True}
        if self.number('expressiveness') is not None: body['expressiveness_boost'] = self.number('expressiveness')
        r = web.post_json(BASE + '/tts', body, self.head()); r = r.get('data') or r
        samples, rate = wav.decode(web.request(r['audio_url'])[0])              # the link expires, so the file is fetched at once
        letters = [(c['text'], c['start_time'], c['end_time']) for c in r.get('original_characters') or []]
        return Take(samples, rate, words_from_letters(letters) or None, self.price(model, len(body['text']), 0))

    def voices(self, search='', model=''):
        out = []
        for kind in ('private', 'public'):
            r = web.get_json(f'{BASE}/voices?type={kind}&limit=50' + (f'&query={web.quote(search)}' if search and kind == 'public' else ''), self.head()); r = r.get('data', r); r = r.get('voices', []) if isinstance(r, dict) else r
            out += [(v.get('voice_id') or v.get('id'), ('your own: ' if kind == 'private' else '') + (v.get('name') or '')) for v in r]
        return out

    def models(self): return [('heygen-voice-1', 'best quality'), ('heygen-voice-1-turbo', 'cheaper'), ('heygen-voice-1-turbo-free', '3 free tries')]

    def clone(self, sample, name, transcript='', language='en', consent=None):
        p = Path(sample); kind = 'audio/mpeg' if p.suffix == '.mp3' else 'audio/wav'
        body = {'mode': 'instant', 'name': name, 'language': language.split('-')[0], 'audio': [{'type': 'base64', 'media_type': kind, 'data': base64.b64encode(p.read_bytes()).decode()}]}
        r = web.post_json(BASE + '/voices', body, {**self.head(), 'Idempotency-Key': str(uuid.uuid4())}); voice = (r.get('data') or r)['voice_id']
        for _ in range(60):
            r = web.get_json(f'{BASE}/voices/{voice}', self.head()); state = (r.get('data') or r).get('status', '')
            if state == 'ACTIVE': return voice
            if state in ('FAILED', 'REJECTED'): raise SystemExit(f'HeyGen could not make the voice: {state}')
            time.sleep(3)
        return voice + ' (not ready yet: wait until its status is ACTIVE)'
