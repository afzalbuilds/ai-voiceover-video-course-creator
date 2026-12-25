"""Inworld TTS. Docs: https://docs.inworld.ai/api-reference/ttsAPI/texttospeech/synthesize-speech"""
from __future__ import annotations

import base64
from pathlib import Path

import wav
import web
from dialects import Dialect, Inworld

from . import Provider, Take

BASE = 'https://api.inworld.ai'


class Flash(Inworld):
    """The flash model ignores directions and performs only the sounds."""
    several, reset = False, ''
    def direction(self, d): return ''


class Service(Provider):
    name = 'inworld'
    keys = ('INWORLD_API_KEY',)
    default_model = 'inworld-tts-2'
    default_voice = 'Dennis'
    at_once = 4
    longest = 1900
    clones = True
    signup = 'https://platform.inworld.ai/api-keys'

    def dialect(self, model) -> Dialect: return Flash() if 'flash' in model else Inworld()
    def head(self): return {'Authorization': 'Basic ' + self.key}
    def price(self, model, letters, seconds): return letters * (15e-6 if 'flash' in model else 20e-6)

    def speak(self, passages, voice, model, before='', after=''):
        audio = {'audioEncoding': 'WAV', 'sampleRateHertz': 48000}
        if self.number('speed') is not None: audio['speakingRate'] = self.number('speed')
        body = {'text': self.text(passages, model), 'voiceId': voice, 'modelId': model, 'audioConfig': audio, 'timestampType': 'WORD'}
        r = web.post_json(BASE + '/tts/v1/voice', body, self.head()); samples, rate = wav.decode(base64.b64decode(r['audioContent']))
        a = (r.get('timestampInfo') or {}).get('wordAlignment') or {}
        return Take(samples, rate, list(zip(a.get('words', []), a.get('wordStartTimeSeconds', []), a.get('wordEndTimeSeconds', []))) or None, self.price(model, len(body['text']), 0))

    def voices(self, search='', model=''):
        r = web.get_json(BASE + '/voices/v1/voices', self.head())
        rows = [(v.get('voiceId') or v.get('name'), ', '.join(x for x in (v.get('displayName'), v.get('langCode'), v.get('description')) if x)) for v in r.get('voices', [])]
        return [x for x in rows if search.lower() in ' '.join(x).lower()]

    def models(self): return [('inworld-tts-2', 'follows free directions, $20 per 1M letters'), ('inworld-tts-2-flash', 'faster, no directions, $15 per 1M letters')]

    def clone(self, sample, name, transcript='', language='en', consent=None):
        clip = {'audioData': base64.b64encode(Path(sample).read_bytes()).decode(), **({'transcription': transcript} if transcript else {})}
        r = web.post_json(BASE + '/voices/v1/voices:clone', {'displayName': name, 'languageCode': language, 'voiceSamples': [clip], 'audioProcessingConfig': {'removeBackgroundNoise': False}}, self.head())
        return r['voice']['voiceId']
