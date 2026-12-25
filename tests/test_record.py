"""Tests for the screen-recording skill. A small website of its own is recorded. The parts that need ffmpeg or Chrome are skipped where these are missing."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'skills' / s / 'scripts') for s in ('screen-recording', 'edit-video', 'slides', 'voiceover')]
import chrome
import footage
import record

RUN = ROOT / 'skills' / 'screen-recording' / 'scripts' / 'record.py'
FF = shutil.which('ffmpeg')
SITE = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Test</title><style>body{margin:0;font:20px sans-serif;background:#fff}#move{width:40px;height:40px;background:#f00;animation:m 10s linear}@keyframes m{to{transform:translateX(1000px)}}
#late{display:none}.gap{height:1500px}#secret{position:fixed;left:900px;top:20px;width:200px;height:40px;background:#fff;color:#00f}</style><div id="move"></div><div id="secret">Mrs Private</div>
<label for="n">Your name</label> <input id="n"><button id="b">Say hello</button><button onclick="window.second=1">Same</button><button onclick="window.second=2">Same</button><p id="late"></p><div class="gap"></div><a href="#x" id="down" onclick="window.low=scrollY;return false">Far below</a><div class="gap"></div>
<script>window.t0=Date.now();window.ticks=0;setInterval(()=>ticks++,100);b.onclick=()=>setTimeout(()=>{late.textContent='Hello '+n.value;late.style.display='block'},3000)</script></html>'''


# Everything private on this page is pure magenta, everything else is green or grey.
PRIVATE = '''<!doctype html><html lang="en"><meta charset="utf-8"><title>Ada Lovelace</title><style>body{margin:20px;font:20px sans-serif;background:#fff;color:#0a0}.s,.s *,.pic::after{color:#f0f}.pic::after{content:"secret";position:absolute;left:700px}td{padding:4px}input,select{font:20px sans-serif}::placeholder{color:#f0f}</style>
<script>window.about = "Ada Lovelace"</script><p id="shown">This may be seen</p><p>From <span class="s"><b>Ada</b> <i>Lovelace</i></span></p><div class="pic" style="width:90px;height:30px;background:#f0f"></div>
<img class="pic" width="90" height="30" src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='90' height='30'%3E%3Crect width='90' height='30' fill='%23f0f'/%3E%3C/svg%3E"><canvas class="pic" id="c" width="90" height="30"></canvas>
<div id="open"></div><div id="closed"></div><p><input class="s" id="typed"> <select class="s"><option>Bob</option><option selected>Ada Lovelace</option></select> <input placeholder="Ada Lovelace"></p><table><tr class="s"><td>Ada</td><td>Lovelace</td></tr></table>
<iframe src="inner.html" width="300" height="50"></iframe><iframe src="OTHER/inner.html" width="300" height="50"></iframe><p class="s" id="late"></p>
<script>c.getContext('2d').fillStyle='#f0f';c.getContext('2d').fillRect(0,0,90,30);for(const [e,mode] of [[open_,'open'],[closed_,'closed']])e.attachShadow({mode}).innerHTML='<p>Inside: <span style="color:#f0f">Ada Lovelace</span></p>';
setTimeout(()=>late.textContent='Later came ADA  LOVELACE',500);setTimeout(()=>typed.value='ada lovelace',900)</script></html>'''.replace('id="open"', 'id="open_"').replace('id="closed"', 'id="closed_"')


def run(*args, **env): return subprocess.run([sys.executable, str(RUN), *map(str, args)], capture_output=True, encoding='utf-8', errors='replace', timeout=100, env={**os.environ, **env})


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_): pass


class Commands(unittest.TestCase):
    def test_a_demo_is_read_and_mistakes_are_named(self):
        d = Path(tempfile.mkdtemp()); f = d / 'a.txt'; f.write_text('# a comment\nopen index.html\n\ntype "Your name" "Ada \\"L\\""\nclick #menu li:nth-child(2)\n', encoding='utf-8'); self.assertEqual([(n, a) for n, a, _ in record.read(f)], [(2, 'open'), (4, 'type'), (5, 'click')]); self.assertEqual(record.target('"Edit#2"'), {'text': 'Edit', 'nth': 2}); self.assertEqual(record.target('#menu li:nth-child(2)'), {'css': '#menu li:nth-child(2)'})
        for text, what in (('open x\nklick "A"', 'line 2: "klick" is not known'), ('click "A"', 'begins with "open"'), ('open x\ntype #a ada', 'in quotes'), ('open x\nclick', 'needs something'), ('size big\nopen x', '1280x720'), ('remove "Ada"\nopen x', 'needs a CSS selector')):
            f.write_text(text, encoding='utf-8')
            with self.assertRaises(SystemExit) as e: record.read(f)
            self.assertIn(what, str(e.exception))

    def test_output_as_it_stands_on_the_screen(self): self.assertEqual(record.settle('\x1b[1;32mok\x1b[0m\r\n 10%\r 50%\rdone\nab\bc\n\x1b]0;title\x07end  \n\n'), 'ok\ndone\nac\nend\n')

    @unittest.skipIf(os.name == 'nt', 'uses a Unix shell')
    def test_real_output_is_kept_and_compared(self):
        d = Path(tempfile.mkdtemp()); out = d / 'run' / 'a.txt'; address = '.'.join(['81', '2', '69', '142']); (d / 'state').write_text('version one\n', encoding='utf-8'); command = f'cat "{d}/state"; date'; r = run('run', command, '-o', out); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertTrue(out.read_text(encoding='utf-8').startswith('version one\n'))
        self.assertIn('Add --yes', run('again', d / 'run').stdout); r = run('again', d / 'run', '--yes'); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)                      # another time of day is no change
        (d / 'state').write_text(f'version two from {address}\n', encoding='utf-8'); r = run('again', d / 'run', '--yes', '--keep'); self.assertEqual(r.returncode, 1); self.assertIn('+version two', r.stdout); self.assertIn('not kept', r.stdout); self.assertNotIn(address, out.read_text(encoding='utf-8'))
        r = run('again', d / 'run', '--yes', '--keep', '--replace', address + '=192.0.2.1'); self.assertIn('version two from 192.0.2.1', out.read_text(encoding='utf-8')); r = run('run', f'cat "{d}/state"', '-o', out); self.assertEqual(r.returncode, 1); self.assertIn('public IP address', r.stdout)
        r = run('run', 'echo --password hunter2hunter2', '-o', d / 'run' / 'b.txt'); self.assertNotEqual(r.returncode, 0); self.assertFalse('hunter2' in (d / 'run' / 'commands.json').read_text(encoding='utf-8'))


@unittest.skipUnless(FF and chrome.find(), 'needs ffmpeg and Chrome')
class Browser(unittest.TestCase):
    def pixel(self, movie, t, x, y): return tuple(subprocess.run([FF, '-v', 'error', '-ss', f'{t:.3f}', '-i', str(movie), '-frames:v', '1', '-vf', f'crop=6:6:{x}:{y},scale=1:1:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout[:3])

    def test_a_demo_becomes_a_smooth_recording(self):
        d = Path(tempfile.mkdtemp()); (d / 'index.html').write_text(SITE, encoding='utf-8'); f = d / 'demo.txt'; f.write_text('hide #secret\nopen index.html\nstep 1\ntype "Your name" env:WHO\nclick "Say hello"\nwait "Hello Ada"\nstep 2\nclick "Same#2"\nclick "Far below"\n', encoding='utf-8'); os.environ['WHO'] = 'Ada'; demo = record.Demo(f, d / 'a.mp4')
        try:
            demo.play(); page = demo.page; self.assertEqual(page.run('[n.value, late.textContent, window.second, window.low > 500, document.activeElement.id]'), ['Ada', 'Hello Ada', 2, True, 'down']); shown = page.run('Date.now() - t0') / 1000; self.assertAlmostEqual(page.run('ticks') / 10, shown, delta=.2)
        finally: bad = demo.close()
        self.assertEqual(bad, 0); info = footage.probe(d / 'a.mp4'); long = info['duration']; self.assertEqual(footage.size(info), (1920, 1080)); self.assertEqual(int(info['video']['nb_frames']), demo.count); self.assertLess(long, shown - 1)                      # three seconds of waiting became one
        self.assertEqual([s for s, _ in demo.marks], [1, 2]); red = lambda t, x: self.pixel(d / 'a.mp4', t, x, 30)[1] < 60 < 200 < self.pixel(d / 'a.mp4', t, x, 30)[0]
        for t in (0, long / 3): r, g, b = self.pixel(d / 'a.mp4', t, 1450, 60); self.assertLess(max(r, g, b) - min(r, g, b), 40, 'the covered text can be seen')
        a, b = (next(x for x in range(0, 1900, 6) if red(t, x)) for t in (.2, 1.2)); self.assertAlmostEqual(b - a, 150, delta=12)                      # 100 px a second in the page are 150 px of the video

    def test_private_things_are_covered_wherever_they_are(self):
        d = Path(tempfile.mkdtemp()); server = ThreadingHTTPServer(('127.0.0.1', 0), lambda *a: Quiet(*a, directory=str(d))); threading.Thread(target=server.serve_forever, daemon=True).start(); port = server.server_address[1]
        (d / 'index.html').write_text(PRIVATE.replace('OTHER', f'http://localhost:{port}'), encoding='utf-8'); (d / 'inner.html').write_text('<!doctype html><body style="font:18px sans-serif;color:#0a0">Of <span style="color:#f0f">Ada Lovelace</span>', encoding='utf-8')
        try:
            for name, covers, wrong in (('open', '', None), ('covered', 'hide "Ada Lovelace"\nhide .pic\n', 0), ('useless', 'hide "Ada Lovelace"\nhide .pic\nhide .nowhere\nremove .banner\n', 1)):
                (d / f'{name}.txt').write_text(f'size 900x620\n{covers}open http://127.0.0.1:{port}/index.html\nwait 1.2\n', encoding='utf-8'); r = run('browser', d / f'{name}.txt', '-o', d / f'{name}.mp4', '--scale', '1'); self.assertEqual(r.returncode, wrong or 0, r.stdout + r.stderr); raw = subprocess.run([FF, '-v', 'error', '-i', str(d / f'{name}.mp4'), '-vf', 'fps=5,scale=450:-1:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
                reds, greens, blues = raw[::3], raw[1::3], raw[2::3]; pink = sum(a - b > 35 and c - b > 35 for a, b, c in zip(reds, greens, blues)); green = sum(b - a > 35 and b - c > 35 for a, b, c in zip(reds, greens, blues)); self.assertGreater(green, 200, name); self.assertTrue(pink > 5000 if name == 'open' else pink == 0, (name, pink))
            self.assertIn('FIX   line 4: hide .nowhere', r.stdout); self.assertIn('LOOK  line 5: remove .banner', r.stdout)
        finally: server.shutdown(); server.server_close()

    def test_a_selector_that_is_none_is_named(self):
        d = Path(tempfile.mkdtemp()); (d / 'index.html').write_text(SITE, encoding='utf-8'); (d / 'a.txt').write_text('open index.html\nclick $price\n', encoding='utf-8'); r = run('browser', d / 'a.txt'); self.assertNotEqual(r.returncode, 0); self.assertIn('line 2: $price is not a CSS selector', r.stderr); self.assertNotIn('Traceback', r.stderr)

    def test_a_recording_made_by_hand_is_kept(self):
        d = Path(tempfile.mkdtemp()); (d / 'index.html').write_text(SITE, encoding='utf-8'); (d / 'a.txt').write_text('open index.html\n', encoding='utf-8'); f = d / 'footage' / 'a.mp4'; f.parent.mkdir(); subprocess.run([FF, '-v', 'error', '-f', 'lavfi', '-i', 'color=red:s=320x180:d=1', '-pix_fmt', 'yuv420p', str(f)], check=True); mine = f.read_bytes()
        for _ in range(2): r = run('browser', d / 'a.txt'); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((f.parent / 'a.old.mp4').read_bytes(), mine); self.assertEqual(sorted(x.name for x in f.parent.iterdir()), ['a.mp4', 'a.old.mp4'])

    def test_a_demo_inside_a_lesson_is_ready_for_the_slides(self):
        d = Path(tempfile.mkdtemp()); (d / 'script.md').write_text('## One\n\nHello.\n', encoding='utf-8'); (d / 'demos').mkdir(); (d / 'demos' / 'index.html').write_text(SITE, encoding='utf-8'); (d / 'demos' / 'intro.txt').write_text('open index.html\nstep 1\nring "Your name"\nstep 2\nzoom #n\n', encoding='utf-8'); (d / 'footage.json').write_text(json.dumps({'other': {'file': 'x.mp4'}, 'intro': {'about': 'My own words', 'parts': [{'step': 2, 'view': [.1, .1, .5]}]}}), encoding='utf-8')
        r = run('browser', d / 'demos' / 'intro.txt'); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); kept = json.loads((d / 'footage.json').read_text(encoding='utf-8')); self.assertEqual(kept['other'], {'file': 'x.mp4'}); self.assertEqual((kept['intro']['about'], kept['intro']['file']), ('My own words', 'footage/intro.mp4')); one, two = kept['intro']['parts']; self.assertEqual((one['step'], two['step'], one['to'], two['view']), (1, 2, two['from'], [.1, .1, .5]))
        before = (d / 'footage' / 'intro.mp4').read_bytes(); (d / 'demos' / 'intro.txt').write_text('open nothing.html\n', encoding='utf-8'); r = run('browser', d / 'demos' / 'intro.txt'); self.assertNotEqual(r.returncode, 0); self.assertIn('line 1', r.stderr); self.assertNotIn('Traceback', r.stderr); self.assertEqual((d / 'footage' / 'intro.mp4').read_bytes(), before); self.assertEqual([x.name for x in (d / 'footage').iterdir()], ['intro.mp4'])

    def test_what_is_not_on_the_page_is_named(self):
        d = Path(tempfile.mkdtemp()); (d / 'index.html').write_text(SITE, encoding='utf-8'); f = d / 'a.txt'; f.write_text('open index.html\nclick "Nowhere"\n', encoding='utf-8'); demo = record.Demo(f, d / 'a.mp4'); demo.patience = .5
        try:
            with self.assertRaises(SystemExit) as e: demo.play()
            self.assertIn('line 2: Nowhere was not found', str(e.exception)); self.assertIn('"Say hello"', str(e.exception))
        finally: demo.close()

    def test_a_phone_and_what_is_taken_away(self):
        d = Path(tempfile.mkdtemp()); (d / 'index.html').write_text(SITE, encoding='utf-8'); f = d / 'a.txt'; f.write_text('phone\ndark\nremove #secret\nopen index.html\npress Tab\nscroll 300\nscroll top\n', encoding='utf-8'); demo = record.Demo(f, d / 'a.mp4')
        try:
            demo.play(); self.assertEqual(demo.page.run('[innerWidth, matchMedia("(prefers-color-scheme: dark)").matches, "ontouchstart" in window, /Android.*Mobile/.test(navigator.userAgent), getComputedStyle(secret).display, scrollY]'), [390, True, True, True, 'none', 0])
        finally: bad = demo.close()
        self.assertEqual(bad, 0); self.assertEqual(footage.size(footage.probe(d / 'a.mp4'))[0], 1080)


if __name__ == '__main__': unittest.main()
