"""Tests for the slides skill. The ones that need Chrome are skipped where there is none."""
import colorsys
import io
import random
import re
import subprocess
import sys
import tempfile
import time
import unittest
import xml.dom.minidom
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'skills' / 'slides' / 'scripts'))
import chrome
import pptx
import slides
from deck import ASSETS, THEMES, Lesson

RUN = ROOT / 'skills' / 'slides' / 'scripts' / 'slides.py'
SCRIPT = '---\ntitle: Test\n---\n\n## One\n\nFirst sentence here.\n\nSecond sentence about a server.\n'


def folder(deck, script=SCRIPT, **files):
    d = Path(tempfile.mkdtemp()); (d / 'slides.html').write_text(deck, encoding='utf-8')
    if script: (d / 'script.md').write_text(script, encoding='utf-8')
    for name, data in files.items(): (d / name.replace('__', '.')).write_bytes(data)
    return d


def run(*args): return subprocess.run([sys.executable, str(RUN), *map(str, args)], capture_output=True, encoding='utf-8', errors='replace', timeout=100)


class Building(unittest.TestCase):
    def test_comments_are_not_part_of_the_deck(self):
        d = folder('<!-- theme: night --><!-- <aside class="notes">not a note</aside> --><section class="slide"><h2>Hi</h2><aside class="notes">Say &amp; do this.</aside></section>', None); x = Lesson(d); page = x.page()
        self.assertEqual(x.meta['theme'], 'night'); self.assertIn('<h2>Hi</h2>', page); self.assertNotIn('<aside', page); self.assertEqual(x.scenes[0]['steps'][0]['text'], 'Say & do this.')

    def test_real_files_are_shown_and_escaped(self):
        d = folder('<section class="slide"><pre class="code" data-file="a.txt" data-lines="2-3"></pre><p class="out" data-step="1" data-file="a.txt"></p></section>', a__txt=b'one\nif a < b:\n    go()\nfour\n'); page = Lesson(d).body()
        self.assertIn('data-first="2">\nif a &lt; b:\n    go()</pre>', page); self.assertEqual(page.count('class="out"'), 4); self.assertEqual(page.count('data-step="1"'), 1)

    def test_what_stands_around_the_slides_stays(self):
        d = folder('<style>.big{font-size:90px}</style>\n<section class="slide"><h2>One</h2></section>\n<section class="slide"><h2>Two</h2></section>', None); self.assertIn('.big{font-size:90px}', Lesson(d).page()); x = Lesson(d); one = x.mark(); page = x.part([2]).page(); self.assertIn('.big{', page); self.assertNotIn('<h2>One</h2>', page)
        f = d / 'slides.html'; f.write_text(f.read_text(encoding='utf-8').replace('90px', '80px'), encoding='utf-8'); self.assertNotEqual(Lesson(d).mark(), one)

    def test_a_theme_of_your_own_is_not_overwritten(self):
        f = Path(tempfile.mkdtemp()) / 'brand.css'; f.write_text('/* mine */', encoding='utf-8'); r = run('theme', '--accent', '#1D54C8', '-o', f); self.assertNotEqual(r.returncode, 0); self.assertIn('--force', r.stderr); self.assertEqual(f.read_text(encoding='utf-8'), '/* mine */'); self.assertEqual(run('theme', '--accent', '#1D54C8', '-o', f, '--force').returncode, 0); self.assertIn('--accent', f.read_text(encoding='utf-8'))

    def test_missing_files_and_themes_are_named(self):
        for deck, name in (('<section class="slide"><pre data-file="no.txt"></pre></section>', 'no.txt'), ('<section class="slide"><img src="no.png"></section>', 'no.png'), ('<!-- theme: neon --><section class="slide"></section>', 'neon')):
            with self.assertRaises(SystemExit) as e: Lesson(folder(deck)).page()
            self.assertIn(name, str(e.exception))

    def test_a_script_cannot_break_out_of_the_page(self):
        d = folder('<section class="slide"><h2>x</h2></section>', SCRIPT + '\nA line with </script> in it.\n'); self.assertEqual(Lesson(d).page().count('</script>'), 2)

    def test_the_first_deck_follows_the_script(self):
        d = Path(tempfile.mkdtemp()); (d / 'script.md').write_text(SCRIPT + '\n## Quick question\n\nWhy?\n\nBecause.\n\n## Try it\n> Terminal\n\nType this.\n', encoding='utf-8'); r = run('new', d); self.assertEqual(r.returncode, 0, r.stderr)
        t = (d / 'slides.html').read_text(encoding='utf-8'); self.assertEqual(re.findall(r'class="slide ?(\w*)"', t), ['title', 'quiz', '']); self.assertIn('class="cmd"', t); self.assertIn('exists', run('new', d).stderr)


