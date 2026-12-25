"""MiniMax Speech. Docs: https://platform.minimax.io/docs/api-reference/speech-t2a-http"""
from __future__ import annotations

import re
import time
from pathlib import Path

import wav
import web
from dialects import MiniMax

from . import Provider, Take

BASE = 'https://api.minimax.io/v1'


class Service(Provider):
    name = 'minimax'
    keys = ('MINIMAX_API_KEY',)
    default_model = 'speech-2.8-hd'
    default_voice = 'English_expressive_narrator'
    at_once = 3
    longest = 3000
    clones = True
    signup = 'https://platform.minimax.io/user-center/basic-information/interface-key'

    def dialect(self, model): return MiniMax()
    def head(self): return {'Authorization': 'Bearer ' + self.key}
    def price(self, model, letters, seconds): return letters * (60e-6 if 'turbo' in model else 100e-6)

    @staticmethod
    def good(r):                                # errors arrive with HTTP status 200
        b = r.get('base_resp') or {}
        if b.get('status_code', 0) != 0: raise web.ServiceError(b['status_code'], 'MiniMax: ' + str(b.get('status_msg')))
        return r

    def speak(self, passages, voice, model, before='', after=''):
        setting = {'voice_id': voice, 'speed': self.number('speed', 1.0), 'vol': 1, 'pitch': 0}
        emotion = self.dialect(model).beside(passages[0].direction)
        if emotion: setting['emotion'] = emotion
        body = {'model': model, 'text': self.text(passages, model), 'stream': False, 'voice_setting': setting, 'audio_setting': {'format': 'wav', 'sample_rate': 44100, 'channel': 1},
                'subtitle_enable': True, 'subtitle_type': 'word'}
        r = self.good(web.post_json(BASE + '/t2a_v2', body, self.head())); d = r['data']
        samples, rate = wav.decode(bytes.fromhex(d['audio'])); words = None
        if d.get('subtitle_file'):
            try: words = [(re.sub(r'<#[^#]*#>|\([^)]*\)', '', w['word']).strip(), w['time_begin'] / 1000, w['time_end'] / 1000) for part in web.get_json(d['subtitle_file']) for w in part.get('timestamped_words') or []]
            except (web.ServiceError, KeyError, TypeError, ValueError): words = None
        return Take(samples, rate, [w for w in words or [] if re.search(r'\w', w[0])] or None, self.price(model, (r.get('extra_info') or {}).get('usage_characters') or len(body['text']), 0))

    def voices(self, search='', model=''):
        r = self.good(web.post_json(BASE + '/get_voice', {'voice_type': 'all'}, self.head()))
        rows = [(v['voice_id'], ('your own: ' if k == 'voice_cloning' else '') + (v.get('voice_name') or '')) for k in ('voice_cloning', 'voice_generation', 'system_voice') for v in r.get(k) or []]
        return [x for x in rows if search.lower() in ' '.join(x).lower()]

    def models(self): return [('speech-2.8-hd', '$100 per 1M letters'), ('speech-2.8-turbo', '$60 per 1M letters')]

    def clone(self, sample, name, transcript='', language='en', consent=None):
        p = Path(sample); body, kind = web.form({'purpose': 'voice_clone'}, {'file': (p.name, p.read_bytes(), 'audio/mpeg' if p.suffix == '.mp3' else 'audio/wav')})
        file = self.good(web.post_json(BASE + '/files/upload', body, {**self.head(), 'Content-Type': kind}))['file']['file_id']
        voice = re.sub(r'[^A-Za-z0-9]+', '-', 'voice-' + name).strip('-') + '-' + str(int(time.time()))
        self.good(web.post_json(BASE + '/voice_clone', {'file_id': file, 'voice_id': voice}, self.head()))
        return voice + ' (use it within 7 days, or MiniMax deletes it)'
