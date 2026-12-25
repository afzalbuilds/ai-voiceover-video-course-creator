"""The course tool: order, what is out of date, and what is packed. Voices are made of tones, nothing is ordered or paid."""
import csv
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'skills' / x / 'scripts') for x in ('make-lesson', 'edit-video', 'slides', 'voiceover')]
import course
import qa
import script as scripts
import voice

RUN = HERE.parent / 'skills' / 'make-lesson' / 'scripts' / 'course.py'
OUTLINE = '''# Names
Before: ...

## Start: the first answer
| Lesson | After it you can ... | Kind | Minutes |
|---|---|---|---|
| What a name is | say what it is | explain | 1,5 |
| Ask for an address | ask with one command | do | 2 |

Quiz: two questions

## Records: read everything
| Lesson | After it you can ... | Kind | Minutes |
|:--|---|---|--:|
| 域名是什么 | read an answer | do | 3 |
| ... | ... | | |
'''


def run(*args): p = subprocess.run([sys.executable, str(RUN), *map(str, args)], capture_output=True, text=True, encoding='utf-8', timeout=100); return p.returncode, p.stdout + p.stderr


def fill(d, title, text='People use names.\n\nComputers use numbers.', own=False):
    """A lesson with a narration that says it was made from this script."""
    (d / 'script.md').write_text(f'---\ntitle: {title}\n---\n## Names\n{text}\n', encoding='utf-8'); s = scripts.load(d); (d / 'build').mkdir(exist_ok=True); at, steps = .5, []
    for x in s.steps: steps.append({'id': x.id, 'start': at, 'end': at + 2, 'text': x.shown, 'words': [[w, at + i * .5, at + i * .5 + .4] for i, w in enumerate(x.shown.split())]}); at += 2.5
    (d / 'build' / 'narration.json').write_text(json.dumps({'title': title, 'made_from': s.mark, 'voice': voice.OWN if own else 'gemini / model / Charon', 'duration': at, 'word_times': 'exact', 'scenes': [{'title': 'Names', 'start': 0.0, 'duration': at, 'steps': steps}], 'problems': []}), encoding='utf-8')
    subprocess.run([voice.wav.ffmpeg(), '-v', 'error', '-y', '-f', 'lavfi', '-i', f'sine=300:d={at}:r=48000', '-af', 'loudnorm=I=-16:TP=-1.5', '-ar', '48000', '-ac', '1', str(d / 'build' / 'narration.wav')], check=True)
    (d / 'slides.html').write_text('<section class="slide say"><h2>Names for people</h2><p data-step="2">Numbers for computers</p></section>', encoding='utf-8')


