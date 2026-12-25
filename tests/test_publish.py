"""Tests for the publish-video skill. They make their own small videos. The ones that need ffmpeg or Chrome are skipped where these are missing."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'skills' / s / 'scripts') for s in ('publish-video', 'edit-video', 'slides', 'voiceover')]
import captions
import chrome
import footage

RUN = ROOT / 'skills' / 'publish-video' / 'scripts' / 'publish.py'
FF = shutil.which('ffmpeg')


def run(*args): return subprocess.run([sys.executable, str(RUN), *map(str, args)], capture_output=True, encoding='utf-8', errors='replace', timeout=100)
def folder(**files):
    d = Path(tempfile.mkdtemp())
    for name, text in files.items(): (d / name.replace('__', '.')).write_text(text, encoding='utf-8')
    return d


def movie(d, name='a video.mp4', seconds=6, size='640x360', sound=True, chapters=()):
    """A small video with captions beside it, and chapters inside it."""
    f = d / name; marks = d / 'marks.txt'; marks.write_text(';FFMETADATA1\n' + ''.join(f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={a * 1000}\nEND={b * 1000}\ntitle={t}\n' for a, b, t in chapters), encoding='utf-8')
    subprocess.run([FF, '-v', 'error', '-y', '-f', 'lavfi', '-i', f'testsrc=s={size}:r=25:d={seconds}', *(['-f', 'lavfi', '-i', f'sine=f=300:d={seconds}'] if sound else []), '-f', 'ffmetadata', '-i', str(marks), '-map_metadata', '2' if sound else '1', '-pix_fmt', 'yuv420p', *(['-c:a', 'aac'] if sound else []), '-g', '25', str(f)], check=True)
    captions.write(f.with_suffix('.srt'), [(.5, 2, ['First words']), (2.5, 5, ['and a < b & c'])]); return f


PUBLISH = '---\ntitle: Set up a broker in five minutes\nsearch: broker setup\ntags: broker, set up a broker\nhashtags: networking\nai: the narration is an AI copy of my own voice\n---\nSet up your first broker. A broker setup in five minutes.\n'


class Texts(unittest.TestCase):
    def youtube(self, text, script='## One\n\nHello there.\n'): d = folder(publish__md=text, script__md=script); r = run('text', d); return r, (d / 'build' / 'youtube.md').read_text(encoding='utf-8') if (d / 'build' / 'youtube.md').is_file() else ''

    def test_a_good_text_passes_and_says_what_ai_made(self):
        r, text = self.youtube(PUBLISH); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertNotIn('FIX', r.stdout); self.assertNotIn('LOOK', r.stdout); self.assertIn('Made with the help of AI: the narration is an AI copy of my own voice.', text); self.assertIn('#networking', text)

    def test_what_youtube_refuses_is_found(self):
        long = PUBLISH.replace('Set up a broker in five minutes', 'x' * 101 + ' <b>'); r, _ = self.youtube(long + 'word ' * 1200); self.assertEqual(r.returncode, 1)
        for what in ('100 are allowed', 'does not accept < and >', '5000 are allowed', '"broker" and "setup"'.split(' and ')[0]): self.assertIn(what, r.stdout)
        r, _ = self.youtube(PUBLISH.replace('hashtags: networking', 'hashtags: ' + ' '.join(f't{i}' for i in range(61))).replace('tags: broker, set up a broker', 'tags: ' + ', '.join(f'a long tag number {i}' for i in range(30)))); self.assertIn('ignores all of them', r.stdout); self.assertIn('500 are allowed', r.stdout)

    def test_the_first_run_writes_a_form(self):
        d = folder(script__md='## One\n\nHello there.\n'); r = run('text', d); self.assertEqual(r.returncode, 0); self.assertIn('title:', (d / 'publish.md').read_text(encoding='utf-8')); self.assertIn('still in publish.md', run('text', d).stdout)

    def test_a_text_that_was_improved_by_hand_is_kept(self):
        d = folder(publish__md=PUBLISH, script__md='## One\n\nHello there.\n'); f = d / 'build' / 'youtube.md'; run('text', d); run('text', d); self.assertFalse((d / 'build' / 'youtube.old.md').exists()); f.write_text('my better text', encoding='utf-8'); run('text', d); self.assertEqual((d / 'build' / 'youtube.old.md').read_text(encoding='utf-8'), 'my better text'); self.assertIn('# Title', f.read_text(encoding='utf-8'))

    def test_the_form_knows_who_spoke(self):
        for voice, line in (('system / system / Samantha', 'ai: the narration is a computer voice\n'), ('gemini / x / Charon', 'ai: the narration is an AI voice\n'), ('own recording', 'ai: \n')):
            d = folder(script__md='## One\n\nHello there.\n'); (d / 'build').mkdir(); (d / 'build' / 'narration.json').write_text(json.dumps({'title': 'x', 'made_from': 'x', 'voice': voice, 'duration': 5, 'scenes': [{'title': 'One', 'start': 0, 'end': 5, 'steps': [{'id': '1.1', 'text': 'Hello there.', 'start': 0, 'end': 5, 'words': []}]}]}), encoding='utf-8')
            run('text', d); self.assertIn(line, (d / 'publish.md').read_text(encoding='utf-8'))

    def test_a_course_page(self):
        goals = '\n'.join(f'- Build part {i} of the project' for i in range(4)); text = f'---\ntitle: Learn brokers\nsubtitle: From the first message to a finished project\n---\n## Goals\n{goals}\n\n## Requirements\n- A computer\n\n## Audience\n- Makers\n\n## Description\n' + 'word ' * 201 + 'This course contains the use of artificial intelligence.\n'
        d = folder(landing__md=text); r = run('text', d / 'landing.md', '--for', 'udemy'); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertIn('nothing to fix', r.stdout)
        bad = text.replace('Learn brokers', 'x' * 61).replace('- Build part 0 of the project\n', '').replace('- Build part 1', '- Understand part 1').replace('word word', 'https://example.com', 1).replace('artificial intelligence', 'tools'); (d / 'landing.md').write_text(bad, encoding='utf-8'); r = run('text', d, '--for', 'udemy'); self.assertEqual(r.returncode, 1)
        for what in ('60 are allowed', 'at least 4 goals', 'say what people can do', 'does not allow links', 'Udemy wants to read that'): self.assertIn(what, r.stdout)
        new = folder(); r = run('text', new / 'landing.md', '--for', 'udemy'); self.assertEqual(r.returncode, 0, r.stderr); self.assertTrue((new / 'landing.md').is_file())


@unittest.skipUnless(FF, 'needs ffmpeg')
class Files(unittest.TestCase):
    def test_a_web_page_with_data_for_search_engines(self):
        d = folder(); f = movie(d, chapters=((0, 3, 'Start "here"'), (3, 6, 'End'))); r = run('page', f, '--title', 'Tags </script> & "quotes"', '--url', 'https://example.com/a', '--date', '2026-12-31T09:00:00+01:00'); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); page = (d / 'web' / 'index.html').read_text(encoding='utf-8')
        found = re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S); self.assertEqual(len(found), 1); data = json.loads(found[0]); self.assertEqual(data['name'], 'Tags </script> & "quotes"'); self.assertEqual((data['@type'], data['duration'], data['uploadDate'], data['contentUrl']), ('VideoObject', 'PT0H0M6S', '2026-12-31T09:00:00+01:00', 'https://example.com/a/video.mp4'))
        self.assertEqual([(c['name'], c['startOffset'], c['endOffset'], c['url']) for c in data['hasPart']], [('Start "here"', 0, 3, 'https://example.com/a/?t=0'), ('End', 3, 6, 'https://example.com/a/?t=3')]); self.assertNotIn('{{', page); self.assertIn('Tags &lt;/script&gt; &amp;', page); self.assertIn('a &lt; b &amp; c', page)
        for name in ('video.mp4', 'poster.jpg', 'captions.vtt'): self.assertGreater((d / 'web' / name).stat().st_size, 20)
        self.assertTrue((d / 'web' / 'captions.vtt').read_text(encoding='utf-8').startswith('WEBVTT'))

    def test_a_stream_in_several_qualities(self):
        for sound in (True, False):
            d = folder(); f = movie(d, seconds=5, size='1280x720', sound=sound); r = run('stream', f); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); master = (d / 'stream' / 'master.m3u8').read_text(encoding='utf-8'); self.assertEqual(re.findall(r'RESOLUTION=\d+x(\d+)', master), ['720', '480', '360']); self.assertEqual('TYPE=AUDIO' in master, sound); self.assertIn('TYPE=SUBTITLES', master)
            for line in master.splitlines():
                if line and not line.startswith('#'): self.assertTrue((d / 'stream' / line).is_file(), line)
            kinds = [s['codec_type'] for s in json.loads(subprocess.run([shutil.which('ffprobe'), '-v', 'error', '-show_streams', '-of', 'json', str(d / 'stream' / 'master.m3u8')], capture_output=True, encoding='utf-8', errors='replace').stdout)['streams']]; self.assertEqual(kinds.count('video'), 3); self.assertEqual(kinds.count('audio') > 0, sound)
        other = folder(keep__txt='mine'); r = run('stream', f, '-o', other); self.assertNotEqual(r.returncode, 0); self.assertTrue((other / 'keep.txt').is_file())

    def test_nothing_of_somebody_else_is_replaced(self):
        d = folder(); f = movie(d, 'talk.mp4', 3); site = folder(index__html='<h1>My shop</h1>', poster__jpg='mine'); r = run('page', f, '-o', site); self.assertNotEqual(r.returncode, 0); self.assertIn('another page', r.stderr); self.assertEqual({x.name: x.read_text(encoding='utf-8') for x in site.iterdir()}, {'index.html': '<h1>My shop</h1>', 'poster.jpg': 'mine'})
        (site / 'index.html').unlink(); r = run('page', f, '-o', site); self.assertNotEqual(r.returncode, 0); self.assertIn('already holds poster.jpg', r.stderr); self.assertEqual((site / 'poster.jpg').read_text(encoding='utf-8'), 'mine')
        web = d / 'web'; self.assertEqual(run('page', f, '-o', web).returncode, 0); self.assertEqual(run('page', f, '-o', web, '--title', 'New').returncode, 0); names = {'index.html', 'video.mp4', 'poster.jpg', 'captions.vtt'}; self.assertEqual({x.name for x in web.iterdir()}, names)                      # its own page is simply replaced
        i = web / 'index.html'; i.write_text(i.read_text(encoding='utf-8').replace('<main>', '<main><!-- my words -->'), encoding='utf-8'); r = run('page', f, '-o', web); self.assertEqual(r.returncode, 0, r.stderr); self.assertIn('my words', (web / 'index.old.html').read_text(encoding='utf-8')); self.assertNotIn('my words', i.read_text(encoding='utf-8'))
        beside = folder(); movie(beside, 'video.mp4', 3); size = (beside / 'video.mp4').stat().st_size; r = run('page', beside / 'video.mp4', '-o', beside); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertEqual((beside / 'video.mp4').stat().st_size, size)                      # the page may stand beside its video

    def test_only_an_older_stream_makes_room(self):
        d = folder(); f = movie(d, 'talk.mp4', 3); s = d / 'stream'; self.assertEqual(run('stream', f).returncode, 0); r = run('stream', f); self.assertEqual(r.returncode, 0, r.stderr); (s / 'photos').mkdir(); (s / 'photos' / 'me.jpg').write_text('mine', encoding='utf-8'); before = sorted(s.rglob('*')); r = run('stream', f); self.assertNotEqual(r.returncode, 0); self.assertIn('holds other files', r.stderr); self.assertEqual(sorted(s.rglob('*')), before)
        other = folder(master__m3u8='#EXTM3U\n'); r = run('stream', f, '-o', other); self.assertNotEqual(r.returncode, 0); self.assertEqual((other / 'master.m3u8').read_text(encoding='utf-8'), '#EXTM3U\n')

    def test_a_course_package_is_complete(self):
        d = folder(); a, b = movie(d, 'one & only.mp4', 3), movie(d, 'two.mp4', 3); r = run('scorm', a, b, '--title', 'My course', '-o', d / 'c.zip'); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); z = zipfile.ZipFile(d / 'c.zip'); names = z.namelist(); self.assertIn('imsmanifest.xml', names); ns = {'i': 'http://www.imsproject.org/xsd/imscp_rootv1p1p2'}; x = ElementTree.fromstring(z.read('imsmanifest.xml'))
        self.assertEqual([t.text for t in x.findall('.//i:item/i:title', ns)], ['one & only', 'two']); self.assertEqual({f.get('href') for f in x.findall('.//i:file', ns)}, set(names) - {'imsmanifest.xml'}); self.assertEqual({i.get('identifierref') for i in x.findall('.//i:item', ns)}, {r.get('identifier') for r in x.findall('.//i:resource', ns)})


PLATFORM = '''<!doctype html><script>window.data = {}; window.log = []; const say = w => () => (log.push(w), 'true');
window.API = {LMSInitialize: say('begin'), LMSFinish: say('end'), LMSCommit: say('save'), LMSGetValue: k => data[k] || '', LMSSetValue: (k, v) => { if (typeof v !== 'string') throw 'not a string'; data[k] = v; return 'true'; }, LMSGetLastError: () => '0', LMSGetErrorString: () => '', LMSGetDiagnostic: () => ''};
</script><iframe id="f" src="01/index.html" width="900" height="600"></iframe>'''


@unittest.skipUnless(FF and chrome.find(), 'needs ffmpeg and Chrome')
class InTheBrowser(unittest.TestCase):
    def test_a_learning_platform_hears_what_was_watched(self):
        d = folder(); r = run('scorm', movie(d, seconds=20), '-o', d / 'c.zip'); self.assertEqual(r.returncode, 0, r.stderr); zipfile.ZipFile(d / 'c.zip').extractall(d / 'p'); (d / 'p' / 'platform.html').write_text(PLATFORM, encoding='utf-8'); v = 'f.contentDocument.querySelector("video")'; ready = f'f.contentDocument && {v} && {v}.readyState > 0'
        with chrome.Page(1000, 700) as page:
            def until(what, long=12):
                end = time.time() + long
                while time.time() < end:
                    if page.run(what): return True
                    time.sleep(.1)
                return False
            page.open(str(d / 'p' / 'platform.html'), ready); self.assertEqual(page.run('data["cmi.core.lesson_status"]'), 'incomplete')
            page.run(f'{v}.muted = true; {v}.currentTime = 15; {v}.play()'); self.assertTrue(until(f'{v}.currentTime > 16')); page.run(f'{v}.pause()'); self.assertTrue(until('+data["cmi.core.lesson_location"] > 14')); self.assertEqual(page.run('data["cmi.core.lesson_status"]'), 'incomplete')      # jumping to the end is not watching
            page.run('f.src = "about:blank"'); self.assertTrue(until('log.includes("end")')); self.assertRegex(page.run('data["cmi.core.session_time"]'), r'^\d{4}:\d\d:\d\d$')
            page.run('f.src = "01/index.html"'); self.assertTrue(until(f'{ready} && {v}.currentTime > 14 || +data["cmi.core.lesson_location"] >= 15')); self.assertTrue(until(ready)); page.run(f'{v}.muted = true; {v}.currentTime = 0; {v}.playbackRate = 4; {v}.play()')
            self.assertTrue(until('data["cmi.core.lesson_status"] === "completed"', 20), page.run('JSON.stringify(data)')); self.assertEqual(page.errors, [])

    def test_thumbnails(self):
        good = '<!-- theme: THEME --><section class="slide thumb side"><h1>Stop <em>guessing</em></h1><svg data-icon="search"></svg></section><section class="slide thumb versus"><div><svg data-icon="cross"></svg><h1>Old</h1></div><div><svg data-icon="check"></svg><h1>New</h1></div><b class="vs">vs</b></section><section class="slide thumb side strong"><h1 class="long">Your <em>first</em> broker</h1><svg data-icon="server"></svg></section><section class="slide thumb side dark"><h1 class="long">Your <em>first</em> broker</h1><svg data-icon="server"></svg></section>'
        for theme in ('daylight', 'night', 'chalk', 'print'):
            d = folder(thumbnail__html=good.replace('THEME', theme)); r = run('thumbnail', d); self.assertEqual(r.returncode, 0, theme + r.stdout + r.stderr); self.assertNotIn('FIX', r.stdout); self.assertNotIn('LOOK', r.stdout, theme)
        for name, size in (('thumbnail-1.png', (3840, 2160)), ('thumbnail-4.jpg', (1280, 720))): self.assertEqual(footage.size(footage.probe(d / 'build' / name)), size); self.assertLess((d / 'build' / name).stat().st_size, 2_000_000)
        d = folder(thumbnail__html='<section class="slide thumb side"><h1>Everything you will ever need to know about brokers</h1><svg data-icon="search"></svg></section><section class="slide thumb side"><h1 style="color:#cfd6e2">Pale <span style="font-size:40px">tiny</span></h1><p style="position:absolute;right:20px;bottom:10px">corner</p></section>'); r = run('thumbnail', d); self.assertEqual(r.returncode, 1)
        for what in ('9 words', 'contrast', 'px high on a phone', 'running time'): self.assertIn(what, r.stdout)
        new = folder(); r = run('thumbnail', new); self.assertEqual(r.returncode, 0); self.assertIn('fill in', r.stdout); self.assertIn('"..." is still', run('thumbnail', new).stdout)


if __name__ == '__main__': unittest.main()
