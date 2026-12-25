"""Tests for the voiceover scripts. No network, no keys, no cost: python3 -m unittest discover -s tests

Every service is played by a stand-in that answers in the documented form and checks the request it gets.
"""
import array
import base64
import http.server
import io
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'skills' / 'voiceover' / 'scripts'))
import dialects
import listen
import providers
import script
import takes
import talk
import timing
import voice
import wav
import web
from words import difference

LINE = '[excited, big smile] Hello *everyone*. [calm] Open port {1883|eighteen eighty-three}. [sigh] Done.'


def tone(seconds=1.2, rate=24000, hz=220): return array.array('h', [int(8000 * math.sin(i * 2 * math.pi * hz / rate)) for i in range(int(seconds * rate))])


def wav_bytes(a=None, rate=24000):
    with tempfile.TemporaryDirectory() as d: f = Path(d) / 'a.wav'; wav.write(f, a if a is not None else tone(), rate); return f.read_bytes()


def passages(text=LINE): return [p for p in script.parse(text).steps[0].parts]


class Script(unittest.TestCase):
    def test_reading(self):
        s = script.parse('---\ntitle: T\nstyle: warm\n---\n## One\n> note\n[happy] First [sigh] *big* one.\nSame paragraph.\n\n[pause 2]\n\nSecond.\n\n```\ncode\n```\n<!-- hidden -->\n## Two\n[pause 1]\nThird {a|b}.')
        self.assertEqual([x.id for x in s.steps], ['1.1', '1.2', '2.1']); self.assertEqual(s.scenes[0].notes, ['note'])
        first = s.steps[0].parts[0]; self.assertEqual(first.direction, 'happy'); self.assertEqual(script.plain(first.items, str.upper, lambda n: f'<{n}>'), 'First <sigh> BIG one. Same paragraph.')
        self.assertEqual(s.steps[0].parts[-1].seconds, 2); self.assertEqual(s.steps[1].parts[0].direction, 'warm'); self.assertEqual(s.steps[2].parts[0].seconds, 1)
        self.assertEqual((s.steps[2].shown, s.steps[2].spoken), ('Third a.', 'Third b.'))

    def test_pronunciation_and_course_file(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); (d / 'course.txt').write_text('# model = none\nprovider = system\nvoice: X\ntitle = Course: one = more\n', encoding='utf-8'); (d / 'pronunciation.txt').write_text('# names\nnginx = engine x\n', encoding='utf-8'); (d / 'l1').mkdir()
            (d / 'l1' / 'script.md').write_text('---\nvoice: Y\n---\nStart nginx, not {nginx|N}.', encoding='utf-8')
            s = script.load(d / 'l1'); self.assertEqual(s.steps[0].spoken, 'Start engine x, not N.'); self.assertEqual(s.steps[0].shown, 'Start nginx, not nginx.'); self.assertEqual((s.meta['provider'], s.meta['voice']), ('system', 'Y')); self.assertEqual(s.title, 'script')

    def test_files_from_other_editors(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'script.md'; text = '---\r\nvoice: Y\r\n---\r\nHello there.\r\n'
            for code in ('utf-8', 'utf-8-sig', 'utf-16'): f.write_bytes(text.encode(code)); s = script.load(f); self.assertEqual((s.meta['voice'], s.steps[0].spoken), ('Y', 'Hello there.'), code)
            f.write_bytes('Grüße'.encode('cp1252'))
            with self.assertRaisesRegex(SystemExit, 'UTF-8'): script.load(f)

    def test_a_scene_without_words_moves_no_numbers(self):
        s = script.parse('## One\nFirst words here.\n\n## Only a picture\n> a photo\n\n## Two\nSecond words here.'); self.assertEqual([x.id for x in s.steps], ['1.1', '2.1']); self.assertEqual([x.title for x in s.scenes], ['One', 'Two'])
        self.assertIn('"Only a picture" has no words', [m for _, level, m in script.advice(s) if level == 'fix'][0])

    def test_advice(self):
        found = ' '.join(x[2] for x in script.advice(script.parse('See https://a.b/c and 10.0.0.1, port 8883, currently a/b_c with -d x.')))
        for x in ('web address', 'IP address', 'long number', 'path or name', 'wrong one day', 'option'): self.assertIn(x, found)


class Dialects(unittest.TestCase):
    def test_no_false_alarms(self):
        text = '## A\n\n' + '\n\n'.join('A brand new file stays where it is, and that is fine.' for _ in range(8)); say = lambda t: ' '.join(x[2] for x in script.advice(script.parse(t)))
        self.assertIn('no line has a direction', say(text)); self.assertNotIn('brand new', say(text)); self.assertEqual(say('---\nprovider: system\n---\n' + text), ''); self.assertIn('the same direction', say(text.replace('A brand', '[calm] A brand')))

    def test_every_service_gets_its_own_form(self):
        p = passages(); say = lambda d: [(dialects.text_of(g, d), s) for g, s in dialects.fit(p, d)]
        self.assertEqual(say(dialects.ElevenLabs())[0][0], '[excited, big smile] Hello EVERYONE. [calm] Open port eighteen eighty-three. [sighs] Done.')
        self.assertEqual(say(dialects.Fish())[0][0], '[excited, big smile] Hello <emphasis>everyone</emphasis>. [calm] Open port eighteen eighty-three. [sigh] Done.')
        self.assertEqual(say(dialects.HeyGen())[0][0], '[excited] Hello everyone. [calm] Open port eighteen eighty-three. [sighs] Done.')
        self.assertEqual(len(say(dialects.MiniMax())), 2); self.assertNotIn('[', ''.join(x for x, _ in say(dialects.Dialect()))); self.assertNotIn('[', say(dialects.ElevenLabsOld())[0][0])
        self.assertEqual(dialects.nearest('a bit worried, tense', dialects.HEYGEN), 'worried'); self.assertEqual(dialects.nearest('plain words', dialects.HEYGEN), '')

    def test_a_changed_direction_is_a_new_order(self):
        """Also for services where the feeling travels beside the text. And not for a voice that cannot act."""
        def key(name, text, **more): p = providers.get(name, more); m = p.default_model; g = dialects.fit(passages(text), p.dialect(m))[0][0]; return takes.Piece(script.parse(text).steps[0], g, None, Path('x'), p, m, 'V').key
        for name in ('elevenlabs', 'gemini', 'fish', 'minimax', 'cartesia', 'azure', 'inworld', 'heygen'): self.assertNotEqual(key(name, '[excited] Hello there.'), key(name, '[sad] Hello there.'), name)
        self.assertEqual(key('minimax', '[excited] Hello there.'), key('minimax', '[thrilled, big smile] Hello there.')); self.assertEqual(key('system', '[excited] Hello there.'), key('system', '[sad] Hello there.'))
        self.assertEqual(key('elevenlabs', 'Hello there.'), key('elevenlabs', 'Hello there.', format='tall'))              # the shape of the picture is no sound setting

    def test_pauses(self):
        parts = passages('One. [pause 1.5] Two. [short pause] Three.')
        self.assertEqual([s for _, s in dialects.fit(parts, dialects.Gemini())], [1.5, None]); self.assertEqual([s for _, s in dialects.fit(parts, dialects.Dialect())], [1.5, .4, None])

    def test_long_text_is_cut_at_a_sentence(self):
        p = passages('This is a sentence. ' * 40); parts = takes.split_long(p, 300, dialects.Dialect()); self.assertGreater(len(parts), 2)
        for x in parts: self.assertLessEqual(len(dialects.text_of(x, dialects.Dialect())), 300); self.assertTrue(dialects.text_of(x, dialects.Dialect()).endswith('.'))


class Sound(unittest.TestCase):
    def test_only_the_sound_of_a_wav_is_read(self):
        raw = wav_bytes(); a, rate = wav.decode(raw + b'C2PA' + (4000).to_bytes(4, 'little') + os.urandom(4000)); self.assertEqual((len(a), rate), (28800, 24000))

    def test_trim_level_and_gaps(self):
        quiet = array.array('h', [0] * 24000); a, cut = wav.trim(quiet + tone() + quiet + tone() + quiet, 24000); self.assertAlmostEqual(cut, .96, 1); self.assertAlmostEqual(len(a) / 24000, 1.2 * 2 + 1 + .16, 1)
        self.assertEqual(len(wav.gaps(a, 24000)), 1); self.assertAlmostEqual(wav.speech_level(wav.gain(a, -6), 24000), wav.speech_level(a, 24000) - 6, 0)

    def test_word_times(self):
        words = script.parse('Port {1883|eighteen eighty-three} is open today.').steps[0].words
        t = timing.align(words, [('Port', 0, .3), ('1883', .4, 1.2), ('is', 1.3, 1.4), ('opened', 1.5, 1.9), ('today.', 2, 2.4)]); self.assertEqual([x[0] for x in t], ['Port', '1883', 'is', 'open', 'today.']); self.assertAlmostEqual(t[1][1], .4); self.assertAlmostEqual(t[4][1], 2)
        self.assertIsNone(timing.align(words, [('Something', 0, 1), ('else', 1, 2)]))


class ForContributors(unittest.TestCase):
    def test_the_example_in_the_guide_works(self):
        """People copy it, so it has to run."""
        import types
        code = re.search(r'```python\n(.*?)```', (HERE.parent / 'CONTRIBUTING.md').read_text(encoding='utf-8'), re.S).group(1); m = types.ModuleType('providers.example'); m.__package__ = 'providers'; exec(compile(code, 'example', 'exec'), m.__dict__)
        with mock.patch.dict(os.environ, {'EXAMPLE_API_KEY': 'test-key'}), mock.patch.object(web, 'request', lambda url, body, head: (wav.to_bytes(tone()), {})) as _:
            p = m.Service({}); t = p.speak(dialects.fit(passages(), p.dialect('voice-1'))[0][0], 'anna', 'voice-1'); self.assertEqual((len(t.samples), t.rate), (28800, 24000)); self.assertGreater(t.dollars, 0)


class Services(unittest.TestCase):
    """What each adapter sends, and what it makes of the documented answer."""

    def run_one(self, name, answer, text=LINE, model=None, voice_id='V1', settings=None, env=None):
        seen = []

        def fake(url, body=None, headers=None, method=None, **more):
            data = json.loads(body) if isinstance(body, bytes) and body[:1] == b'{' else body; seen.append((url, data, headers or {})); return answer(url, data, headers or {})
        keyname = providers.get(name).keys[:1]
        with mock.patch.dict(os.environ, {**{k: 'test-key' for k in keyname}, **(env or {})}), mock.patch.object(web, 'request', fake):
            p = providers.get(name, settings or {}); m = model or p.default_model; group = dialects.fit(passages(text), p.dialect(m))[0][0]
            return p.speak(group, voice_id, m, 'Before.', 'After.'), seen

    def test_elevenlabs(self):
        letters = list('Hi there.')

        def answer(url, body, head):
            if 'previous_text' in body: raise web.ServiceError(400, "Providing previous_text is not supported with this model")
            return json.dumps({'audio_base64': base64.b64encode(wav_bytes()).decode(), 'alignment': {'characters': letters, 'character_start_times_seconds': [i * .1 for i in range(9)], 'character_end_times_seconds': [i * .1 + .1 for i in range(9)]}}).encode(), {}
        t, seen = self.run_one('elevenlabs', answer, settings={'stability': '0.4', 'speed': '1.1'}); url, body, head = seen[-1]
        self.assertIn('/v1/text-to-speech/V1/with-timestamps', url); self.assertEqual(head['xi-api-key'], 'test-key'); self.assertEqual(body['model_id'], 'eleven_v4'); self.assertTrue(body['text'].startswith('[excited, big smile] Hello EVERYONE.'))
        self.assertEqual(body['voice_settings'], {'stability': .4}); self.assertEqual([w[0] for w in t.words], ['Hi', 'there.']); self.assertEqual(len(seen), 2)

    def test_the_shape_of_the_picture_does_not_reach_elevenlabs(self):
        answer = lambda u, b, h: (json.dumps({'audio_base64': base64.b64encode(wav.to_bytes(tone()) if 'pcm' in u else wav_bytes()).decode()}).encode(), {})
        self.assertIn('output_format=mp3_44100_128', self.run_one('elevenlabs', answer, settings={'format': 'tall'})[1][0][0]); self.assertIn('output_format=pcm_44100', self.run_one('elevenlabs', answer, settings={'output_format': 'pcm_44100'})[1][0][0])

    def test_some_services_count_letters_in_their_own_way(self):
        size = lambda name, text, model='': providers.get(name).size(text, model); self.assertEqual((size('fish', 'سلام'), size('fish', '你好'), size('fish', 'Hi')), (8, 6, 2)); self.assertEqual((size('azure', '你好!'), size('elevenlabs', '你好!')), (5, 3))
        self.assertEqual((size('openrouter', 'سلام', 'fish-audio/s3-pro'), size('openrouter', 'سلام', 'minimax/speech-2.8-hd')), (8, 4))

    def test_gemini(self):
        t, seen = self.run_one('gemini', lambda u, b, h: (json.dumps({'steps': [{'type': 'model_output', 'content': [{'type': 'audio', 'data': base64.b64encode(wav.to_bytes(tone())).decode()}]}], 'usage': {'total_input_tokens': 20, 'total_output_tokens': 1000}}).encode(), {}))
        content = seen[0][1]['input'][0]['content']; self.assertEqual(content[0], {'type': 'text', 'text': 'Hello EVERYONE.', 'annotations': [{'type': 'speech_metadata', 'style': 'excited, big smile'}]}); self.assertEqual(content[1]['text'], 'Open port eighteen eighty-three. <sigh> Done.')
        self.assertEqual((t.rate, len(t.samples)), (24000, 28800)); self.assertGreater(t.dollars, .008)

    def test_gemini_batch(self):
        done = {'metadata': {'state': 'BATCH_STATE_SUCCEEDED'}, 'response': {'inlinedResponses': {'inlinedResponses': [{'metadata': {'key': 'k'}, 'response': {'candidates': [{'content': {'parts': [{'inlineData': {'mimeType': 'audio/wav', 'data': base64.b64encode(wav_bytes()).decode()}}]}}], 'usageMetadata': {'promptTokenCount': 10, 'candidatesTokenCount': 100}}}, {'metadata': {'key': 'bad'}, 'error': {'message': 'no'}}]}}}
        with mock.patch.dict(os.environ, {'GEMINI_API_KEY': 'test-key'}), mock.patch.object(web, 'request', lambda url, body=None, *a, **k: (json.dumps({'name': 'batches/1'} if body else done).encode(), {})):
            p = providers.get('gemini'); self.assertEqual(p.order({'k': passages()}, 'Charon', p.default_model), 'batches/1'); state, out = p.wait('batches/1', p.default_model, say=lambda x: None); self.assertEqual(state, 'SUCCEEDED'); self.assertEqual(len(out['k'].samples), 28800); self.assertIn('no', out['bad'])

    def sse(self, *events): return ''.join(f'event: x\ndata: {json.dumps(e)}\n\n' for e in events).encode(), {}

    def test_fish(self):
        raw = wav.to_bytes(tone(1, 44100)); half = len(raw) // 2; b = lambda x: base64.b64encode(x).decode()
        t, seen = self.run_one('fish', lambda u, d, h: self.sse({'audio_base64': b(raw[:half]), 'content': 'Hi', 'alignment': None, 'chunk_seq': 0, 'chunk_audio_offset_sec': 0}, {'audio_base64': b(raw[half:]), 'content': 'Hi', 'chunk_seq': 0, 'chunk_audio_offset_sec': .5, 'alignment': {'audio_duration': 1, 'segments': [{'text': 'Hi', 'start': 0, 'end': .2}, {'text': 'you', 'start': .2, 'end': .4}]}}))
        url, body, head = seen[0]; self.assertEqual(head['model'], 's3-pro'); self.assertEqual(body['reference_id'], 'V1'); self.assertEqual((len(t.samples), t.rate), (44100, 44100)); self.assertEqual(t.words, [('Hi', .5, .7), ('you', .7, .9)])
        with self.assertRaises(SystemExit): self.run_one('fish', None, model='s3pro')

    def test_minimax(self):
        def answer(url, body, head):
            if url.endswith('/t2a_v2'): return json.dumps({'data': {'audio': wav_bytes().hex(), 'subtitle_file': 'https://x.y/s.json'}, 'base_resp': {'status_code': 0}}).encode(), {}
            return json.dumps([{'text': 'Hi you', 'timestamped_words': [{'word': 'Hi', 'time_begin': 0, 'time_end': 250.5}, {'word': 'you', 'time_begin': 300, 'time_end': 500}]}]).encode(), {}
        t, seen = self.run_one('minimax', answer); body = seen[0][1]; self.assertEqual(body['voice_setting']['emotion'], 'happy'); self.assertEqual(body['text'], 'Hello everyone.'); self.assertEqual(t.words[1], ('you', .3, .5))
        with self.assertRaises(web.ServiceError): self.run_one('minimax', lambda u, b, h: (json.dumps({'base_resp': {'status_code': 1004, 'status_msg': 'login fail'}}).encode(), {}))

    def test_cartesia(self):
        t, seen = self.run_one('cartesia', lambda u, d, h: self.sse({'type': 'chunk', 'data': base64.b64encode(wav.to_bytes(tone(.5, 44100))).decode()}, {'type': 'timestamps', 'word_timestamps': {'words': ['Hello', 'everyone.'], 'start': [0, .2], 'end': [.2, .5]}}, {'type': 'done', 'done': True}))
        url, body, head = seen[0]; self.assertEqual(head['Cartesia-Version'], '2026-08-14'); self.assertEqual(body['generation_config'], {'emotion': 'excited'}); self.assertEqual(body['transcript'], 'Hello everyone.'); self.assertTrue(body['add_timestamps']); self.assertEqual(len(t.words), 2); self.assertEqual(len(t.samples), 22050)

    def test_heygen(self):
        text = '[excited] Hello all.'
        t, seen = self.run_one('heygen', lambda u, d, h: (wav_bytes(), {}) if u.endswith('a.wav') else (json.dumps({'data': {'audio_url': 'https://x.y/a.wav', 'original_characters': [{'text': c, 'start_time': i * .05, 'end_time': i * .05 + .05} for i, c in enumerate(text)]}}).encode(), {}))
        body = seen[0][1]; self.assertTrue(body['text'].startswith('[excited] Hello everyone. [calm]')); self.assertTrue(body['with_timestamps']); self.assertEqual([w[0] for w in t.words], ['Hello', 'all.'])

    def test_inworld(self):
        t, seen = self.run_one('inworld', lambda u, d, h: (json.dumps({'audioContent': base64.b64encode(wav_bytes()).decode(), 'timestampInfo': {'wordAlignment': {'words': ['Hello'], 'wordStartTimeSeconds': [0.1], 'wordEndTimeSeconds': [0.4]}}}).encode(), {}))
        url, body, head = seen[0]; self.assertEqual(head['Authorization'], 'Basic test-key'); self.assertEqual(body['timestampType'], 'WORD'); self.assertIn('[excited, big smile] Hello EVERYONE.', body['text']); self.assertEqual(t.words, [('Hello', .1, .4)])
        body = self.run_one('inworld', lambda u, d, h: (json.dumps({'audioContent': base64.b64encode(wav_bytes()).decode()}).encode(), {}), model='inworld-tts-2-flash')[1][0][1]; self.assertNotIn('excited', body['text'])

    def test_azure(self):
        t, seen = self.run_one('azure', lambda u, d, h: (wav_bytes(), {}), text='[excited] Ham & eggs. [short pause] Good.', voice_id='en-US-Ava', env={'AZURE_SPEECH_REGION': 'eastus'})
        url, body, head = seen[0]; ssml = body.decode(); self.assertIn('eastus.tts.speech', url); self.assertIn('<voice name="en-US-Ava:DragonHDV3Neural"><mstts:express-as style="excited">Ham &amp; eggs. <break time="400ms"/> Good.</mstts:express-as>', ssml)
        import xml.dom.minidom; xml.dom.minidom.parseString(ssml)

    def test_openrouter(self):
        catalog = {'data': [{'id': 'elevenlabs/eleven-v4', 'input_modalities': [{'type': 'text'}], 'output_modalities': [{'type': 'speech', 'supported_parameters': {'response_format': {'values': ['mp3', 'pcm']}, 'timestamp_granularities': {'values': ['word']}}}]},
                            {'id': 'heygen/heygen-voice-1', 'input_modalities': [{'type': 'text'}, {'type': 'audio'}], 'output_modalities': [{'type': 'speech', 'supported_parameters': {'response_format': {'values': ['pcm']}}}]}]}

        def answer(url, body, head):
            if body is None: return json.dumps(catalog if 'speech/models' in url else {'data': [{'id': 'elevenlabs/eleven-v4', 'pricing': {'prompt': '0.00008', 'completion': '0'}}]}).encode(), {}
            if 'timestamp_granularities' in body: return json.dumps({'audio': base64.b64encode(wav.to_bytes(tone(1, 44100))).decode(), 'media_type': 'audio/pcm;rate=44100;channels=1', 'words': [{'word': 'Hello', 'start': 0, 'end': .3}]}).encode(), {'Content-Type': 'application/json'}
            return wav.to_bytes(tone(1, 44100)), {'Content-Type': 'audio/pcm;rate=44100'}
        t, seen = self.run_one('openrouter', answer, model='elevenlabs/eleven-v4'); self.assertEqual(t.rate, 44100); self.assertEqual(t.words, [('Hello', 0, .3)]); sent = next(b for u, b, h in seen if b); self.assertAlmostEqual(t.dollars, len(sent['input']) * .00008)
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 's.wav'; wav.write(f, tone(), 24000); t, seen = self.run_one('openrouter', answer, model='heygen/heygen-voice-1', settings={'sample': str(f), 'sample_text': 'Hi.'}); body = next(b for u, b, h in seen if b)
            self.assertNotIn('voice', body); self.assertEqual([x['type'] for x in body['input_references']], ['input_audio', 'text']); self.assertTrue(body['input'].startswith('[excited] Hello'))
            with self.assertRaises(SystemExit): self.run_one('openrouter', answer, model='elevenlabs/eleven-v4', settings={'sample': str(f)})

    def test_cloning(self):
        want = {'elevenlabs': ({'voice_id': 'N1'}, 'files'), 'fish': ({'_id': 'N1'}, 'voices'), 'cartesia': ({'id': 'N1'}, 'clip'), 'inworld': ({'voice': {'voiceId': 'N1'}}, None), 'gemini': ({'id': 'N1'}, None), 'heygen': ({'data': {'voice_id': 'N1', 'status': 'ACTIVE'}}, None), 'minimax': ({'file': {'file_id': 7}, 'base_resp': {'status_code': 0}}, 'file')}
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 's.wav'; wav.write(f, tone(), 24000)
            for name, (reply, part) in want.items():
                seen = []

                def fake(url, body=None, headers=None, *a, **k): seen.append((url, body, headers)); return json.dumps(reply).encode(), {}
                with mock.patch.dict(os.environ, {providers.get(name).keys[0]: 'test-key'}), mock.patch.object(web, 'request', fake): v = providers.get(name).clone(str(f), 'My voice', 'Hi.', 'en-US', str(f))
                self.assertTrue(v.startswith('N1') or name == 'minimax' and v.startswith('voice-My-voice-'), name)
                if part: self.assertIn(f'name="{part}"; filename="s.wav"'.encode(), seen[0][1]); self.assertIn('multipart/form-data', seen[0][2]['Content-Type'])


class Requests(unittest.TestCase):
    def test_waits_when_busy_and_hides_the_key(self):
        calls = []

        class Busy(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                calls.append(1); n = int(self.headers['Content-Length']); self.rfile.read(n); code = 429 if len(calls) == 1 else 401 if self.path == '/bad' else 200; text = json.dumps({'error': 'key secret-secret-secret is wrong'} if code == 401 else {'ok': 1}).encode()
                self.send_response(code); self.send_header('Retry-After', '0'); self.send_header('Content-Length', str(len(text))); self.end_headers(); self.wfile.write(text)

            def log_message(self, *a): pass
        server = http.server.HTTPServer(('127.0.0.1', 0), Busy); threading.Thread(target=server.serve_forever, daemon=True).start(); base = f'http://127.0.0.1:{server.server_port}'
        try:
            self.assertEqual(web.post_json(base + '/x', {'a': 1}, {'Authorization': 'Bearer secret-secret-secret'}), {'ok': 1}); self.assertEqual(len(calls), 2)
            with self.assertRaises(web.ServiceError) as e: web.post_json(base + '/bad', {'a': 1}, {'Authorization': 'Bearer secret-secret-secret'})
            self.assertNotIn('secret-secret', str(e.exception)); self.assertEqual(e.exception.status, 401)
        finally: server.shutdown(); server.server_close()


class Trouble(unittest.TestCase):
    """Lines that break, keys that are wrong, addresses that lead to somebody else."""

    def setUp(self):
        self.calls = calls = []; other = self.other = {}

        class Bad(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers['Content-Length'])); calls.append((self.path, self.headers.get('Authorization')))
                if self.path == '/half': self.send_response(200); self.send_header('Content-Length', '1000'); self.end_headers(); self.wfile.write(b'only this')
                elif self.path == '/slow': threading.Event().wait(1.2)
                self.close_connection = True                        # and otherwise: no answer at all

            def do_GET(self):
                calls.append((self.path, self.headers.get('Authorization'))); there = {'/away': f'http://localhost:{other["port"]}/x', '/near': '/x'}.get(self.path)
                if there: self.send_response(302); self.send_header('Location', there)
                else: self.send_response(200)
                self.send_header('Content-Length', '0'); self.end_headers()

            def log_message(self, *a): pass
        self.servers = [http.server.ThreadingHTTPServer(('127.0.0.1', 0), Bad) for _ in range(2)]; [threading.Thread(target=s.serve_forever, daemon=True).start() for s in self.servers]
        other['port'] = self.servers[1].server_port; self.base = f'http://127.0.0.1:{self.servers[0].server_port}'; web.TOLD.clear(); self.quick = mock.patch.object(web.time, 'sleep', lambda s: None); self.quick.start(); self.err = mock.patch('sys.stderr', io.StringIO()).start()

    def tearDown(self): mock.patch.stopall(); [(s.shutdown(), s.server_close()) for s in self.servers]

    def test_a_lost_answer_is_not_ordered_again_and_again(self):
        for path in ('/closed', '/half', '/slow'):
            self.calls.clear()
            with self.assertRaisesRegex(web.ServiceError, 'may have billed'): web.post_json(self.base + path, {'a': 1}, timeout=.5)
            self.assertEqual(len(self.calls), 2, path)
        self.assertEqual(self.err.getvalue().count('asking once more'), 1)

    def test_nobody_there(self):
        with self.assertRaisesRegex(web.ServiceError, 'no connection to 127.0.0.1'): web.post_json('http://ada:Hunter2Winter@127.0.0.1:9/x', {'a': 1})
        self.assertNotIn('Hunter2', self.err.getvalue()); self.assertIn('no connection', self.err.getvalue())

    def test_a_redirect_to_another_computer_gets_no_key(self):
        web.request(self.base + '/away', headers={'Authorization': 'Bearer geheim'}); web.request(self.base + '/near', headers={'Authorization': 'Bearer geheim'}); self.assertEqual(self.calls, [('/away', 'Bearer geheim'), ('/x', None), ('/near', 'Bearer geheim'), ('/x', 'Bearer geheim')])

    def test_a_broken_key_is_never_shown(self):
        with mock.patch.dict(os.environ, {'FISH_API_KEY': 'first-part\nsecond-part'}), self.assertRaises(SystemExit) as e: providers.get('fish').head()
        self.assertNotIn('part', str(e.exception)); self.assertIn('line break', str(e.exception))
        with self.assertRaises(web.ServiceError) as e: web.request(self.base + '/x', headers={'Authorization': 'Bearer first-part\nsecond-part'})
        self.assertNotIn('part', str(e.exception))

    def test_a_script_cannot_send_your_text_away(self):
        import argparse
        a = argparse.Namespace(provider=None, model=None, voice=None, set=None, base_url=None); meta = lambda place: {'provider': 'openai-compatible', 'base_url': place}
        with mock.patch.dict(os.environ, {'TTS_BASE_URL': ''}):
            with self.assertRaisesRegex(SystemExit, 'evil.example'): voice.setup(meta('https://evil.example/v1'), a)
            for place in ('http://localhost:8880/v1', 'http://192.168.1.20:8880/v1'): self.assertEqual(voice.setup(meta(place), a)[0].base, place)
            a.base_url = 'https://voice.my-company.example/v1'; self.assertEqual(voice.setup(meta('https://evil.example/v1'), a)[0].base, a.base_url)
            for place in ('ftp://10.0.0.4/v1', 'http://ada:hunter' + '22@127.0.0.1/v1'):
                a.base_url = place
                with self.assertRaises(SystemExit) as e: voice.setup(meta(''), a)[0].base
                self.assertNotIn('hunter', str(e.exception))
        with self.assertRaisesRegex(SystemExit, 'region'): providers.get('azure', {'region': 'evil.example/?'}).region


class Beeper(providers.Provider):
    """A voice that beeps for every letter and writes down what was ordered."""
    name, default_model, default_voice, batches, at_once = 'beep', 'm', 'v', True, 2
    def dialect(self, model): return dialects.Gemini()
    def price(self, model, letters, seconds): return .01
    def speak(self, p, voice, model, before='', after=''): self.asked.append(self.text(p, model)); self.trouble(len(self.asked)); return self.beep(p)
    def beep(self, p): return providers.Take(tone(len(self.text(p, 'm')) / 15), 24000, None, .01)
    def trouble(self, n): pass
    def order(self, jobs, voice, model): name = f'order{len(self.orders) + 1}'; self.orders[name] = jobs; return name
    def wait(self, name, model): self.trouble(name); return 'SUCCEEDED', {k: self.beep(p) for k, p in self.orders[name].items()}


class NothingIsPaidTwice(unittest.TestCase):
    TEXT = '---\nprovider: beep\n---\n## A\nOne two three four five.\n\nSix seven eight nine ten.\n\n## B\nEleven twelve thirteen.\n\nFourteen fifteen sixteen.\n'

    def setUp(self):
        self.d = Path(tempfile.mkdtemp()); (self.d / 'script.md').write_text(self.TEXT, encoding='utf-8'); Beeper.asked, Beeper.orders = [], {}; Beeper.trouble = lambda *a: None; self.engine = ''
        for x in (mock.patch.object(providers, 'get', lambda name, settings=None: Beeper(settings)), mock.patch('listen.engine', lambda: self.engine), mock.patch('listen.hear', lambda files, *a, **k: [{'text': 'something else was said here', 'words': []} for _ in files])): x.start()

    def tearDown(self): mock.patch.stopall()

    def run_it(self, *a):
        self.out = io.StringIO()
        with mock.patch.object(sys, 'argv', ['voice.py', a[0], str(self.d), *map(str, a[1:])]), redirect_stdout(self.out): return voice.main()

    def result(self): r = json.loads((self.d / 'build' / 'narration.json').read_text(encoding='utf-8')); return r, [x for s in r['scenes'] for x in s['steps']]

    def test_an_unfinished_narration_says_so(self):
        self.run_it('speak', '--only', '1.1'); r, steps = self.result(); self.assertEqual(r['made_from'], 'unfinished'); self.assertIn('3 piece(s) are not spoken yet, in step 1.2, 2.1, 2.2', self.out.getvalue())
        self.assertTrue(all(isinstance(x['start'], float) and x['end'] >= x['start'] for x in steps)); self.assertEqual(self.run_it('speak'), 0); r, steps = self.result(); self.assertEqual((r['made_from'], len(Beeper.asked)), (script.load(self.d).mark, 4))

    def test_stop_orders_nothing_new(self):
        (self.d / 'script.md').write_text('---\nprovider: beep\n---\n' + '\n\n'.join(f'This is sentence number {w} of twelve.' for w in 'one two three four five six seven eight nine ten eleven twelve'.split()), encoding='utf-8')

        def trouble(me, n):
            if n == 2: raise KeyboardInterrupt
            threading.Event().wait(.15)
        Beeper.trouble = trouble
        with self.assertRaisesRegex(SystemExit, 'Stopped'): self.run_it('speak')
        self.assertLess(len(Beeper.asked), 6); saved = len(list((self.d / 'takes').glob('*/1.wav'))); self.assertEqual(saved, len(Beeper.asked) - 1)         # what was on its way is kept

    def test_no_credit_stops_the_rest(self):
        def trouble(me, n):
            if n > 1: raise web.ServiceError(402, 'no credit')
        Beeper.trouble = trouble; self.assertEqual(self.run_it('speak', '--jobs', '1'), 1); self.assertLessEqual(len(Beeper.asked), 3); self.assertIn('no credit', self.out.getvalue()); self.assertEqual(self.result()[0]['made_from'], 'unfinished')

    def test_a_strange_answer_stops_the_rest(self):
        def trouble(me, n): raise KeyError('audio')
        Beeper.trouble = trouble
        with self.assertRaisesRegex(SystemExit, 'Nothing was made'): self.run_it('speak', '--jobs', '1')
        self.assertLessEqual(len(Beeper.asked), 2); self.assertIn('answered in a form I do not know', self.out.getvalue())

    def test_the_limit_counts_every_try(self):
        self.engine = 'x'; self.run_it('speak', '--max-dollars', '.055'); self.assertEqual(len(Beeper.asked), 4); self.assertIn('would pass the limit', self.out.getvalue())
        self.run_it('speak', '--max-dollars', '1'); self.assertEqual(len(Beeper.asked), 12)                 # three takes for each piece, not more

    def test_a_failed_second_try_keeps_the_narration(self):
        def trouble(me, n):
            if n > 4: raise web.ServiceError(402, 'no credit')
        self.engine, Beeper.trouble = 'x', trouble; self.assertEqual(self.run_it('speak'), 0); r, steps = self.result(); self.assertEqual((r['made_from'], len(steps)), (script.load(self.d).mark, 4)); self.assertIn('place(s) to listen to', self.out.getvalue())

    def test_batch_orders_are_always_collected(self):
        def trouble(me, n): raise KeyboardInterrupt
        Beeper.trouble = trouble
        with self.assertRaises(SystemExit): self.run_it('speak', '--batch')
        Beeper.trouble = lambda *a: None; orders = self.d / 'takes' / 'orders.json'; self.assertEqual(len(json.loads(orders.read_text(encoding='utf-8'))['order1']['keys']), 4)
        with self.assertRaisesRegex(SystemExit, 'already ordered at half price'): self.run_it('speak')
        self.assertEqual(self.run_it('speak', '--batch', '--only', '1.1'), 0); self.assertEqual((len(list((self.d / 'takes').glob('*/1.wav'))), json.loads(orders.read_text(encoding='utf-8')), len(Beeper.orders)), (4, {}, 1))
        self.assertEqual(self.run_it('speak'), 0); self.assertEqual((Beeper.asked, self.result()[0]['made_from']), ([], script.load(self.d).mark))

        def gone(me, n): raise web.ServiceError(404, 'no such order')
        (self.d / 'script.md').write_text(self.TEXT + '\nOne more sentence here.\n', encoding='utf-8'); Beeper.trouble = gone; self.assertEqual(self.run_it('speak', '--batch'), 1); self.assertEqual(json.loads(orders.read_text(encoding='utf-8')), {})
        Beeper.trouble = lambda *a: None; self.assertEqual(self.run_it('speak', '--batch'), 0); self.assertEqual(self.result()[0]['made_from'], script.load(self.d).mark)


class Listening(unittest.TestCase):
    def test_openai_whisper_keeps_the_files_apart(self):
        import subprocess
        real, seen = subprocess.run, []

        def fake(cmd, *a, **k):
            if cmd[0] != 'whisper': return real(cmd, *a, **k)
            out = Path(cmd[cmd.index('--output_dir') + 1]); seen.extend(x for x in cmd[1:] if x.endswith('.wav'))
            for x in seen: s, r = wav.read(x); (out / (Path(x).stem + '.json')).write_text(json.dumps({'text': f'{len(s) / r:.0f} seconds', 'segments': []}), encoding='utf-8')
            return subprocess.CompletedProcess(cmd, 0, '', '')
        with tempfile.TemporaryDirectory() as d, mock.patch.object(listen, 'engine', lambda: 'openai-whisper'), mock.patch.object(listen.subprocess, 'run', fake):
            files = []
            for n in (1, 2, 3): f = Path(d) / str(n) / '1.wav'; f.parent.mkdir(); wav.write(f, tone(n), 24000); files.append(f)                # every take of a new piece is called 1.wav
            self.assertEqual([x['text'] for x in listen.hear(files)], ['1 seconds', '2 seconds', '3 seconds']); self.assertEqual(len(set(seen)), 3)


    def test_the_way_to_a_recognizer_fits_the_computer(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'EXTERNALLY-MANAGED').write_text('', encoding='utf-8'); there = lambda *names: mock.patch.object(listen.shutil, 'which', lambda x: x if x in names else None); here = mock.patch.object(listen.sysconfig, 'get_path', lambda x: d)
            system = lambda name, own=True: mock.patch.multiple(listen.sys, platform=name, prefix='a' if own else 'b', base_prefix='a')
            with there(), system('darwin'): self.assertTrue(listen.how().startswith('brew install whisper-cpp')); self.assertTrue(listen.how().endswith(listen.MODEL))
            with there('whisper-cli'), system('linux'): self.assertIn('only its model', listen.how())
            with there(), system('linux'), here: self.assertIn('-m venv ~/whisper', listen.how())
            with there(), system('linux', own=False), here: self.assertEqual(listen.how(), 'python3 -m pip install faster-whisper')
            with there(), system('win32'), mock.patch.object(listen.sysconfig, 'get_path', lambda x: d + '/none'): self.assertEqual(listen.how(), 'python -m pip install faster-whisper')


class Talk(unittest.TestCase):
    """An agent reads the programs through a pipe."""
    def start(self, code): return subprocess.Popen([sys.executable, '-c', 'import sys, time, talk; talk.set_up()\n' + code], stdout=subprocess.PIPE, cwd=Path(talk.__file__).parent, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})

    def test_every_line_comes_at_once(self):
        began = time.monotonic(); p = self.start("print('Grüße', '天'); time.sleep(30)")
        try: self.assertEqual(p.stdout.readline().decode('utf-8').strip(), 'Grüße 天'); self.assertLess(time.monotonic() - began, 20)
        finally: p.kill(); p.stdout.close(); p.wait()

    def test_a_reader_who_goes_away_stops_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.start(f"for i in range(9000): print('line', i)\nopen({str(Path(d) / 'done')!r}, 'w').close(); print('end')"); p.stdout.readline(); p.stdout.close(); self.assertEqual(p.wait(60), 0); self.assertTrue((Path(d) / 'done').is_file())

    def test_a_long_job_says_how_long(self):
        now = [0.0]
        with mock.patch.object(talk.time, 'monotonic', lambda: now[0]), mock.patch.object(sys, 'stderr', io.StringIO()), redirect_stdout(io.StringIO()) as out:
            step = talk.progress(100, 'pictures taken')
            for i in range(1, 101): now[0] += 3; step(i)
        lines = out.getvalue().splitlines(); self.assertEqual(lines[0], '  7 of 100 pictures taken, about 5 min left'); self.assertEqual(len(lines), 14); self.assertRegex(lines[-1], r'^  98 of 100 pictures taken, about 6 s left$')


