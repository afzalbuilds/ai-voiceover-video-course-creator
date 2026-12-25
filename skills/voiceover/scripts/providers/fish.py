"""Fish Audio. Docs: https://docs.fish.audio/api-reference/endpoint/openapi-v1/text-to-speech-stream-with-timestamps"""
from __future__ import annotations

import base64
import re
from pathlib import Path

import wav
import web
from dialects import Fish

from . import Provider, Take

BASE = 'https://api.fish.audio'
PRICES = {'s3-pro': 15e-6, 's3-pro-free': 0.0, 'drama-3': 50e-6}       # dollars for each byte of text


class Service(Provider):
    name = 'fish'
    keys = ('FISH_API_KEY', 'FISH_AUDIO_API_KEY')
    default_model = 's3-pro'
    at_once = 4
    longest = 2000
    clones = True
    signup = 'https://fish.audio/app/api-keys/'

    def dialect(self, model): return Fish()
    def head(self): return {'Authorization': 'Bearer ' + self.key}
    def price(self, model, letters, seconds): return letters * PRICES.get(model, 15e-6)
    def size(self, text, model): return len(text.encode())                    # it bills bytes: an Arabic letter has two, a Chinese sign three

    def speak(self, passages, voice, model, before='', after=''):
        if model not in PRICES: raise SystemExit(f'Fish Audio would bill an unknown model name as s3-pro. Use one of: {", ".join(PRICES)}')
        body = {'text': self.text(passages, model), 'format': 'pcm', 'sample_rate': 44100, 'latency': 'normal'}
        if voice: body['reference_id'] = voice
        if self.number('temperature') is not None: body['temperature'] = self.number('temperature')
        if self.number('speed') is not None: body['prosody'] = {'speed': self.number('speed')}
        raw, _ = web.request(BASE + '/v1/tts/stream/with-timestamp', body, {**self.head(), 'model': model, 'Accept': 'text/event-stream'})
        sound, latest = b'', {}
        for e in web.events(raw):
            sound += base64.b64decode(e.get('audio_base64') or '')
            if e.get('alignment'): latest[e.get('chunk_seq', 0)] = (e.get('chunk_audio_offset_sec') or 0, e['alignment'].get('segments') or [])
        if not sound: raise web.ServiceError(0, 'Fish Audio sent no sound')
        words = [(s['text'].strip(), s['start'] + at, s['end'] + at) for _, (at, parts) in sorted(latest.items()) for s in parts if re.search(r'\w', s.get('text', ''))]
        if any(' ' in w[0] for w in words): words = None         # whole phrases instead of words: let the recognizer do it
        return Take(wav.from_bytes(sound), 44100, words or None, self.price(model, self.size(body['text'], model), 0))

    def voices(self, search='', model=''):
        out = []
        for own in ('true', 'false'):
            r = web.get_json(f'{BASE}/model?page_size=30&self={own}' + (f'&title={web.quote(search)}' if search else ''), self.head())
            out += [(v['_id'], ('your own: ' if own == 'true' else '') + v.get('title', '')) for v in r.get('items', [])]
        return out

    def models(self): return [('s3-pro', 'steady narration, $15 per 1M bytes'), ('s3-pro-free', 'the same model for tests'), ('drama-3', 'acting, $50 per 1M bytes')]

    def clone(self, sample, name, transcript='', language='en', consent=None):
        p = Path(sample); fields = {'type': 'tts', 'title': name, 'visibility': 'private', 'train_mode': 'fast'}
        if transcript: fields['texts'] = transcript
        body, kind = web.form(fields, {'voices': (p.name, p.read_bytes(), 'audio/mpeg' if p.suffix == '.mp3' else 'audio/wav')})
        return web.post_json(BASE + '/model', body, {**self.head(), 'Content-Type': kind})['_id']
