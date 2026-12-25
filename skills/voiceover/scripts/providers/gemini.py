"""Google Gemini text to speech. Live-tested 2026-12-25.
Docs: https://aistudio.google.com/docs/speech-generation  https://aistudio.google.com/docs/voice-replication"""
from __future__ import annotations

import base64
import datetime
import json
import time

import wav
import web
from dialects import Gemini
from script import plain

from . import Provider, Take

BASE = 'https://generativelanguage.googleapis.com/v1beta/'
VOICES = {'Zephyr': 'bright', 'Puck': 'upbeat', 'Charon': 'informative', 'Kore': 'firm', 'Fenrir': 'excitable', 'Leda': 'youthful', 'Orus': 'firm', 'Aoede': 'breezy', 'Callirrhoe': 'easy-going',
          'Autonoe': 'bright', 'Enceladus': 'breathy', 'Iapetus': 'clear', 'Umbriel': 'easy-going', 'Algieba': 'smooth', 'Despina': 'smooth', 'Erinome': 'clear', 'Algenib': 'gravelly',
          'Rasalgethi': 'informative', 'Laomedeia': 'upbeat', 'Achernar': 'soft', 'Alnilam': 'firm', 'Schedar': 'even', 'Gacrux': 'mature', 'Pulcherrima': 'forward', 'Achird': 'friendly',
          'Zubenelgenubi': 'casual', 'Vindemiatrix': 'gentle', 'Sadachbia': 'lively', 'Sadaltager': 'knowledgeable', 'Sulafat': 'warm'}