class Course(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root = Path(t.name) / 'names'; self.assertEqual(run('new', self.root)[0], 0)
        self.assertIn('...', (self.root / 'outline.md').read_text(encoding='utf-8')); self.assertEqual(course.outline(self.root), [])          # an empty form is not a course
        (self.root / 'outline.md').write_text(OUTLINE, encoding='utf-8'); run('new', self.root); self.a, self.b, self.c = (self.root / x for x in ('what-a-name-is', 'ask-for-an-address', '域名是什么'))

    def state(self, d): return course.look(next(x for x in course.lessons(self.root)[0] if x.folder == d))

    def test_the_outline_gives_the_order(self):
        items, extra = course.lessons(self.root); self.assertEqual([(x.label, x.section, x.folder, x.planned) for x in items], [('1.1', 'Start', self.a, 1.5), ('1.2', 'Start', self.b, 2), ('2.1', 'Records', self.c, 3)]); self.assertEqual(extra, [])
        t = (self.root / 'outline.md').read_text(encoding='utf-8').replace('| Ask for an address |', '| Ask the server |'); (self.root / 'outline.md').write_text(t, encoding='utf-8')
        items, extra = course.lessons(self.root); self.assertIsNone(items[1].folder); self.assertEqual(extra, [self.b])                       # renamed only in the outline
        (self.b / 'script.md').write_text('---\ntitle: Ask the server\n---\n## A\nWords.\n', encoding='utf-8'); items, extra = course.lessons(self.root); self.assertEqual((items[1].folder, extra), (self.b, []))          # the title in the script counts too
        self.assertEqual([x.folder for x in course.pick(items, '1')], [self.a, self.b]); self.assertEqual([x.folder for x in course.pick(items, '1.2-2.1')], [self.b, self.c]); self.assertEqual([x.folder for x in course.pick(items, 'what-a-name-is,2.1')], [self.a, self.c])
        with self.assertRaises(SystemExit): course.pick(items, '7.1')

    def test_names_that_look_alike_get_folders_of_their_own(self):
        """ "C", "C++" and "C#" have the same name for a folder, "Build" and "Run" are names that a lesson uses itself."""
        titles = [('Languages', t) for t in ('C', 'C++', 'C#', 'Build', 'Run')] + [('One', 'Summary'), ('Two', 'Summary'), ('Two', 'Wrap up')]; there = [t for _, t in titles[:-1]] + ['Something of mine']; root = self.root.parent / 'more'; (root / 'wrap-up').mkdir(parents=True); mine = '---\ntitle: Something of mine\n---\n## A\nMy own words.\n'; (root / 'wrap-up' / 'script.md').write_text(mine, encoding='utf-8')
        (root / 'outline.md').write_text('# X\n' + ''.join(f'\n## {s}\n| Lesson | After it | Kind | Minutes |\n|---|---|---|---|\n' + ''.join(f'| {t} | do it | do | 3 |\n' for x, t in titles if x == s) for s in dict.fromkeys(s for s, _ in titles)), encoding='utf-8')
        code, said = run('new', root); self.assertEqual(code, 0, said); items, extra = course.lessons(root); self.assertEqual([(x.section, x.title) for x in items], titles); self.assertEqual([course.title_of(x.folder) for x in items], there); self.assertEqual(len({x.folder for x in items}), 8); self.assertFalse({x.folder.name for x in items} & course.TAKEN); self.assertEqual(extra, [])
        before = {f: f.read_bytes() for f in root.rglob('*') if f.is_file()}; run('new', root); self.assertEqual({f: f.read_bytes() for f in root.rglob('*') if f.is_file()}, before); self.assertEqual((root / 'wrap-up' / 'script.md').read_text(encoding='utf-8'), mine)

    def test_minutes(self): self.assertEqual([course.minutes(m) for m in (0, 1.5, 1.995, 61)], ['-', '1:30', '2:00', '61:00'])

    def test_what_can_be_seen_makes_the_video_old(self):
        """The content counts, not the time of the file: a copy or a checkout from git gives every file a new time."""
        from deck import Lesson
        fill(self.a, 'What a name is'); f = self.a / 'slides.html'; page = f.read_text(encoding='utf-8'); f.write_text(page.replace('</h2>', '</h2><img src="a.png">'), encoding='utf-8'); (self.a / 'a.png').write_bytes(b'one'); subprocess.run([voice.wav.ffmpeg(), '-v', 'error', '-f', 'lavfi', '-i', 'color=red:s=320x180:d=1', '-pix_fmt', 'yuv420p', str(self.a / 'build' / 'lesson.mp4')], check=True)
        self.assertEqual(self.state(self.a)['video'], 'old'); x = Lesson(self.a); x.made_from('lesson.mp4', x.mark()); self.assertEqual(self.state(self.a)['video'], 'ok'); setup = self.root / 'course.txt'; kept = setup.read_text(encoding='utf-8') if setup.is_file() else ''
        for g, new in ((setup, kept + '\ntheme = night\n'), (self.a / 'a.png', 'two'), (f, '<style>h2{color:red}</style>' + f.read_text(encoding='utf-8'))):
            old = g.read_bytes() if g.is_file() else b''; g.write_text(new, encoding='utf-8'); self.assertEqual(self.state(self.a)['video'], 'old', g.name); g.write_bytes(old); self.assertEqual(self.state(self.a)['video'], 'ok', g.name)
        (self.a / 'a.png').unlink(); s = self.state(self.a); self.assertEqual(s['video'], 'old'); self.assertIn('a.png', s['why'])

    def test_the_upload_folder_follows_the_materials(self):
        out = self.root.parent / 'up'; m = self.root / 'materials'; (m / 'code').mkdir(parents=True); (m / 'code' / 'a.txt').write_text('fine', encoding='utf-8'); (m / 'b.txt').write_text('fine', encoding='utf-8'); run('pack', self.root, '-o', out); self.assertTrue((out / 'materials' / 'code' / 'a.txt').is_file()); (m / 'code' / 'a.txt').unlink(); (m / '.env').write_text('KEY=' + 'sk-' + 'ant-' + 'a1B2' * 8, encoding='utf-8')
        code, said = run('pack', self.root, '-o', out); self.assertEqual(code, 1); self.assertRegex(said, r'FIX +materials: 2 files'); self.assertIn('API key', said); self.assertEqual([f.relative_to(out).as_posix() for f in sorted(out.rglob('*'))], ['contents.csv', 'materials', 'materials/.env', 'materials/b.txt'])

    def test_a_first_script_is_open_until_it_is_written(self):
        self.assertEqual((self.state(self.a)['script'], course.need(self.state(self.a))), ('open', 'write the script')); fill(self.a, 'What a name is'); s = self.state(self.a); self.assertEqual((s['script'], s['voice'], s['slides'], s['video'], course.need(s)), ('ok', 'ok', 'ok', '-', 'build'))
        self.assertEqual(run('new', self.root)[0], 0); self.assertEqual(self.state(self.a)['script'], 'ok')                                      # "new" never writes over a script

    def test_what_can_be_heard_makes_the_voice_old(self):
        fill(self.a, 'What a name is'); f = self.a / 'script.md'; t = f.read_text(encoding='utf-8')
        f.write_text(t.replace('## Names\n', '## Names\n> another note\ntheme'.replace('theme', '')), encoding='utf-8'); self.assertEqual(self.state(self.a)['voice'], 'ok')
        f.write_text(t.replace('People use', '[delighted] People use'), encoding='utf-8'); self.assertEqual(self.state(self.a)['voice'], 'old')
        f.write_text(t.replace('People', 'Humans'), encoding='utf-8'); self.assertEqual(self.state(self.a)['voice'], 'old')
        fill(self.a, 'What a name is', own=True); f.write_text(t.replace('People use', '[delighted] People use'), encoding='utf-8'); self.assertEqual(self.state(self.a)['voice'], 'ok')            # a direction does not change what a person has recorded
        f.write_text(t.replace('People', 'Humans'), encoding='utf-8'); self.assertIn('record', course.need(self.state(self.a)))

    def test_from_the_folder_to_the_upload(self):
        fill(self.a, 'What a name is'); fill(self.b, 'Ask for an address'); code, said = run('build', self.root, '--draft', '--only', '1'); self.assertEqual(code, 0, said); self.assertEqual(self.state(self.a)['video'], 'draft')
        self.assertIn('draft', str(qa.check(self.a / 'build' / 'lesson.mp4'))); out = self.root.parent / 'up'; code, said = run('pack', self.root, '-o', out, '--no-scan'); self.assertEqual((code, said.count('Left out')), (1, 3), said)
        code, said = run('build', self.root, '--only', '1.1'); self.assertEqual(code, 0, said); self.assertEqual(self.state(self.a)['video'], 'ok'); (self.root / 'materials').mkdir(); (self.root / 'materials' / 'code.txt').write_text('x', encoding='utf-8')
        code, said = run('pack', self.root, '-o', out, '--no-scan', '--for', 'udemy'); self.assertIn('1 of 3 lessons', said); self.assertIn('at least 5 lessons', said)
        self.assertEqual(sorted(f.relative_to(out).as_posix() for f in out.rglob('*') if f.is_file()), ['01-start/0101-what-a-name-is.md', '01-start/0101-what-a-name-is.mp4', '01-start/0101-what-a-name-is.vtt', 'contents.csv', 'materials/code.txt'])
        self.assertEqual([r['lesson'] for r in csv.DictReader((out / 'contents.csv').read_text(encoding='utf-8-sig').splitlines())], ['What a name is', '']); keep = out / '01-start' / 'mine.txt'; keep.write_text('mine', encoding='utf-8')
        f = self.a / 'slides.html'; later = time.time() + 5; os.utime(f, (later, later)); self.assertEqual(self.state(self.a)['video'], 'ok')                      # only what is in it counts, not when it was saved
        f.write_text(f.read_text(encoding='utf-8').replace('for people', 'for all people'), encoding='utf-8'); self.assertEqual(self.state(self.a)['video'], 'old')
        run('pack', self.root, '-o', out, '--no-scan'); self.assertFalse((out / '01-start' / '0101-what-a-name-is.mp4').exists()); self.assertTrue(keep.exists())                       # only its own files are replaced
        self.assertIn('holds other files', run('pack', self.root, '-o', self.root)[1])

    def test_no_voice_is_ordered_above_the_limit(self):
        for d in (self.a, self.b): fill(d, d.name); (d / 'build' / 'narration.json').unlink()
        args = course.argparse.Namespace(course=str(self.root), only='1', until='video', batch=False, draft=False, size=None, max_dollars=1.0, dry_run=False)
        with mock.patch.object(course, 'price', return_value=(10, .8, 'gemini')), mock.patch.object(course, 'run', side_effect=AssertionError('something was started')), self.assertRaises(SystemExit) as e: course.cmd_build(args)
        self.assertIn('limit', str(e.exception))

class Answers(unittest.TestCase):
    def test_a_wrong_file_gets_a_sentence_and_no_python_error(self):
        """A video without sound, a file that is no video, one that is not there, and a folder without a lesson, for the programs of all skills."""
        d = Path(tempfile.mkdtemp()); (d / 'empty').mkdir(); (d / 'text.mp4').write_text('this is no video', encoding='utf-8'); subprocess.run([voice.wav.ffmpeg(), '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=s=320x180:r=10:d=2', '-pix_fmt', 'yuv420p', str(d / 'silent.mp4')], check=True)
        ask = {'edit-video/scripts/video.py': [['render'], ['scan'], ['tighten'], ['sound'], ['captions'], ['check'], ['sheet']], 'publish-video/scripts/publish.py': [['thumbnail'], ['page', '-o', d / 'page'], ['stream', '-o', d / 'stream']], 'voiceover/scripts/voice.py': [['lint'], ['estimate'], ['sample']],
               'slides/scripts/slides.py': [['check'], ['pptx']], 'screen-recording/scripts/record.py': [['browser'], ['again']], 'make-lesson/scripts/course.py': [['status'], ['build'], ['pack', '-o', d / 'up']]}
        jobs = [(program, command, d / name, more) for program, all_ in ask.items() for command, *more in all_ for name in ('silent.mp4', 'text.mp4', 'missing.mp4', 'empty')]
        with ThreadPoolExecutor(4) as pool: answers = list(pool.map(lambda j: subprocess.run([sys.executable, str(HERE.parent / 'skills' / j[0]), j[1], str(j[2]), *map(str, j[3])], capture_output=True, encoding='utf-8', errors='replace', timeout=200), jobs))
        for (program, command, f, _), r in zip(jobs, answers): self.assertNotIn('Traceback', r.stderr, f'{program} {command} {f.name}'); self.assertTrue((r.stdout + r.stderr).strip(), f'{program} {command} {f.name}')


if __name__ == '__main__': unittest.main()