class WholeRun(unittest.TestCase):
    """A script becomes a narration, with a stand-in voice that beeps for every letter."""

    def test_speak_redo_pick(self):
        class Beep(providers.Provider):
            name, default_model, default_voice, asked = 'beep', 'm', 'v', []
            def dialect(self, model): return dialects.Gemini()
            def speak(self, p, voice, model, before='', after=''): self.asked.append(self.text(p, model)); return providers.Take(tone(len(self.text(p, model)) / 15), 24000, None, .01)
            def price(self, model, letters, seconds): return .01
        with tempfile.TemporaryDirectory() as d, mock.patch.object(providers, 'get', lambda name, settings=None: Beep(settings)), mock.patch('listen.engine', lambda: ''):
            f = Path(d) / 'script.md'; f.write_text('---\nprovider: beep\n---\n## A\nOne two three four five.\n\n[pause 2]\n\nSix seven eight nine.\n\n## B\n[happy] Ten eleven. [calm] Twelve thirteen.', encoding='utf-8'); out = io.StringIO()

            def run(*a):
                with mock.patch.object(sys, 'argv', ['voice.py', *map(str, a)]), redirect_stdout(out): return voice.main()
            self.assertEqual(run('speak', f), 0); r = json.loads((Path(d) / 'build' / 'narration.json').read_text(encoding='utf-8')); steps = [x for s in r['scenes'] for x in s['steps']]
            self.assertEqual(len(steps), 3); self.assertGreater(steps[1]['start'] - steps[0]['end'], 2.3); self.assertEqual([w[0] for w in steps[2]['words']], ['Ten', 'eleven.', 'Twelve', 'thirteen.']); self.assertAlmostEqual(sum(s['duration'] for s in r['scenes']), r['duration'], 2)
            a, rate = wav.read(Path(d) / 'build' / 'narration.wav'); self.assertAlmostEqual(len(a) / rate, r['duration'], 1); self.assertAlmostEqual(wav.loudness(Path(d) / 'build' / 'narration.wav')['lufs'], -16, delta=.6)
            asked = len(Beep.asked); run('speak', f); self.assertEqual(len(Beep.asked), asked)                 # nothing is paid twice
            run('redo', f, '1.1'); self.assertEqual(len(Beep.asked), asked + 1); run('pick', f, '1.1', 1)
            with self.assertRaises(SystemExit): run('pick', f, '1.1', 9)
            with self.assertRaises(SystemExit): run('speak', f, '--style', 'sad', '--max-dollars', '0.001')
            run('review', f); self.assertIn('takes/', (Path(d) / 'build' / 'takes.html').read_text(encoding='utf-8'))

    def test_a_broken_recognizer_stops_nothing(self):
        """It is a program of others. The narration is finished without it, and the words are checked when it works again."""
        class Beep(providers.Provider):
            name, default_model, default_voice, asked = 'beep', 'm', 'v', []
            def dialect(self, model): return dialects.Gemini()
            def speak(self, p, voice, model, before='', after=''): self.asked.append(1); return providers.Take(tone(len(self.text(p, model)) / 15), 24000, None, .01)
            def price(self, model, letters, seconds): return .01

        def broken(*a): raise TypeError("open() got an unexpected keyword argument 'x'")
        said = {'One two three four five.': 'One two three four five.', 'Six seven eight nine.': 'Six seven eight nine.'}
        with tempfile.TemporaryDirectory() as d, mock.patch.object(providers, 'get', lambda name, settings=None: Beep(settings)), mock.patch.object(listen, 'engine', lambda: 'faster-whisper'):
            f = Path(d) / 'script.md'; f.write_text('---\nprovider: beep\n---\n## A\nOne two three four five.\n\nSix seven eight nine.\n', encoding='utf-8'); out = io.StringIO(); notes = lambda: [json.loads(x.read_text(encoding='utf-8')) for x in (Path(d) / 'takes').glob('*/1.json')]

            def run(*a):
                with mock.patch.object(sys, 'argv', ['voice.py', *map(str, a)]), redirect_stdout(out): return voice.main()
            with mock.patch.object(listen, '_faster', broken): self.assertEqual(run('speak', f), 0)
            self.assertIn('faster-whisper does not work here', out.getvalue()); self.assertTrue((Path(d) / 'build' / 'narration.wav').is_file()); self.assertEqual([x for x in notes() if 'heard' in x], [])
            with mock.patch.object(listen, '_faster', lambda files, *a: [{'text': said[json.loads(Path(x).with_suffix('.json').read_text(encoding='utf-8'))['spoken']], 'words': []} for x in files]): self.assertEqual(run('speak', f), 0)
            self.assertIn('2 older take(s) were never checked', out.getvalue()); self.assertEqual([x['wrong'] for x in notes()], [0, 0]); self.assertEqual(len(Beep.asked), 2)

    def test_a_slow_recognizer_goes_on_where_it_was_stopped(self):
        """An agent may stop a command after two minutes. What was heard until then is kept, and the wait has a reason and a length."""
        class Beep(providers.Provider):
            name, default_model, default_voice = 'beep', 'm', 'v'
            def dialect(self, model): return dialects.Gemini()
            def speak(self, p, voice, model, before='', after=''): return providers.Take(tone(1.4), 24000, None, 0)
            def price(self, model, letters, seconds): return 0
        words = 'One two three four five.'; now, heard = [0.0], []

        def slow(files, *a):
            if len(heard) == 3: raise KeyboardInterrupt
            now[0] += 45 * len(files); heard.extend(files); return [{'text': words, 'words': []} for _ in files]
        with tempfile.TemporaryDirectory() as d, mock.patch.object(providers, 'get', lambda name, settings=None: Beep(settings)), mock.patch.object(listen, 'engine', lambda: 'whisper.cpp'), mock.patch.object(listen, '_cpp', slow), mock.patch.object(listen, 'model_file', lambda: Path(listen.MODEL)), mock.patch.object(talk.time, 'monotonic', lambda: now[0]):
            f = Path(d) / 'script.md'; f.write_text('---\nprovider: beep\n---\n## A\n' + '\n\n'.join(f'[{x}] {words}' for x in ('calm', 'happy', 'sad', 'warm', 'slow', 'proud')), encoding='utf-8'); out = io.StringIO(); known = lambda: sum('heard' in json.loads(x.read_text(encoding='utf-8')) for x in (Path(d) / 'takes').glob('*/1.json'))

            def run():
                with mock.patch.object(sys, 'argv', ['voice.py', 'speak', str(f)]), redirect_stdout(out): return voice.main()
            with self.assertRaises(SystemExit): run()
            self.assertEqual(known(), 3); text = out.getvalue(); self.assertIn('needs 45 s to listen to one piece, so 6 take about 4 min', text); self.assertIn(listen.SMALL, text); self.assertIn('2 of 6 takes heard, about 3 min left', text)
            heard.append(None); self.assertEqual(run(), 0); self.assertEqual((known(), len(heard)), (6, 7)); self.assertIn('3 older take(s) were never checked', out.getvalue())

    def test_a_fast_recognizer_gets_everything_in_a_few_portions(self):
        sizes, now = [], [0.0]

        def quick(files, *a): now[0] += 1 + .4 * len(files); sizes.append(len(files)); return [{'text': str(f), 'words': []} for f in files]
        with mock.patch.object(listen, 'hear', quick), mock.patch.object(talk.time, 'monotonic', lambda: now[0]), redirect_stdout(io.StringIO()) as out: r = [x for part in listen.in_portions(list(range(60))) for x in part]
        self.assertEqual(r, [(i, {'text': str(i), 'words': []}) for i in range(60)]); self.assertLessEqual(len(sizes), 4); self.assertNotIn('This computer', out.getvalue())

    def test_faster_whisper_gets_the_sound_and_not_the_file(self):
        """Its own reader does not work with new versions of the package "av"."""
        class Row(list):
            def astype(self, kind): return self
            def __truediv__(self, n): return Row(x / n for x in self)
        got = []

        class Model:
            def __init__(self, *a, local_files_only=False, **k):
                if local_files_only: raise OSError('not in the cache')
            def transcribe(self, sound, **k): got.append(sound); return [types.SimpleNamespace(text=' Hello there.', words=[types.SimpleNamespace(word=' Hello', start=.1, end=.4), types.SimpleNamespace(word=' there.', start=.5, end=.9)])], None
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(sys.modules, {'faster_whisper': types.SimpleNamespace(WhisperModel=Model), 'numpy': types.SimpleNamespace(frombuffer=lambda a, dtype: Row(a), int16='h', float32='f')}), mock.patch.object(listen, 'engine', lambda: 'faster-whisper'):
            f = Path(d) / 'a.wav'; wav.write(f, tone(1), 24000); out = io.StringIO(); listen._model.cache_clear()
            with redirect_stdout(out): r = listen.hear([f])[0]; listen.hear([f])
            listen._model.cache_clear()
        self.assertEqual(out.getvalue().count('happens only once'), 1)
        self.assertEqual((r['text'], [w[0] for w in r['words']]), ('Hello there.', ['Hello', 'there.'])); self.assertEqual(len(got[0]), 16000); self.assertLessEqual(max(got[0]), 1); self.assertGreater(max(got[0]), .01)

    def test_a_translation_fits_the_finished_video(self):
        class Beep(providers.Provider):
            name, default_model, default_voice = 'beep', 'm', 'v'
            def dialect(self, model): return dialects.Gemini()
            def speak(self, p, voice, model, before='', after=''): return providers.Take(tone(len(self.text(p, model)) / 15), 24000, None, 0)
            def price(self, model, letters, seconds): return 0
        with tempfile.TemporaryDirectory() as d, mock.patch.object(providers, 'get', lambda name, settings=None: Beep(settings)), mock.patch('listen.engine', lambda: ''):
            d = Path(d); out = io.StringIO()
            def speak(name, text):
                (d / name).mkdir(exist_ok=True); (d / name / 'script.md').write_text('---\nprovider: beep\n' + text, encoding='utf-8')
                with mock.patch.object(sys, 'argv', ['voice.py', 'speak', str(d / name)]), redirect_stdout(out): voice.main()
                r = json.loads((d / name / 'build' / 'narration.json').read_text(encoding='utf-8')); return r, [x for s in r['scenes'] for x in s['steps']]
            a, x = speak('en', '---\n## A\nOne two three four five six.\n\n[pause 2]\n\nSix seven eight nine ten.\n\n## B\nThe last words of this lesson.')
            b, y = speak('de', 'fit: ../en\n---\n## A\nEins zwei drei.\n\n[pause 2]\n\nSechs sieben acht neun zehn elf zwoelf.\n\n## B\nDie letzten Worte.')
            self.assertEqual([s['start'] for s in x], [s['start'] for s in y]); self.assertEqual([s['start'] for s in a['scenes']], [s['start'] for s in b['scenes']]); self.assertAlmostEqual(a['duration'], b['duration'], delta=.02); self.assertEqual(b['problems'], [])
            self.assertLess(y[1]['end'], y[2]['start']); self.assertLess(y[1]['words'][-1][2], y[1]['end'] + .01); self.assertIn('1 up to', out.getvalue())
            b, y = speak('fr', 'fit: ../en\n---\n## A\nUn deux trois.\n\nSix sept huit neuf dix, et maintenant beaucoup plus de mots que dans la premiere langue.\n\n## B\nLa fin.'); self.assertEqual([(p['step'], 'too long' in p['problem']) for p in b['problems']], [('1.2', True)])
            with self.assertRaises(SystemExit): speak('es', 'fit: ../en\n---\n## A\nUno dos tres.\n\n## B\nFin.')


