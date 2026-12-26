"""Tests for the edit-video skill. They make their own small sounds and pictures. The ones that need ffmpeg or Chrome are skipped where these are missing."""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest
import zipfile
from array import array
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'skills' / x / 'scripts') for x in ('edit-video', 'slides', 'voiceover')]
import captions
import chrome
import files
import footage
import privacy
import qa
import render
import script
import sound
import wav
from deck import Lesson

RUN = ROOT / 'skills' / 'edit-video' / 'scripts' / 'video.py'
FF = shutil.which('ffmpeg')
TEXT = 'You type a name, you press enter, and a page appears. But your computer has no idea where that name lives. Every message on the internet travels to a number, never to a name.'


def run(*args): return subprocess.run([sys.executable, str(RUN), *map(str, args)], capture_output=True, encoding='utf-8', errors='replace', timeout=100)
def ff(*args): subprocess.run([FF, '-v', 'error', '-y', *map(str, args)], check=True)
def spoken(text, step=.3, start=0.0): return [(w, start + i * step, start + i * step + step * .9) for i, w in enumerate(text.split())]


def tones(path, parts, rate=48000):
    """A stand-in for speech: parts are (seconds, loud or not)."""
    a = array('h')
    for seconds, on in parts: a.extend(int(9000 * math.sin(i * .11) * (.6 + .4 * math.sin(i * .0007))) if on else (i * 7919 % 13) - 6 for i in range(int(seconds * rate)))
    wav.write(path, a, rate)


def lesson(slides, text):
    """A finished lesson folder with a narration made of tones."""
    d = Path(tempfile.mkdtemp()); (d / 'script.md').write_text(text, encoding='utf-8'); (d / 'slides.html').write_text(slides, encoding='utf-8'); s = script.load(d / 'script.md'); at, scenes, parts = .5, [], [(.5, False)]
    for k, scene in enumerate(s.scenes):
        begin = 0.0 if k == 0 else at - .3; steps = []
        for x in scene.steps:
            words = [[w.shown, round(at + i * .3, 3), round(at + i * .3 + .27, 3)] for i, w in enumerate(x.words)]; end = words[-1][2]; steps.append({'id': x.id, 'start': at, 'end': end, 'text': x.shown, 'words': words}); parts += [(end - at, True), (.6, False)]; at = round(end + .6, 3)
        scenes.append({'title': scene.title, 'start': round(begin, 3), 'steps': steps})
    for a, b in zip(scenes, [x['start'] for x in scenes[1:]] + [at]): a['duration'] = round(b - a['start'], 3)
    (d / 'build').mkdir(); (d / 'build' / 'narration.json').write_text(json.dumps({'title': s.title, 'audio': 'narration.wav', 'duration': at, 'word_times': 'exact', 'scenes': scenes, 'problems': []}), encoding='utf-8'); tones(d / 'build' / 'narration.wav', parts); return d