class Themes(unittest.TestCase):
    PAIRS = (('ink', 'paper', 4.5), ('ink', 'card', 4.5), ('muted', 'paper', 4.5), ('accent', 'paper', 4.5), ('accent-ink', 'accent-soft', 4.5), ('on-accent', 'accent', 4.5), ('ink', 'mark-soft', 4.5), ('ink', 'good-soft', 4.5), ('ink', 'bad-soft', 4.5), ('win-ink', 'win', 4.5), ('win-soft', 'win', 4.5), ('win-muted', 'win', 4.5), ('win-prompt', 'win', 4.5), ('code-key', 'win', 4.5), ('code-text', 'win', 4.5), ('code-number', 'win', 4.5), ('code-name', 'win', 4.5))

    def judge(self, css, name):
        c = dict(re.findall(r'--([\w-]+):(#[0-9A-Fa-f]{6})\b', css))
        for a, b, need in self.PAIRS: self.assertGreaterEqual(slides.ratio(slides.channels(c[a]), slides.channels(c[b])), need - .06, f'{name}: {a} on {b}')

    def test_every_theme_is_readable(self):
        self.assertEqual(THEMES, ['chalk', 'daylight', 'night', 'print'])
        for t in THEMES: self.judge((ASSETS / 'themes' / f'{t}.css').read_text(encoding='utf-8'), t)

    def test_any_brand_colour_becomes_readable(self):
        r = random.Random(4); d = Path(tempfile.mkdtemp())
        for i in range(12):
            c = '#%02X%02X%02X' % tuple(round(x * 255) for x in colorsys.hsv_to_rgb(i / 12, r.uniform(.3, 1), r.uniform(.2, 1))); f = d / f'{i}.css'; old = sys.argv; sys.argv = ['slides.py', 'theme', '--accent', c, '-o', str(f)] + (['--dark'] if i % 2 else [])
            try:
                with redirect_stdout(io.StringIO()): slides.main()
            finally: sys.argv = old
            self.judge(f.read_text(encoding='utf-8'), f'{c} {"dark" if i % 2 else "light"}')

    def test_icons_are_complete(self):
        t = (ASSETS / 'icons.js').read_text(encoding='utf-8'); rows = re.findall(r"^'([\w-]+)': '(.+)'", t, re.M); self.assertGreater(len(rows), 90); self.assertEqual(len(rows), len({n for n, _ in rows}))
        for n, art in rows: xml.dom.minidom.parseString(f'<svg>{art}</svg>')


class PowerPoint(unittest.TestCase):
    def test_every_part_is_there_and_valid(self):
        f = Path(tempfile.mkdtemp()) / 'a.pptx'; png = b'\x89PNG\r\n\x1a\n' + b'0' * 40; pptx.write(f, 'A & B', [(png, 'One <1>', ['First & last', '"quoted"'], 'One'), (b'\xff\xd8\xff', 'Two', [], 'Two')])
        with zipfile.ZipFile(f) as z:
            names = set(z.namelist()); self.assertIsNone(z.testzip())
            for n in names:
                if n.endswith(('.xml', '.rels')): xml.dom.minidom.parseString(z.read(n))
                if n.endswith('.rels'):
                    base = Path(n).parent.parent
                    for to in re.findall(r'Target="([^"]+)"', z.read(n).decode()): self.assertIn(re.sub(r'[^/]+/\.\./', '', (base / to).as_posix()), names, f'{n} points to {to}')
            for part in re.findall(r'PartName="/([^"]+)"', z.read('[Content_Types].xml').decode()): self.assertIn(part, names)
            self.assertIn('First &amp; last', z.read('ppt/notesSlides/notesSlide1.xml').decode())