class Service(Provider):
    name = 'gemini'
    keys = ('GEMINI_API_KEY', 'GOOGLE_API_KEY')
    default_model = 'gemini-3.8-flash-tts'
    default_voice = 'Charon'
    at_once = 4
    longest = 6000
    tested = 'live'
    clones = True
    signup = 'https://aistudio.google.com/apikey'
    batches = True

    def dialect(self, model): return Gemini()
    def head(self): return {'x-goog-api-key': self.key}
    def lines(self, passages): d = Gemini(); return [(plain(p.items, d.stress, d.sound), p.direction) for p in passages]

    def rates(self, model):                 # dollars per token (input, sound). They double on 1 January 2027
        out = 6e-6 if 'lite' in model else 9e-6
        return (1e-6, out * 2) if datetime.date.today() >= datetime.date(2027, 1, 1) else (.5e-6, out)

    def price(self, model, letters, seconds): a, b = self.rates(model); return letters / 4 * a + seconds * 25 * b

    def speak(self, passages, voice, model, before='', after=''):
        content = [{'type': 'text', 'text': t, **({'annotations': [{'type': 'speech_metadata', 'style': s}]} if s else {})} for t, s in self.lines(passages)]
        body = {'model': model, 'input': [{'type': 'user_input', 'content': content}], 'response_format': {'type': 'audio', 'mime_type': 'audio/l16', 'sample_rate': 24000},
                'generation_config': {'speech_config': [{'voice': voice}]}}
        for _ in range(3):                  # now and then an answer holds no sound
            r = web.post_json(BASE + 'interactions', body, self.head())
            parts = [c for s in r.get('steps', []) if s.get('type') == 'model_output' for c in s.get('content', []) if c.get('type') == 'audio']
            if parts: break
        else: raise web.ServiceError(0, 'Gemini answered without sound: ' + json.dumps(r)[:200])
        samples = wav.from_bytes(b''.join(self.sound(base64.b64decode(c['data'])) for c in parts)); use = r.get('usage') or {}; a, b = self.rates(model)
        return Take(samples, 24000, None, use.get('total_input_tokens', 0) * a + use.get('total_output_tokens', 0) * b)

    @staticmethod
    def sound(d): return wav.chunks(d)[3] if d[:4] == b'RIFF' else d

    def voices(self, search='', model=''):
        rows = [(k, v) for k, v in VOICES.items()]
        if self.has_key():
            r = web.get_json(BASE + 'voices', self.head())
            rows = [(v.get('id') or v.get('name', '').split('/')[-1], 'your own: ' + (v.get('display_name') or '')) for v in r.get('voices', []) if v.get('type') in ('replicated', 'prompted')] + rows
        return [r for r in rows if search.lower() in ' '.join(r).lower()]

    def models(self): return [('gemini-3.8-flash-tts', 'narration and acting, 130+ languages'), ('gemini-3.8-flash-lite-tts', 'simpler, cheaper')]

    def clone(self, sample, name, transcript='', language='en', consent=None):
        if not consent: raise SystemExit('Gemini needs a second recording in which the same person reads the consent sentence. "voice.py consent" prints it.')

        def clip(path): return {'mime_type': 'audio/wav', 'data': base64.b64encode(sample_bytes(path)).decode()}
        r = web.post_json(BASE + 'voices', {'store': True, 'voice': {'model': self.default_model, 'type': 'replicated', 'display_name': name, 'replicated': {'source_audio': clip(sample), 'consent_audio': clip(consent)}}}, self.head())
        return r.get('id') or r.get('name', '').split('/')[-1]

    # Batch: half the price, no daily limit. Google promises an answer within 24 hours.
    def order(self, jobs: dict, voice, model) -> str:
        """jobs: {key: passages}. Returns the name of the order."""
        ask = [{'request': {'contents': [{'role': 'user', 'parts': [{'text': t, **({'speechMetadata': {'style': s}} if s else {})} for t, s in self.lines(p)]}],
                            'generationConfig': {'responseModalities': ['AUDIO'], 'speechConfig': {'voiceConfig': {'voice': voice}}}}, 'metadata': {'key': k}} for k, p in jobs.items()]
        return web.post_json(f'{BASE}models/{model}:batchGenerateContent', {'batch': {'displayName': 'narration', 'inputConfig': {'requests': {'requests': ask}}}}, self.head())['name']

    def collect(self, order: str, model):
        """(state, {key: Take or error text}). The state is PENDING, RUNNING, SUCCEEDED, FAILED, CANCELLED or EXPIRED."""
        r = web.get_json(BASE + order, self.head()); state = (r.get('metadata', {}).get('state') or r.get('state') or '?').replace('BATCH_STATE_', '').replace('JOB_STATE_', '')
        q = r.get('response') or r.get('metadata', {}).get('output') or {}; q = q.get('inlinedResponses', {}); q = q.get('inlinedResponses', []) if isinstance(q, dict) else q
        a, b = self.rates(model); out = {}
        for x in q:
            answer = x.get('response') or {}; use = answer.get('usageMetadata', {})
            raw = b''.join(self.sound(base64.b64decode(p['inlineData']['data'])) for c in answer.get('candidates', []) for p in c.get('content', {}).get('parts', []) if 'inlineData' in p)
            out[x.get('metadata', {}).get('key')] = Take(wav.from_bytes(raw), 24000, None, (use.get('promptTokenCount', 0) * a + use.get('candidatesTokenCount', 0) * b) / 2) if raw else str(x.get('error') or 'no sound in the answer')[:200]
        return state, out

    def wait(self, order, model, say=print, every=30):
        shown = ''
        while True:
            state, out = self.collect(order, model)
            if state != shown: say(f'order {order.split("/")[-1][:12]}: {state.lower()}'); shown = state
            if state in ('SUCCEEDED', 'FAILED', 'CANCELLED', 'EXPIRED'): return state, out
            time.sleep(every)


def sample_bytes(path) -> bytes:
    a, r = wav.read(path); a = wav.resample(a, r, 24000); raw = wav.to_bytes(a)
    import tempfile, pathlib
    with tempfile.TemporaryDirectory() as d: f = pathlib.Path(d) / 's.wav'; wav.write(f, a, 24000); return f.read_bytes()
