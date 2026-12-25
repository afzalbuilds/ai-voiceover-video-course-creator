"""OpenRouter: more than 50 voice models behind one key. Live-tested 2026-12-25.
Docs: https://openrouter.ai/docs/guides/overview/multimodal/tts"""
from __future__ import annotations

import base64
import json
import re

import dialects
import wav
import web

from . import Provider, Take

BASE = 'https://openrouter.ai/api/v1'
FAMILIES = [(r'^elevenlabs/.*v[34]', dialects.ElevenLabs), (r'^elevenlabs/', dialects.ElevenLabsOld), (r'^fish-audio/', dialects.Fish), (r'^heygen/', dialects.HeyGen),
            (r'^inworld/inworld-tts-2-flash', dialects.ElevenLabsOld), (r'^inworld/', dialects.Inworld), (r'^minimax/', dialects.MiniMax), (r'^mistralai/voxtral-mini-tts-3', dialects.Voxtral),
            (r'^x-ai/', dialects.Grok), (r'^resembleai/chatterbox-turbo', dialects.Chatterbox)]


class OneStyle(dialects.Gemini):
    """Gemini through OpenRouter: the direction fills one field, so each direction is a request of its own."""
    several = False


class Service(Provider):
    name = 'openrouter'
    keys = ('OPENROUTER_API_KEY',)
    default_model = 'google/gemini-3.8-flash-tts'
    default_voice = 'Charon'
    at_once = 6
    longest = 3000
    tested = 'live'
    clones = True
    signup = 'https://openrouter.ai/settings/keys'
    _lists: dict = {}

    def head(self): return {'Authorization': 'Bearer ' + self.key}

    def list(self, path):
        if path not in self._lists: self._lists[path] = {m['id']: m for m in web.get_json(BASE + path)['data']}
        return self._lists[path]

    def accepts(self, model) -> dict:
        m = self.list('/audio/speech/models').get(model)
        if not m: raise SystemExit(f'OpenRouter has no voice model "{model}". "voice.py models --provider openrouter" lists them.')
        return next((o.get('supported_parameters') or {} for o in m.get('output_modalities', []) if isinstance(o, dict)), {}) | {'inputs': [i.get('type') for i in m.get('input_modalities', []) if isinstance(i, dict)]}

    def dialect(self, model):
        for pattern, d in FAMILIES:
            if re.search(pattern, model): return d()
        if 'gemini' in model: return OneStyle()
        return dialects.Instructions() if 'instructions' in self.accepts(model) else dialects.Dialect()

    def price(self, model, letters, seconds):
        p = (self.list('/models?output_modalities=speech').get(model) or {}).get('pricing') or {}
        return letters * float(p.get('prompt') or 0) + (seconds * 25 * float(p.get('completion') or 0) if 'gemini' in model else 0)

    def size(self, text, model): return len(text.encode()) if model.startswith('fish-audio/') else len(text)

    def speak(self, passages, voice, model, before='', after=''):
        can, d = self.accepts(model), self.dialect(model)
        forms = (can.get('response_format') or {}).get('values') or ['mp3']
        body = {'model': model, 'input': self.text(passages, model), 'response_format': 'pcm' if 'pcm' in forms and not model.startswith('minimax/') else forms[0]}
        sample = self.settings.get('sample')
        if sample:                                  # clone without storing a voice: the sample travels with the request
            if 'audio' not in can['inputs']: raise SystemExit(f'{model} takes no voice sample. Models that do: fish-audio/s3-pro, heygen/heygen-voice-1, heygen/heygen-voice-1-turbo, qwen/qwen-audio-3.1-tts-next')
            from providers.gemini import sample_bytes
            body['input_references'] = [{'type': 'input_audio', 'input_audio': {'data': 'data:audio/wav;base64,' + base64.b64encode(sample_bytes(sample)).decode()}}]
            if self.settings.get('sample_text'): body['input_references'].append({'type': 'text', 'text': self.settings['sample_text']})
        elif voice: body['voice'] = voice
        if d.field and passages[0].direction: body['instructions'] = passages[0].direction
        if self.number('speed') is not None and 'speed' in can: body['speed'] = self.number('speed')
        times = 'word' in ((can.get('timestamp_granularities') or {}).get('values') or [])
        if times: body['timestamp_granularities'] = ['word']
        for _ in range(3):
            raw, head = web.request(BASE + '/audio/speech', body, self.head())
            kind = head.get('Content-Type', '')
            if len(raw) > 200: break                # now and then an answer is empty
        words = None
        if 'json' in kind:
            r = json.loads(raw); raw, kind = base64.b64decode(r['audio']), r.get('media_type') or ''
            words = [(re.sub(r'<[^>]*>|\[[^\]]*\]', '', w.get('word') or w.get('text') or ''), w['start'], w['end']) for w in r.get('words') or []]
            words = [w for w in words if re.search(r'\w', w[0])]
        rate = int((re.search(r'rate=(\d+)', kind) or [0, 44100 if model.startswith('heygen/') else 24000])[1])
        samples, rate = wav.decode(raw, 'pcm' if 'pcm' in kind or 'l16' in kind.lower() else '', rate)
        return Take(samples, rate, words or None, self.price(model, self.size(body['input'], model), len(samples) / rate))

    def models(self):
        prices, out = self.list('/models?output_modalities=speech'), []
        for i, m in self.list('/audio/speech/models').items():
            p = (prices.get(i) or {}).get('pricing') or {}; can = self.accepts(i); letters = float(p.get('prompt') or 0) * 1e6
            cost = 'free, not for paid work' if i.endswith(':free') else f'${float(p.get("completion") or 0) * 1e6:g} per 1M sound tokens' if 'gemini' in i else f'${letters:g} per 1M letters' if letters else 'price on the website'
            more = [x for x, y in (('takes a voice sample', 'audio' in can['inputs']), ('free directions', 'instructions' in can), ('word times', 'timestamp_granularities' in can)) if y]
            out.append((i, ', '.join([cost, *more])))
        return sorted(out)

    def voices(self, search='', model=''):
        v = (self.accepts(model or self.default_model).get('voice') or {}).get('values') or []
        return [(x, '') for x in v if search.lower() in x.lower()]

    def clone(self, sample, name, transcript='', language='en', consent=None):
        raise SystemExit('OpenRouter stores no voices. Send the sample with every request instead:\n    voice.py speak script.md --provider openrouter --model heygen/heygen-voice-1 --sample sample.wav --sample-text "the exact words of the sample"')