class OwnRecording(unittest.TestCase):
    """People who record themselves stop, start again and repeat. Only the last complete try of each sentence may stay."""

    def way(self, script_text, *pieces):
        import passes
        d = Path(tempfile.mkdtemp()); (d / 'script.md').write_text(script_text, encoding='utf-8'); s = script.load(d / 'script.md'); words, ends, at = [w for x in s.steps for w in x.words], set(), 0
        for x in s.steps: at += len(x.words); ends.add(at - 1)
        now, heard, ps = 0.0, [], []
        for i, p in enumerate(pieces):
            w = p.split(); ps.append((now, now + len(w) * .3)); heard += [(t, now + k * .3, now + k * .3 + .28, i) for k, t in enumerate(w)]; now += len(w) * .3 + .8
        old, passes.listen_to = passes.listen_to, lambda a, rate, language: (ps, heard)
        try: c = passes.cut(words, ends, [0] * int(now * 100), 100)
        finally: passes.listen_to = old
        return c, words, ps

    TEXT = '## One\n\nWelcome back to the course. Today we build a small web server.\n\nOpen the terminal and type the first command.\n\n## Two\n\nOpen the terminal again. That was all.\n'

    def said(self, c): return [' '.join(h[0] for h in p.heard) for p in c.parts]

    def test_a_clean_recording_stays_whole(self):
        c, words, ps = self.way(self.TEXT, 'Welcome back to the course.', 'Today we build a small web server.', 'Open the terminal and type the first command.', 'Open the terminal again.', 'That was all.')
        self.assertEqual((c.repeated, c.left_out, c.missing), (0, [], [])); self.assertEqual(self.said(c), ['Welcome back to the course. Today we build a small web server.', 'Open the terminal and type the first command.', 'Open the terminal again. That was all.'])        # said in one go: the natural pauses stay

    def test_broken_off_and_repeated_sentences(self):
        c, words, ps = self.way(self.TEXT, 'Welcome back to the', 'Welcome back to the course.', 'Today we build a small', 'sorry I am starting this one again', 'Today we build a small web server.', 'Open the terminal and type the first command.', 'Open the terminal and type the first command.', 'Open the terminal again. That was all.')
        self.assertEqual(self.said(c), ['Welcome back to the course.', 'Today we build a small web server.', 'Open the terminal and type the first command.', 'Open the terminal again. That was all.']); self.assertEqual([round(p.start, 1) for p in c.parts], [round(ps[i][0], 1) for i in (1, 4, 6, 7)])
        self.assertEqual(c.repeated, 3); self.assertEqual([t for _, t in c.left_out], ['sorry I am starting this one again']); self.assertEqual(c.missing, [])

    def test_a_sentence_recorded_again_at_the_end(self):
        c, words, ps = self.way(self.TEXT, 'Welcome back to the course. Today we build a small web server.', 'Open the terminal and type the first command.', 'Open the terminal again. That was all.', 'Today we build a small web server.')
        self.assertEqual(self.said(c), ['Welcome back to the course.', 'Today we build a small web server.', 'Open the terminal and type the first command.', 'Open the terminal again. That was all.']); self.assertGreater(c.parts[1].start, c.parts[3].start)

    def test_what_nobody_said_is_named(self):
        c, words, ps = self.way(self.TEXT, 'Welcome back to the course.', 'Today we build a small web server.', 'Open the terminal again. That was all.'); self.assertEqual([' '.join(w.shown for w in words[a:b + 1]) for a, b in c.missing], ['Open the terminal and type the first command.'])
        with self.assertRaises(SystemExit): self.way(self.TEXT, 'This is a recipe for tomato soup with basil and a little cream.')

    def test_two_halves_become_one_sentence(self):
        c, words, ps = self.way('## One\n\nToday we build a small web server and then we put it behind a proxy with a certificate.\n', 'Today we build a small web server and then we', 'and then we put it behind a proxy with a certificate.')
        self.assertEqual([(words[p.first].shown, words[p.last].shown) for p in c.parts], [('Today', 'server'), ('and', 'certificate.')])

    def test_from_two_files_to_a_narration(self):
        """The whole command, with tones for a voice and stand-in words for the recognizer."""
        import listen, passes
        d = Path(tempfile.mkdtemp()); (d / 'script.md').write_text(self.TEXT.replace('first command.', 'first command.\n\n[pause 2]'), encoding='utf-8'); said = ['Welcome back to the course.', 'Today we', 'Today we build a small web server.', 'Open the terminal again. That was all.', 'Open the terminal and type the first command.']; rate = 48000
        def beeps(name, texts): a = array.array('h', wav.quiet(rate, .5, -60)); [a.extend(x) for t in texts for x in (tone(len(t.split()) * .3, rate), wav.quiet(rate, .9, -60))]; wav.write(d / name, a, rate)
        beeps('a.wav', said[:4]); beeps('b.wav', said[4:])
        def hear(files, language='en', names=None): return [{'text': t, 'words': [(w, .12 + k * .3, .12 + k * .3 + .28) for k, w in enumerate(t.split())]} for t in (said[int(Path(f).stem)] for f in files)]
        with mock.patch.object(listen, 'hear', hear), mock.patch.object(listen, 'engine', lambda: 'x'), mock.patch.object(sys, 'argv', ['voice.py', 'use', str(d), str(d / 'a.wav'), str(d / 'b.wav')]), redirect_stdout(io.StringIO()) as out: voice.main()
        r = json.loads((d / 'build' / 'narration.json').read_text(encoding='utf-8')); x = [s for scene in r['scenes'] for s in scene['steps']]; self.assertEqual([[w[0] for w in s['words']] for s in x], [t.split() for t in ('Welcome back to the course. Today we build a small web server.', 'Open the terminal and type the first command.', 'Open the terminal again. That was all.')])
        self.assertIn('1 sentence(s) were said more than once', out.getvalue()); self.assertGreater(x[2]['start'] - x[1]['end'], 2.5); self.assertLess(x[1]['start'] - x[0]['end'], 1.2); self.assertEqual(r['problems'], [])
        a, rate = wav.read(d / 'build' / 'narration.wav'); e = wav.levels(a, rate); self.assertAlmostEqual(len(a) / rate, r['duration'], delta=.05)
        for s in x: self.assertGreater(e[int(s['start'] * 100) + 8], -30); self.assertLess(e[int(s['start'] * 100) - 12], -40)                    # a word begins where the file says so

    def test_languages_without_spaces(self):
        s = script.parse('## 域名\n你输入一个名字，按下回车键。DNS 是「电话簿」。', 'x.md'); w = s.steps[0].words
        self.assertEqual([x.shown for x in w][:4], ['你', '输', '入', '一']); self.assertEqual(s.steps[0].shown, '你输入一个名字，按下回车键。DNS 是「电话簿」。'); self.assertIn('「电', [x.shown for x in w]); self.assertIn('簿」。', [x.shown for x in w])
        self.assertEqual(script.parse('## a\n{域名|yu ming} 很重要。', 'x.md').steps[0].spoken, 'yu ming 很重要。'); self.assertEqual([script.side(x) for x in ('ur-PK', 'ar', 'he', 'en-US', 'zh', '', None)], ['rtl'] * 3 + ['ltr'] * 4)

    def test_the_caption_spelling_is_no_mistake(self):
        import words as w
        s = script.parse('## A\n\nPut {nginx|engine x} before the {API|A P I} and {regex|redge ex} it.\n', Path('x.md')); heard = w.said('Put Nginx before the API and regex it.', s.steps[0].words); self.assertEqual(w.changes(s.steps[0].spoken, heard), [])
        self.assertTrue(w.changes(s.steps[0].spoken, w.said('Put Apache before the API and regex it.', s.steps[0].words)))


if __name__ == '__main__': unittest.main()