class Captions(unittest.TestCase):
    def test_lines_are_short_and_break_at_good_places(self):
        rows = [(c['from'], c['to'], captions.text(c)) for c in captions.cues([{'steps': [{'words': spoken(TEXT)}]}], 20)]
        self.assertEqual(captions.problems(rows, 20), []); self.assertEqual(' '.join(' '.join(l) for _, _, l in rows), TEXT)
        for _, _, lines in rows:
            for line in lines: self.assertLessEqual(len(line), 42); self.assertNotRegex(line, r'(?i)\b(a|the|to|of|and|but)$')
        for a, b in zip(rows, rows[1:]): self.assertGreaterEqual(b[0] - a[1], .08)

    def test_translated_captions_get_new_lines(self):
        """A translation is longer than the original and arrives as one line per caption. The times must stay."""
        d = Path(tempfile.mkdtemp()); (d / 'a.srt').write_text('1\n00:00:01,000 --> 00:00:05,000\nEscribes un nombre, pulsas Intro y aparece una pagina en la pantalla.\n\n2\n00:00:05,200 --> 00:00:07,000\nSolo eso.\n', encoding='utf-8')
        r = run('captions', d / 'a.srt'); self.assertIn('42 is the limit', r.stdout); r = run('captions', d / 'a.srt', '-o', d / 'b.vtt'); self.assertNotIn('LOOK', r.stdout, r.stderr); rows = captions.read(d / 'b.vtt')
        self.assertEqual([(a, b) for a, b, _ in rows], [(1, 5), (5.2, 7)]); self.assertEqual(len(rows[0][2]), 2); self.assertEqual(rows[1][2], ['Solo eso.'])
        self.assertEqual([len(l) for _, _, l in captions.wrap([(0, 9, ['你在浏览器里输入一个名字，然后按下回车键，页面就出现了。'])])], [2])

    def test_writing_without_spaces(self):
        t = '你在浏览器里输入一个名字，然后按下回车键，页面就出现了。但是你的电脑并不知道这个名字在哪里。'; rows = [captions.text(c) for c in captions.cues([{'steps': [{'words': [(w, i * .2, i * .2 + .18) for i, w in enumerate(t)]}]}], 12)]
        self.assertEqual(''.join(''.join(r) for r in rows), t); self.assertTrue(all(len(l) <= 16 for r in rows for l in r))
        self.assertEqual(captions.join(['ไม่มีใครจำตัวเลขได้', 'เราจึงใช้ชื่อแทน']), 'ไม่มีใครจำตัวเลขได้ เราจึงใช้ชื่อแทน')                    # Thai has no spaces between words, but it has them between phrases

    def test_files_survive_the_way_there_and_back(self):
        d = Path(tempfile.mkdtemp()); rows = [(0.5, 2.25, ['Grüße aus Köln', 'if a < b & c > d']), (3661.0, 3662.5, ['دو لائنیں'])]
        for end in ('.srt', '.vtt'): captions.write(d / f'x{end}', rows); self.assertEqual(captions.read(d / f'x{end}'), rows)
        self.assertTrue((d / 'x.vtt').read_text(encoding='utf-8').startswith('WEBVTT\n')); (d / 'old.srt').write_bytes('ä'.encode('latin-1'))
        with self.assertRaises(SystemExit): captions.read(d / 'old.srt')

    def test_corrections_by_hand_are_not_overwritten(self):
        d = Path(tempfile.mkdtemp()); f, book = d / 'lesson.srt', d / 'made.json'; rows = [(0, 2, ['Hello their'])]; captions.write(f, rows, book); captions.write(f, [(0, 2, ['Hello everybody'])], book); self.assertEqual(sorted(x.name for x in d.iterdir()), ['lesson.srt', 'made.json'])       # its own file is simply replaced
        f.write_text(f.read_text(encoding='utf-8').replace('everybody', 'there'), encoding='utf-8'); captions.write(f, rows, book); self.assertEqual(captions.read(d / 'lesson.old.srt'), [(0, 2, ['Hello there'])]); self.assertEqual(captions.read(f), rows)

    def test_mistakes_are_found(self):
        found = ' '.join(w for _, w in captions.problems([(0, 2, ['x' * 50]), (1.5, 1.7, ['Too early and far too fast for anybody']), (5, 4, ['back']), (9, 12, ['end'])], 10))
        for word in ('50 letters', 'starts while', 'letters per second', 'ends before', 'after the end'): self.assertIn(word, found)

    def test_chapters_follow_the_rules_of_youtube(self):
        s = [{'title': t, 'start': a, 'steps': []} for t, a in (('Start', 0), ('Tiny', 4), ('Main', 15), ('More', 40), ('Bye', 95))]
        self.assertEqual(captions.chapters(s, 100), [(0.0, 'Tiny'), (15, 'Main'), (40, 'More')]); self.assertEqual(captions.chapters(s[:2], 100), []); self.assertEqual(captions.clock(3725), '1:02:05')


