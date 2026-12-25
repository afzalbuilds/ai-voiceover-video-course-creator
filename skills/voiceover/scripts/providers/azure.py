"""Microsoft Azure Speech with HD voices. Needs AZURE_SPEECH_KEY and AZURE_SPEECH_REGION (for example eastus).
Docs: https://learn.microsoft.com/en-us/azure/ai-services/speech-service/high-definition-voices"""
from __future__ import annotations

import os
import re
from xml.sax.saxutils import escape

import wav
import web
from dialects import Azure
from script import HAN

from . import Provider, Take


class Service(Provider):
    name = 'azure'
    keys = ('AZURE_SPEECH_KEY', 'SPEECH_KEY')
    default_model = 'DragonHDV3Neural'
    default_voice = 'en-US-Ava'
    at_once = 3
    longest = 3000
    signup = 'https://portal.azure.com (create a Speech resource)'

    def dialect(self, model): return Azure()

    @property
    def region(self):
        r = self.settings.get('region') or os.environ.get('AZURE_SPEECH_REGION') or os.environ.get('SPEECH_REGION')
        if not r: raise SystemExit('Say which region your Azure Speech resource has: AZURE_SPEECH_REGION=eastus')
        if not re.fullmatch(r'[a-z0-9-]+', r): raise SystemExit(f'"{r[:40]}" is no Azure region. It is one word such as eastus or westeurope')        # it becomes a part of the address
        return r

    def head(self): return {'Ocp-Apim-Subscription-Key': self.key}
    def price(self, model, letters, seconds): return letters * (22e-6 if 'HD' in model else 15e-6)
    def size(self, text, model): return len(text) + len(re.findall('[' + HAN + ']', text))          # a Chinese sign counts twice

    def ssml(self, passages, voice, model):
        name = voice if ':' in voice or voice.endswith('Neural') else f'{voice}:{model}'; lang = '-'.join(name.split('-')[:2])
        text = re.sub('\x02(\\d+)\x03', r'<break time="\1ms"/>', escape(self.text(passages, model)))
        style = self.dialect(model).beside(passages[0].direction)
        if style: text = f'<mstts:express-as style="{style}">{text}</mstts:express-as>'
        if self.number('speed') is not None: text = f'<prosody rate="{(self.number("speed") - 1) * 100:+.0f}%">{text}</prosody>'
        return f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="{lang}"><voice name="{escape(name)}">{text}</voice></speak>'

    def speak(self, passages, voice, model, before='', after=''):
        body = self.ssml(passages, voice, model)
        raw, _ = web.request(f'https://{self.region}.tts.speech.microsoft.com/cognitiveservices/v1', body.encode(), {**self.head(), 'Content-Type': 'application/ssml+xml', 'X-Microsoft-OutputFormat': 'riff-48khz-16bit-mono-pcm'})
        return Take(*wav.decode(raw), None, self.price(model, self.size(self.text(passages, model), model), 0))

    def voices(self, search='', model=''):
        r = web.get_json(f'https://{self.region}.tts.speech.microsoft.com/cognitiveservices/voices/list', self.head())
        rows = [(v['ShortName'], ', '.join([v.get('Gender', ''), v.get('LocaleName', ''), *(v.get('StyleList') or [])[:6]])) for v in r]
        return [x for x in rows if search.lower() in ' '.join(x).lower()]

    def models(self): return [('DragonHDV3Neural', 'HD voices, $22 per 1M letters'), ('Neural', 'neural voices, $15 per 1M letters')]