@unittest.skipUnless(chrome.find(), 'no Chrome, Edge or Chromium here')
class InTheBrowser(unittest.TestCase):
    def test_unusual_names_of_folders(self):
        d = folder('<section class="slide"><h2>One</h2></section>', None); d = d.rename(d.with_name(d.name + " it's 100% #1" + ('' if sys.platform == 'win32' else ' ready?')))
        for command in ('check', 'stills', 'pdf'): r = run(command, d); self.assertEqual(r.returncode, 0, command + r.stdout + r.stderr)

    def test_notes_that_were_added_in_powerpoint_are_kept(self):
        d = folder('<section class="slide"><h2>One</h2></section>', None); f = d / 'build' / 'slides.pptx'
        for _ in range(2): r = run('pptx', d); self.assertEqual(r.returncode, 0, r.stderr); self.assertNotIn('.old', r.stdout)
        f.write_bytes(f.read_bytes() + b'mine'); r = run('pptx', d); self.assertIn('slides.old.pptx', r.stdout); self.assertTrue((d / 'build' / 'slides.old.pptx').read_bytes().endswith(b'mine')); self.assertFalse(f.read_bytes().endswith(b'mine'))

    def test_a_browser_that_hangs_gets_a_second_try(self):
        real, waits = chrome.Page.start, []

        def start(self, program, width, height, scale, wait):
            waits.append(wait)
            if len(waits) < 3: raise TimeoutError
            real(self, program, width, height, scale, wait)
        chrome.Page.start = start
        try:
            with chrome.Page(300, 200) as page: self.assertEqual(page.run('1 + 1'), 2)
        finally: chrome.Page.start = real
        self.assertEqual(waits, list(chrome.TRIES))

    def test_the_check_finds_every_planted_mistake(self):
        one = lambda x: f'<section class="slide">{x}</section>'
        deck = ''.join(map(one, ['<h2>A</h2><p style="font-size:14px">Too small to read</p>', '<h2>B</h2><p style="color:#c8ccd4">Pale words on white</p>', '<h2>C</h2><div><p style="position:absolute;left:300px;top:500px">One text</p><p style="position:absolute;left:340px;top:505px">Other text</p></div>',
                                 '<h2>D</h2><div class="card" style="width:200px;height:100px;overflow:hidden"><p style="white-space:nowrap">This line is much longer than its card</p></div>', '<h2>E</h2><p style="position:absolute;left:4px;top:400px">At the edge</p>', '<h2>F</h2><svg data-icon="unicorn" width="90"></svg>',
                                 '<h2>G</h2><p data-word="penguin">Word</p>', '<h2>H</h2><p data-step="7">Late</p>', '<h2>I</h2><i class="link" data-from="a" data-to="b"></i>', '<h2>J</h2><p>Second sentence about a server is read out word for word</p>']))
        script = '---\ntitle: T\n---\n' + ''.join(f'\n## {c}\n\nSecond sentence about a server is read out word for word.\n' for c in 'ABCDEFGHIJ'); r = run('check', folder(deck, script)); out = r.stdout; self.assertEqual(r.returncode, 1, r.stderr)
        for want in (r'slide 1 .*14 px high', r'slide 2 .*contrast of 1', r'slide 3 .*on top of each other', r'slide 4 .*cut off', r'slide 5 .*too close to the edge', r'no icon "unicorn"', r'"penguin" is not spoken', r'slide 8 .*uses step 7', r'data-from and data-to', r'slide 10 .*word for word'): self.assertRegex(out, want)

    def test_the_examples_have_no_mistakes(self):
        import shutil
        for name in ('how-dns-works', 'all-layouts'):
            d = Path(tempfile.mkdtemp()) / name; shutil.copytree(ROOT / 'examples' / name, d, ignore=shutil.ignore_patterns('build', 'takes')); r = run('check', d); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertIn('nothing to fix', r.stdout)

    def test_few_words_are_large(self):
        """Letters use the room they have, and never leave it."""
        win = lambda lines, more='': f'<section class="slide"><h2>Look</h2><div class="win"{more}><div class="bar">Terminal</div><div class="body">{lines}</div></div></section>'
        deck = win('<p class="cmd">git stash</p><p class="out">Saved</p>') + win('<p class="cmd">run it</p>' + '<p class="out">one more line</p>' * 13) + win(f'<p class="out">{"x" * 70}</p>') + win('<p class="cmd">ls</p>', ' style="--code:40px"') + win(f'<p class="out">{"long " * 24}</p>') + \
            '<section class="slide recap"><h2>Remember</h2><ul class="points"><li>Stash puts work aside</li><li>Pop brings it back</li></ul></section>' + \
            '<section class="slide quiz"><h2>Which?</h2><div class="options"><button class="option"><b>Understanding</b>Yes</button><button class="option" data-right><b>Internationally</b>No</button><button class="option"><b>So</b>No</button></div></section>'
        d = folder(deck, None); x = Lesson(d); f = x.build(None, 'no')
        with chrome.Page(1920, 1080) as page:
            page.open(f'{f}?video', 'window.deck && deck.ready'); size = lambda i, what: page.run(f"parseFloat(getComputedStyle(document.querySelectorAll('.slide')[{i}].querySelector('{what}')).fontSize)")
            self.assertEqual(size(0, '.body'), 56); self.assertLess(size(1, '.body'), 40); self.assertGreaterEqual(size(1, '.body'), 30); self.assertEqual(size(2, '.body'), 37); self.assertEqual(size(3, '.body'), 40); self.assertEqual(size(4, '.body'), 30)
            self.assertAlmostEqual(size(5, 'li'), 65, delta=.1); self.assertGreaterEqual(size(6, 'b'), 50)
            for i in range(7): self.assertTrue(page.run(f"(()=>{{const s=document.querySelectorAll('.slide')[{i}]; s.style.display='grid'; const ok=[...s.querySelectorAll('.win,.option,b,li,p')].every(e=>{{const r=e.getBoundingClientRect(); return r.right<=1801 && r.bottom<=1000}}) && [...s.querySelectorAll('.option b')].every(b=>b.scrollWidth<=b.clientWidth+1); s.style.display=''; return ok}})()"), i)
        r = run('check', d); self.assertIn('longer than the window and go on below', r.stdout); self.assertNotIn('px too long', r.stdout)

    def test_right_to_left(self):
        """Arabic, Persian, Urdu and Hebrew decks run the other way, code and commands do not."""
        deck = '<section class="slide split"><div class="text"><h2>كيف يجد DNS الموقع</h2><ul class="points"><li>أ</li></ul></div><div class="win"><div class="bar">Terminal</div><div class="body"><p class="cmd">dig example.com</p></div></div></section>' \
               '<section class="slide"><h2>ب</h2><div class="flow"><div class="node" data-id="a">أ</div><div class="node" data-id="b">ب</div></div><i class="link" data-from="a" data-to="b" data-label="GET /"></i></section>'
        where = "(s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.right, r.top, r.bottom].map(Math.round); })"
        with chrome.Page(1920, 1080) as p:
            for lang, side in (('ar', 'rtl'), ('en', 'ltr')):
                f = Lesson(folder(f'<!-- language: {lang} -->' + deck, None)).build(); p.open(f'{f}?video', 'window.deck && deck.ready'); p.run('deck.finish(0)')
                text, win = p.run(where + "('.text')"), p.run(where + "('.win')"); self.assertEqual(p.run('document.documentElement.dir'), side); self.assertEqual(text[0] > win[0], side == 'rtl')
                self.assertEqual(p.run("getComputedStyle(document.querySelector('.win .cmd')).direction"), 'ltr'); p.run('deck.finish(1)')
                a, b, line, label = p.run(where + "('[data-id=a]')"), p.run(where + "('[data-id=b]')"), p.run(where + "('.wires .line')"), p.run(where + "('.wires text')")
                self.assertEqual(a[0] > b[0], side == 'rtl'); self.assertLess(label[3], line[2]); self.assertEqual(p.errors, [])               # the label of the first arrow stands above it in both directions

    def test_live_keys(self):
        d = folder('<section class="slide"><h2>A</h2><p data-step="1">1</p><p data-step="2" id="two">2</p></section><section class="slide quiz"><h2>B</h2><div class="options"><button class="option">x</button><button class="option" data-right>y</button></div></section>', None); f = Lesson(d).build()
        with chrome.Page(1280, 720) as p:
            p.open(str(f), 'window.deck && deck.ready'); key = lambda k: p.run(f"dispatchEvent(new KeyboardEvent('keydown',{{key:'{k}',bubbles:true}}))"); at = lambda: p.run("document.querySelector('.slide.on h2').textContent + ' ' + getComputedStyle(document.getElementById('two')).opacity")
            self.assertEqual(at(), 'A 0'); key('ArrowRight'); until = time.time() + 10
            while at() != 'A 1' and time.time() < until: time.sleep(.1)
            self.assertEqual(at(), 'A 1'); key('ArrowRight'); self.assertTrue(at().startswith('B')); key('1'); key('Enter'); self.assertTrue(at().startswith('A')); self.assertEqual(p.errors, [])

    def test_fingers_and_extra_facts(self):
        d = folder('<section class="slide"><h2>A</h2><p data-more="One extra fact.">Word</p></section><section class="slide"><h2>B</h2><p class="live-only">x</p></section>', None); f = Lesson(d).build()
        with chrome.Page(1280, 720) as p:
            p.open(str(f), 'window.deck && deck.ready'); at = lambda: p.run("document.querySelector('.slide.on h2').textContent"); until = time.time() + 10
            while not p.run("document.querySelectorAll('.plus').length") and time.time() < until: time.sleep(.05)
            p.run("document.querySelector('.plus').click()"); self.assertEqual((p.run("document.querySelector('.tip-box').textContent"), at()), ('One extra fact.', 'A')); p.call('Emulation.setTouchEmulationEnabled', enabled=True)
            for a, b, there in ((900, 300, 'B'), (300, 900, 'A')):
                for kind, x in (('touchStart', a), ('touchMove', (a + b) / 2), ('touchMove', b), ('touchEnd', None)): p.call('Input.dispatchTouchEvent', type=kind, touchPoints=[] if x is None else [{'x': x, 'y': 400}])
                until = time.time() + 5
                while at() != there and time.time() < until: time.sleep(.05)
                self.assertEqual(at(), there)
            p.open(str(f) + '?video', 'window.deck && deck.ready'); self.assertEqual(p.run("document.querySelectorAll('.plus').length + ' ' + getComputedStyle(document.querySelector('.live-only')).display"), '0 none'); self.assertEqual(p.errors, [])

    def test_handout_has_one_page_per_slide(self):
        d = folder('<section class="slide"><h2>A</h2></section>'); r = run('pdf', d, '--notes'); self.assertEqual(r.returncode, 0, r.stderr); data = (d / 'build' / 'handout.pdf').read_bytes(); self.assertEqual(data[:5], b'%PDF-'); self.assertEqual(len(re.findall(rb'/Type\s*/Page\b', data)), 1)


if __name__ == '__main__': unittest.main()