class Privacy(unittest.TestCase):
    def test_finds(self):
        for kind, text in (('API key or token', 'key = ' + 'sk-' + 'proj-' + 'a1B2c3D4' * 3), ('API key or token', 'gh' + 'p_' + 'A1b2C3d4' * 5), ('private key', '-----BEGIN ' + 'RSA PRIVATE KEY-----'), ('e-mail address', 'write to jane' + '@' + 'shop.io'), ('public IP address', 'ssh root at 84.23.' + '117.9 now'),
                           ('password', 'password: hunter' + '22'), ('password', 'login --password hunter' + '22'), ('login in an address', 'mqtt://bob:pa' + 'ss1@broker'), ('card number', '5425 2334 3010' + ' 9903'), ('home folder with a name', '/Users/' + 'jane/code'), ('phone number', 'call +49 151 ' + '2345 6789'),
                           ('hardware address', 'ether 5c:cf:7f:' + '1a:9b:d2 txqueuelen'), ('hardware address', 'Src: 5C-CF-7F-' + '1A-9B-D2'), ('hardware address', '5ccf.7f1a' + '.9bd2 dynamic'), ('hardware address', 'inet6 fe80::5ecf:7fff:' + 'fe1a:9bd2 prefixlen 64'), ('hardware address', '5c: cf: 7f: 1a: ' + 'Ob: d2'),
                           ('public IP address', 'inet6 2a02:8109:9a40:' + '1b00::42 global'), ('public IP address', 'from 2a02:8109:9a40:1b00:' + '91c3:77de:20ab:4d1f to')):
            self.assertIn(kind, [k for k, _, _ in privacy.find(text)], text)

    def test_leaves_harmless_text_alone(self):
        for text in ('192.168.1.20 and 10.0.0.4 and 127.0.0.1', 'version 1.2.3.4', 'password = os.environ["PW"]', 'password: your-password', 'me@example.com', '/Users/you/project', '4242 4242 4242 4242', 'sk-learn is a package', 'mosquitto_pub -p 1883', 'npm install @types/node', 'the password is not needed', 'add --password to ask for it', 'curl --token $TOKEN', 'use --token <your-token>', 'time 10:42:17, load 0.08',
                     'WiFi.begin on AA:BB:CC:DD:EE:FF', 'dst ff:ff:ff:ff:ff:ff', 'mac de:ad:be:ef:fe:ed', '01:00:5e:7f:ff:fa', '26-12-26-10-42-17.mkv', '10/10-12:11:43.123456 alert', '2026:12:26 10:42:17', '2001:db8::17', '2606:4700:4700::1111', 'fe80::1', '::1', 'std::dec::fed', '16:27:ac:a5:76:28:2d:36:63:1b:56:4d:eb:df:a6:48'):
            self.assertEqual(privacy.find(text), [], text)

    def test_a_line_that_text_recognition_has_torn_apart(self):
        """tesseract gives "5c:" and "cf:7f:..." as two lines at the same height. Columns with space between them stay apart."""
        def piece(text, left, top=.4): return [[text, left, top, .01 * len(text), .02]]
        torn = [piece('MAC', .02), piece('cf:7f:' + '1a:9b:d2', .19, .401), piece('Address:', .06), piece('5c:', .15, .402), piece('5c:cf:7f', .16, .43)]
        hits = privacy.in_rows(torn, []); self.assertEqual([k for k, _ in hits], ['hardware address']); l, t, w, h = hits[0][1]; self.assertAlmostEqual(l, .15); self.assertAlmostEqual(l + w, .33); self.assertLess(h, .03)
        self.assertEqual(privacy.in_rows([piece('5425 2334', .1), piece('3010 ' + '9903', .5)], []), []); self.assertEqual(privacy.in_rows([piece('5c:cf:7f:', .1), piece('1a:9b:d2', .19, .43)], []), []); self.assertEqual(torn[0], piece('MAC', .02))

    def test_own_words_even_when_letters_are_mixed_up(self):
        self.assertTrue(privacy.find('Host: b1ue-0cean-5', ['Blue-Ocean-S'])); self.assertFalse(privacy.find('a blue car', ['Blue-Ocean-S']))

    def test_private_things_hide_in_many_kinds_of_files(self):
        """Endings, encodings, long lines, archives, names of files."""
        key, mail = 'sk-' + 'ant-' + 'a1B2' * 8, 'jane' + '@' + 'shop.io'; d = Path(tempfile.mkdtemp()); (d / 'private.txt').write_text('Mavi-Okyanus-7\nJosé Pérez\n+shown is fine\n', encoding='utf-8')
        for name, text in (('.env.local', f'KEY={key}'), ('server.pem', '-----BEGIN RSA ' + 'PRIVATE KEY-----'), ('a.log', 'x' * 9000 + f' {mail} ' + 'y' * 9000), ('notes.rst', mail), ('turkish.md', 'İİİ host Mavi-Okyanus-7'), ('two-signs.txt', unicodedata.normalize('NFD', 'for José Pérez')), ('José Pérez.txt', 'fine')): (d / name).write_text(text, encoding='utf-8')
        (d / 'powershell.txt').write_bytes(f'user {mail}'.encode('utf-16')); (d / 'no-mark.txt').write_bytes(f'user {mail} and more'.encode('utf-16-le')); (d / 'sound.mp3').write_bytes(b'ID3\0\0\0\0' + bytes(range(256)) * 20); (d / 'harmless.txt').write_text('nothing here', encoding='utf-8')
        with zipfile.ZipFile(d / 'code.zip', 'w') as z: z.writestr('app/.env', f'T={key}'); z.writestr('app/a.txt', 'fine')
        with zipfile.ZipFile(d / 'paper.docx', 'w') as z: z.writestr('word/document.xml', '<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:r><w:t>jane@</w:t></w:r><w:r><w:t>shop.io</w:t></w:r></w:p></w:document>')
        found, unread = privacy.files(d, privacy.own_words(d)); names = {f.relative_to(d).parts[0] for _, f, _ in found}; self.assertEqual(names, {f.name for f in d.iterdir()} - {'private.txt', 'sound.mp3', 'harmless.txt'}); self.assertEqual([f.name for f in unread], ['sound.mp3'])
        r = run('scan', d); self.assertEqual(r.returncode, 1); self.assertIn('not searched: 1 file(s), 1 x .mp3', r.stdout); self.assertNotIn(key, r.stdout + r.stderr); r = run('scan', d / 'sound.mp3'); self.assertIn('in the files that I can read', r.stdout)
        other = Path(tempfile.mkdtemp()); (other / 'words.txt').write_text('blue lantern\n', encoding='utf-8'); (other / 'a.md').write_text('The Blue  Lantern costs 39.', encoding='utf-8'); self.assertEqual(run('scan', other / 'a.md').returncode, 0); r = run('scan', other / 'a.md', '--private', other / 'words.txt'); self.assertEqual(r.returncode, 1); self.assertIn('1 words from', r.stdout)

    def test_what_cannot_be_read_is_not_called_clean(self):
        d = Path(tempfile.mkdtemp())
        for name in ('broken.mp4', 'broken.png'): (d / name).write_text('no picture', encoding='utf-8'); r = run('scan', d / name); self.assertNotEqual(r.returncode, 0); self.assertNotIn('nothing found', r.stdout); self.assertNotIn('Traceback', r.stderr)
        self.assertIn('not searched: 2 file(s)', run('scan', d).stdout)

    def test_quiet_sound_is_not_text(self):
        """Its small numbers have a zero in every second byte, as letters in UTF-16."""
        with tempfile.TemporaryDirectory() as d:
            for top in (3, 40, 200, 900):
                f = Path(d) / 'a.wav'; wav.write(f, array('h', [int(top * (1 + math.sin(i / 9)) / 2) for i in range(9000)]), 48000); self.assertIsNone(privacy.text_of(f.read_bytes()), top)
        for code in ('utf-8', 'utf-16', 'utf-16-le', 'utf-16-be'): self.assertEqual(privacy.text_of('Grüße, call me:\r\n\t0171 2345678 天'.encode(code)), 'Grüße, call me:\r\n\t0171 2345678 天')

    def test_tesseract_is_found_where_windows_puts_it(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'Tesseract-OCR' / 'tesseract.exe'; f.parent.mkdir(); f.write_text('', encoding='utf-8')
            with mock.patch.object(privacy.shutil, 'which', lambda x: None):
                with mock.patch.dict(privacy.os.environ, {'ProgramFiles': d}): self.assertEqual(privacy.tesseract(), str(f))
                with mock.patch.dict(privacy.os.environ, {'ProgramFiles': d + '/none', 'LOCALAPPDATA': ''}): self.assertEqual(privacy.tesseract(), '')

    def test_covers_start_before_the_text_was_seen(self):
        m = privacy.masks([('x', 5.0, 8.0, [.2, .3, .1, .05])], 8.1); self.assertLessEqual(m[0]['from'], 4); self.assertEqual(m[0]['to'], 8.1); self.assertLess(m[0]['box'][0], .2)


@unittest.skipUnless(FF, 'needs ffmpeg')
class Files(unittest.TestCase):
    def picture(self, movie, t, size=(64, 36)): return subprocess.run([FF, '-v', 'error', '-ss', str(t), '-i', str(movie), '-frames:v', '1', '-vf', f'scale={size[0]}:{size[1]}:flags=area,format=gray', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout

    def test_times(self):
        self.assertEqual([footage.seconds(x) for x in (12, '0:12', '1:02.5', '1:00:01')], [12, 12, 62.5, 3601])
        with self.assertRaises(SystemExit): footage.seconds('soon')

    def test_different_versions_of_ffmpeg(self):
        for number, read in (((6, 1), '-filter_complex_script'), ((8, 0), '-/filter_complex')):
            with mock.patch.object(wav, 'version', return_value=number): self.assertEqual(wav.filters_from('a.txt')[0], read)
        with mock.patch.object(wav, 'version', return_value=(4, 4)), self.assertRaisesRegex(SystemExit, 'has the version 4.4, and 5.1 or newer'): wav.ffmpeg()
        self.assertGreaterEqual(wav.version(), wav.OLDEST)

    def test_one_picture_of_a_video(self):
        d = Path(tempfile.mkdtemp()); ff('-f', 'lavfi', '-i', 'testsrc=s=320x180:r=10:d=2', '-pix_fmt', 'yuv420p', d / 'a.mp4'); r = run('sheet', d / 'a.mp4', '--count', '1', '-o', d / 'a.png'); self.assertEqual(r.returncode, 0, r.stderr); self.assertTrue((d / 'a.png').is_file())

    def test_a_recording_is_cut_by_its_script(self):
        """Second 2 to 3 is a broken-off sentence, and the first sentence was said again at the very end. The picture shows the number of the second as brightness."""
        import passes, sound, wav
        d = Path(tempfile.mkdtemp()); rate = 48000; a = array('h', [0] * (rate * 12)); voice = [(.5, 1.5, 'Hello and welcome to this.'), (2.5, 3.2, 'Now we open the'), (4.0, 5.5, 'Now we open the old file.'), (7.0, 8.0, 'That was all.'), (9.5, 10.5, 'Hello and welcome to this.')]
        for x, y, _ in voice:
            for i in range(int(x * rate), int(y * rate)): a[i] = int(9000 * math.sin(i * .05) * (.6 + .4 * math.sin(i * .0011)))
        wav.write(d / 'a.wav', a, rate); ff('-f', 'lavfi', '-i', "nullsrc=s=320x180:r=30:d=12,geq=lum='16+floor(T)*18':cb=128:cr=128", '-i', d / 'a.wav', '-pix_fmt', 'yuv420p', '-c:a', 'aac', d / 'a.mp4')
        (d / 'script.md').write_text('## One\n\nHello and welcome to this.\n\nNow we open the old file.\n\nThat was all.\n', encoding='utf-8'); real = passes.listen_to

        def heard(b, r, language): ps = passes.pieces(b, r); return ps, [(w, x + (y - x) * k / len(t.split()), x + (y - x) * (k + 1) / len(t.split()), i) for i, ((x, y), (_, _, t)) in enumerate(zip(ps, voice)) for k, w in enumerate(t.split())]
        passes.listen_to = heard
        try: r = sound.by_script(d / 'a.mp4', d / 'b.mp4', d / 'script.md')
        finally: passes.listen_to = real
        seen = [self.picture(d / 'b.mp4', t, (2, 2))[0] for t in (.6, 2.2, 4.6)]; want = [self.picture(d / 'a.mp4', t, (2, 2))[0] for t in (9.9, 4.9, 7.5)]; self.assertLess(max(abs(x - y) for x, y in zip(seen, want)), 10, (seen, want))
        info = footage.probe(d / 'b.mp4'); self.assertAlmostEqual(info['duration'], r['after'], delta=.05); self.assertAlmostEqual(r['after'], 3.5 + 3 * .7, delta=.4); first = r['steps'][1]['words'][0]; self.assertEqual(first[0], 'Now')
        e = sound.frames(d / 'b.mp4'); self.assertLess(max(e[int(first[1] * 100) - 20:int(first[1] * 100) - 6]), -50); self.assertGreater(e[int(first[1] * 100) + 8], -25)                      # the word times fit the new sound

    def test_covered_places_are_covered(self):
        d = Path(tempfile.mkdtemp()); ff('-f', 'lavfi', '-i', 'testsrc=s=640x360:r=10:d=3', '-pix_fmt', 'yuv420p', d / 'a.mp4')
        for how in ('fill', 'blur'):
            r = run('cover', d / 'a.mp4', '--hide', json.dumps([{'from': 1, 'to': 2, 'box': [.25, .25, .5, .5], 'how': how}]), '-o', d / f'{how}.mp4'); self.assertEqual(r.returncode, 0, r.stderr)
            for t, same in ((.2, True), (1.5, False), (2.8, True)):
                a, b = self.picture(d / 'a.mp4', t), self.picture(d / f'{how}.mp4', t); middle = [abs(a[y * 64 + x] - b[y * 64 + x]) for y in range(12, 24) for x in range(20, 44)]; edge = [abs(a[y * 64 + x] - b[y * 64 + x]) for y in range(36) for x in range(12)]
                self.assertLess(max(edge), 12); self.assertTrue(max(middle) < 12 if same else max(middle) > 25, (how, t, max(middle)))

    def test_shorter_pauses_keep_picture_and_sound_together(self):
        d = Path(tempfile.mkdtemp()); tones(d / 'a.wav', [(1, True), (3, False), (1, True), (.4, False), (1, True), (2, False)])
        ff('-f', 'lavfi', '-i', "color=black:s=320x180:r=30:d=6,drawbox=c=white:t=fill:enable='between(t,4,4.999)'", '-i', d / 'a.wav', '-pix_fmt', 'yuv420p', '-c:a', 'aac', d / 'a.mp4'); r = run('tighten', d / 'a.mp4'); self.assertIn('2 pauses', r.stdout, r.stderr)      # the picture ends 2.4 s before the sound, as with real recordings
        info = footage.probe(d / 'a-tight.mp4'); self.assertAlmostEqual(float(info['video']['duration']), float(info['audio']['duration']), delta=.05); self.assertAlmostEqual(info['duration'], 4.1, delta=.15)
        self.assertGreater(max(self.picture(d / 'a-tight.mp4', 1.8)), 200); self.assertLess(max(self.picture(d / 'a-tight.mp4', 1.1)), 40); self.assertLess(max(self.picture(d / 'a-tight.mp4', 2.6)), 40)

    def test_loudness_and_cleaning_without_delay(self):
        d = Path(tempfile.mkdtemp()); tones(d / 'a.wav', [(1, False), (3, True), (1, False), (2, True), (1, False)]); r = run('sound', d / 'a.wav', '--clean'); self.assertEqual(r.returncode, 0, r.stderr); self.assertAlmostEqual(wav.loudness(d / 'a-sound.wav')['lufs'], -16, delta=.7)
        a, rate = wav.read(d / 'a-sound.wav'); e = wav.levels(a, rate); self.assertAlmostEqual(next(i for i, v in enumerate(e) if v > -35) / 100, 1.0, delta=.03); self.assertAlmostEqual(len(a) / rate, 8, delta=.03)

    def test_faults_in_a_finished_video_are_named(self):
        d = Path(tempfile.mkdtemp()); tones(d / 'a.wav', [(2, True), (5, False), (1, True)]); ff('-f', 'lavfi', '-i', 'color=black:s=640x360:r=30:d=8', '-i', d / 'a.wav', '-af', 'pan=stereo|c0=c0|c1=0*c0,volume=-15dB', '-pix_fmt', 'yuv420p', '-c:a', 'aac', d / 'a.mp4'); captions.write(d / 'a.srt', [(1, 9, ['Too long'])])
        r = run('check', d / 'a.mp4', '--for', 'udemy'); self.assertEqual(r.returncode, 1)
        for word in ('360', 'index is at the end', 'black picture', 'loudness', 'one side is much quieter', 'without sound', 'after the end'): self.assertIn(word, r.stdout)

    def test_a_lesson_folder_stands_for_its_video(self):
        d = Path(tempfile.mkdtemp()); r = run('check', d); self.assertNotEqual(r.returncode, 0); self.assertIn('video.py render', r.stderr); self.assertNotIn('Traceback', r.stderr)
        (d / 'build').mkdir(); ff('-f', 'lavfi', '-i', 'testsrc=s=640x360:r=10:d=1', '-pix_fmt', 'yuv420p', d / 'build' / 'lesson.mp4'); self.assertIn('360', run('check', d).stdout)

    def test_a_large_video_without_a_mark_is_read_as_players_do(self):
        self.assertIn('in_color_matrix=bt709', footage.as_jpg({'height': 1080})); self.assertIn('in_color_matrix=auto', footage.as_jpg({'height': 1080, 'color_space': 'bt709'})); self.assertIn('in_color_matrix=auto', footage.as_jpg({'height': 480}))

    def test_a_mono_voice_keeps_its_loudness(self):
        d = Path(tempfile.mkdtemp()); tones(d / 'a.wav', [(4, True)]); wav.master(d / 'a.wav', d / 'b.wav', -16); ff('-i', d / 'b.wav', '-af', footage.both_sides(d / 'b.wav'), d / 'c.wav'); self.assertAlmostEqual(wav.loudness(d / 'c.wav')['lufs'], -16, delta=.6)


SLIDES = '<section class="slide title"><h1>One</h1><p class="lead" data-step="2">Later</p></section>\n<section class="slide screen"><h2>Two</h2><div class="shot" data-clip="demo"></div></section>\n<section class="slide"><h2>Three</h2><ul class="points"><li data-step="1">First point</li></ul></section>'
SCRIPT = '---\ntitle: Test; with = signs\n---\n\n## One\n\nThis is the first step.\n\nAnd this is the second.\n\n## Two\n\nHere you see a recording.\n\n## Three\n\nThat was all for today.\n'


@unittest.skipUnless(FF and chrome.find(), 'needs ffmpeg and Chrome')
class Rendering(unittest.TestCase):
    def test_a_lesson_from_folder_to_video(self):
        d = lesson(SLIDES, SCRIPT); (d / 'footage').mkdir(); ff('-f', 'lavfi', '-i', 'color=0xC02020:s=1280x720:r=30:d=4', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', d / 'footage' / 'a.mp4'); (d / 'footage.json').write_text(json.dumps({'demo': {'file': 'footage/a.mp4', 'about': 'A red screen'}}), encoding='utf-8')
        r = run('render', d, '--draft', '--size', '720'); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); movie = d / 'build' / 'lesson.mp4'; info = footage.probe(movie); long = Lesson(d).duration
        self.assertEqual(footage.size(info), (1280, 720)); self.assertEqual(int(info['video']['nb_frames']), round(long * 30)); self.assertAlmostEqual(float(info['audio']['duration']), long, delta=.05); self.assertTrue(qa.fast_start(movie))
        s = Lesson(d).scenes[1]; raw = subprocess.run([FF, '-v', 'error', '-ss', str(s['start'] + 1.2), '-i', str(movie), '-frames:v', '1', '-vf', 'crop=20:20:640:380,scale=1:1,format=rgb24', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout; self.assertTrue(all(abs(a - b) < 14 for a, b in zip(raw, (0xC0, 0x20, 0x20))), list(raw))
        for name in ('lesson.srt', 'lesson.vtt', 'transcript.md'): self.assertTrue((d / 'build' / name).is_file(), name)
        again = run('render', d, '--draft', '--size', '720'); self.assertIn(' 0 pictures taken', again.stdout); (d / 'slides.html').write_text(SLIDES.replace('First point', 'Another point'), encoding='utf-8'); third = run('render', d, '--draft', '--size', '720')
        n, kept = map(int, re.search(r'(\d+) pictures taken, (\d+) reused', third.stdout).groups()); self.assertTrue(0 < n < kept, third.stdout)

    def test_colours_survive_from_the_page_to_the_video(self):
        """A page is recorded, shown on a slide and rendered. Nothing may become greenish on the way."""
        d = lesson('<section class="slide screen"><h2>Page</h2><div class="shot" data-clip="page"></div></section>', '## One\n\nHere you see the page.\n'); (d / 'demos').mkdir(); (d / 'demos' / 'page.txt').write_text('open ../index.html\nstep 1\nwait 1\n', encoding='utf-8')
        (d / 'index.html').write_text('<!doctype html><style>*{margin:0}i{display:block;height:50vh;background:#f7f7f4}i+i{background:#1746a2}</style><i></i><i></i>', encoding='utf-8')
        r = subprocess.run([sys.executable, str(ROOT / 'skills' / 'screen-recording' / 'scripts' / 'record.py'), 'browser', str(d / 'demos' / 'page.txt')], capture_output=True, encoding='utf-8', errors='replace', timeout=100); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); r = run('render', d, '--size', '720'); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        exact = 'scale=in_color_matrix=bt709:in_range=tv:flags=accurate_rnd+full_chroma_int+full_chroma_inp,format=rgb24'
        for movie, t, places in ((d / 'footage' / 'page.mp4', .5, ((900, 200), (900, 900))), (d / 'build' / 'lesson.mp4', 1.2, ((640, 260), (640, 520)))):
            for (x, y), want in zip(places, ((0xf7, 0xf7, 0xf4), (0x17, 0x46, 0xa2))):
                got = subprocess.run([FF, '-v', 'error', '-ss', str(t), '-i', str(movie), '-frames:v', '1', '-vf', f'crop=8:8:{x}:{y},{exact}', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout[:3]; self.assertLess(max(abs(a - b) for a, b in zip(got, want)), 5, (movie.name, tuple(got), want))

    def test_the_overview_shows_the_real_colours(self):
        """Agents and people judge a video by this picture. With new versions of ffmpeg, a red became darker in it."""
        import sheet
        d = Path(tempfile.mkdtemp()); ff('-f', 'lavfi', '-i', 'color=c=0xE02020:s=1280x720:r=10:d=1', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_range', 'tv', d / 'red.mp4'); (d / 'a.jpg').write_bytes(sheet.moments(d / 'red.mp4', 0, 1, 1)[0][1])
        got = subprocess.run([FF, '-v', 'error', '-i', str(d / 'a.jpg'), '-vf', 'crop=8:8:200:200,scale=in_color_matrix=bt601:in_range=full:flags=accurate_rnd+full_chroma_int+full_chroma_inp,format=rgb24', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout[:3]; self.assertLess(max(abs(x - y) for x, y in zip(got, (0xe0, 0x20, 0x20))), 6, tuple(got))

    def test_a_short_has_its_shape_and_its_part_of_the_voice(self):
        d = lesson(SLIDES.replace('screen"', '"').replace('<div class="shot" data-clip="demo"></div>', '<p>Text</p>'), SCRIPT); r = run('short', d, '--scenes', '1,3', '--draft'); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); info = footage.probe(d / 'build' / 'short-1+3.mp4'); s = Lesson(d).scenes
        self.assertEqual(footage.size(info), (1080, 1920)); self.assertAlmostEqual(info['duration'], s[0]['duration'] + s[2]['duration'], delta=.08); words = ' '.join(' '.join(l) for _, _, l in captions.read(d / 'build' / 'short-1+3.srt')); self.assertEqual(words, 'This is the first step. And this is the second. That was all for today.')

    def test_nothing_else_in_the_folder_is_touched(self):
        """Also with a name that is hard for ffmpeg and for a browser."""
        d = lesson(SLIDES.replace('screen"', '"').replace('<div class="shot" data-clip="demo"></div>', '<p>Text</p>'), SCRIPT); d = d.rename(d.with_name(d.name + " Anna's 100% test" + ('' if os.name == 'nt' else '?'))); mine = {'lesson.mp4': b'my own cut', 'render.mp4': b'mine', 'render.html': b'mine', 'render/keep.txt': b'mine', 'frames/notes.txt': b'mine'}
        for name, raw in mine.items(): (d / 'build' / name).parent.mkdir(exist_ok=True); (d / 'build' / name).write_bytes(raw)
        r = run('render', d, '--draft', '--size', '720'); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertIn('lesson.old.mp4', r.stdout); self.assertEqual((d / 'build' / 'lesson.old.mp4').read_bytes(), b'my own cut'); self.assertGreater(footage.probe(d / 'build' / 'lesson.mp4')['duration'], 3)
        for name in list(mine)[1:]: self.assertEqual((d / 'build' / name).read_bytes(), b'mine', name)
        r = run('render', d, '--draft', '--size', '720'); self.assertNotIn('.old', r.stdout); self.assertEqual([x.name for x in (d / 'build').iterdir() if re.match(r'\.?render-|.*\.old\d', x.name)], [])                      # nothing stays behind, and its own video is simply replaced

    def test_the_lesson_remembers_what_the_video_was_made_from(self):
        """Captions in the picture are part of the video and not of the lesson. What changes while the video is made is not in it."""
        d = lesson(SLIDES.replace('screen"', '"').replace('<div class="shot" data-clip="demo"></div>', '<p>Text</p>'), SCRIPT); r = run('render', d, '--draft', '--size', '720', '--burn'); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); x = Lesson(d); self.assertEqual(x.made_from('lesson.mp4'), x.mark())
        f = d / 'slides.html'; old = f.read_text(encoding='utf-8'); real = render.shoot

        def slow(*args): f.write_text(old.replace('<p>Text</p>', '<p>Other text</p>'), encoding='utf-8'); return real(*args)
        with mock.patch.object(render, 'shoot', slow): x = Lesson(d); shutil.rmtree(d / 'build' / 'frames'); render.render(x, d / 'build' / 'lesson.mp4', 720, 30, draft=True, tell=lambda t: None)
        x = Lesson(d); self.assertNotEqual(x.made_from('lesson.mp4'), x.mark()); (d / 'build' / 'made.json').write_text('{"half', encoding='utf-8'); self.assertEqual(files.made(d / 'build' / 'made.json'), {})

    def test_a_lesson_with_holes_in_the_voice_is_not_rendered(self):
        d = lesson(SLIDES, SCRIPT); f = d / 'build' / 'narration.json'; n = json.loads(f.read_text(encoding='utf-8')); n['problems'] = [{'step': '1.2', 'problem': 'no recording'}]; f.write_text(json.dumps(n), encoding='utf-8'); r = run('render', d); self.assertNotEqual(r.returncode, 0); self.assertIn('no recording yet for step 1.2', r.stderr); self.assertFalse((d / 'build' / 'lesson.mp4').exists())

    def test_missing_narration_is_explained(self):
        d = Path(tempfile.mkdtemp()); (d / 'script.md').write_text(SCRIPT, encoding='utf-8'); (d / 'slides.html').write_text(SLIDES, encoding='utf-8'); r = run('render', d); self.assertNotEqual(r.returncode, 0); self.assertIn('voice.py speak', r.stderr); self.assertNotIn('Traceback', r.stderr)

    def test_frames_that_matter(self): self.assertEqual(render.wanted([[.1, .2], [5, 5]], [.5], 30, 30), [0, 3, 4, 5, 6, 15])


if __name__ == '__main__': unittest.main()
