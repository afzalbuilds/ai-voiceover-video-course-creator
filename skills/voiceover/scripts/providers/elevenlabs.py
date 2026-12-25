"""ElevenLabs. Docs: https://elevenlabs.io/docs/api-reference/text-to-speech/convert-with-timestamps"""
from __future__ import annotations

import base64
import re
from pathlib import Path

import wav
import web
from dialects import ElevenLabs, ElevenLabsOld

from . import Provider, Take, words_from_letters

BASE = 'https://api.elevenlabs.io'


class Service(Provider):
    name = 'elevenlabs'
    keys = ('ELEVENLABS_API_KEY', 'XI_API_KEY')
    default_model = 'eleven_v4'
    at_once = 2                                 # the free plan allows two requests at a time
    longest = 5000
    clones = True
    signup = 'https://elevenlabs.io/app/settings/api-keys'
    context = True

    def dialect(self, model): return ElevenLabs() if re.search(r'_v[34]', model) else ElevenLabsOld()
    def head(self): return {'xi-api-key': self.key}
    def price(self, model, letters, seconds): return letters * (.00004 if re.search(r'turbo|flash', model) else .00008)

    def speak(self, passages, voice, model, before='', after=''):
        body = {'text': self.text(passages, model), 'model_id': model}
        settings = {k: self.number(n) for k, n in (('stability', 'stability'), ('similarity_boost', 'similarity'), ('clone_strength', 'clone_strength')) if self.number(n) is not None}
        if not re.search(r'_v[34]', model):     # v3 and v4 ignore these two
            settings.update({k: self.number(n) for k, n in (('speed', 'speed'), ('style', 'exaggeration')) if self.number(n) is not None})
        if settings: body['voice_settings'] = settings
        if self.number('seed') is not None: body['seed'] = int(self.number('seed'))
        if self.settings.get('language') and 'multilingual_v2' not in model: body['language_code'] = self.settings['language'].split('-')[0]
        if self.context:                        # the neighbours of this piece, so that the melody fits
            if before: body['previous_text'] = before[-500:]
            if after: body['next_text'] = after[:500]
        form = self.settings.get('output_format') or 'mp3_44100_128'
        try:
            r = web.post_json(f'{BASE}/v1/text-to-speech/{voice}/with-timestamps?output_format={form}', body, self.head())
        except web.ServiceError as e:
            if e.status in (400, 422) and self.context and re.search(r'previous_text|next_text', e.message):
                self.context = False            # not every model takes the neighbours
                return self.speak(passages, voice, model)
            raise
        samples, rate = wav.decode(base64.b64decode(r['audio_base64']), 'pcm' if form.startswith('pcm') else '', int(form.split('_')[1]))
        a = r.get('alignment') or {}
        letters = list(zip(a.get('characters', []), a.get('character_start_times_seconds', []), a.get('character_end_times_seconds', [])))
        return Take(samples, rate, words_from_letters(letters) or None, self.price(model, len(body['text']), 0))

    def voices(self, search='', model=''):
        r = web.get_json(f'{BASE}/v2/voices?page_size=100' + (f'&search={web.quote(search)}' if search else ''), self.head())
        return [(v['voice_id'], ', '.join(x for x in [v.get('name'), v.get('category'), *(v.get('labels') or {}).values()] if x)) for v in r.get('voices', [])]

    def models(self): return [(m['model_id'], m.get('name', '')) for m in web.get_json(BASE + '/v1/models', self.head()) if m.get('can_do_text_to_speech')]

    def clone(self, sample, name, transcript='', language='en', consent=None):
        p = Path(sample)
        body, kind = web.form({'name': name, 'remove_background_noise': 'false'}, {'files': (p.name, p.read_bytes(), 'audio/mpeg' if p.suffix == '.mp3' else 'audio/wav')})
        r = web.post_json(BASE + '/v1/voices/add', body, {**self.head(), 'Content-Type': kind})
        return r['voice_id'] + (' (ElevenLabs still asks you to verify it on the website)' if r.get('requires_verification') else '')
