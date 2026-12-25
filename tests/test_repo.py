"""Tests for the repository itself: links, the files for other agents, the limits of skill descriptions, and nothing private."""
import ast
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MADE = {'build', 'takes', '.git', '__pycache__', 'upload'}
LETTERS = {'.md', '.py', '.js', '.css', '.html', '.json', '.yaml', '.yml', '.txt', '.svg'}


def files(*kinds): return [f for f in sorted(ROOT.rglob('*')) if f.is_file() and f.suffix in (kinds or LETTERS) and not MADE & set(f.relative_to(ROOT).parts)]
def plain(text): return re.sub(r'`[^`\n]*`', '', re.sub(r'```.*?```', '', text, flags=re.S))
def heads(f): return {re.sub(r'[^\w\- ]', '', re.sub(r'[`*]', '', h).lower()).strip().replace(' ', '-') for h in re.findall(r'^#+\s+(.*)$', re.sub(r'```.*?```', '', f.read_text(encoding='utf-8'), flags=re.S), re.M)}
def front(f): return dict(re.findall(r'^([\w-]+): (.*)$', f.read_text(encoding='utf-8').split('---\n')[1], re.M))


class Repository(unittest.TestCase):
    def test_every_link_leads_somewhere(self):
        bad = []
        for f in files('.md'):
            for target in re.findall(r'\]\(([^)\s]+)\)', plain(f.read_text(encoding='utf-8'))) + re.findall(r'<img src="([^"]+)"', f.read_text(encoding='utf-8') if f.name == 'README.md' else ''):
                if re.match(r'[a-z]+:', target): continue
                path, _, place = target.partition('#'); g = (f.parent / path).resolve() if path else f
                if not g.exists() or place and place not in heads(g): bad.append(f'{f.relative_to(ROOT)}: {target}')
        self.assertEqual(bad, [])

    def test_every_guide_can_be_found_from_its_skill(self):
        for skill in sorted((ROOT / 'skills').iterdir()):
            text = '\n'.join(f.read_text(encoding='utf-8') for f in [skill / 'SKILL.md', *(skill / 'references').glob('*.md')])
            for f in (skill / 'references').glob('*.md'): self.assertIn(f.name, text.replace(f.read_text(encoding='utf-8'), ''), f'{skill.name} never mentions {f.name}')

    def test_skills_and_agents_keep_the_limits(self):
        """name and description are what an agent sees before it opens a skill. The open format allows 64 and 1024 letters."""
        for f in [*(ROOT / 'skills').glob('*/SKILL.md'), *(ROOT / 'agents').glob('*.md')]:
            d = front(f); self.assertEqual(d['name'], f.parent.name if f.name == 'SKILL.md' else f.stem); self.assertRegex(d['name'], r'^[a-z0-9-]{1,64}$'); self.assertTrue(100 < len(d['description']) <= 1024, (f, len(d['description']))); self.assertLess(len(f.read_text(encoding='utf-8').splitlines()), 500)

    def test_files_for_other_agents_are_up_to_date(self):
        r = subprocess.run([sys.executable, str(ROOT / 'tools' / 'ports.py'), '--check'], capture_output=True, encoding='utf-8', errors='replace'); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for f in files('.json'): json.loads(f.read_text(encoding='utf-8'))
        face = json.loads((ROOT / '.codex-plugin' / 'plugin.json').read_text(encoding='utf-8'))['interface']; self.assertLessEqual(max(len(face['displayName']), len(face['shortDescription'])), 30); self.assertLessEqual(max(map(len, face['defaultPrompt'])), 128)

    def test_nothing_private_and_no_keys(self):
        """Tests that need something like a key put it together while they run."""
        keys = re.compile(r'sk-(?:ant-)?[\w-]{20,}|gh[pousr]_\w{30,}|github_pat_\w{30,}|AKIA[0-9A-Z]{16}|AIza[\w-]{35}|xox[baprs]-[\w-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY|/Users/(?!you\b|name\b|me\b)\w+|/home/(?!you\b|name\b|runner\b|me\b)\w+')
        self.assertEqual([f'{f.relative_to(ROOT)}: {m[0][:12]}' for f in files() for m in keys.finditer(f.read_text(encoding='utf-8')) if f.name != Path(__file__).name], [])

    def test_every_text_file_is_opened_as_utf8(self):
        """Without this, Python takes the encoding of the computer, and on Windows that is another one."""
        bad = []
        for f in files('.py'):
            for n in ast.walk(ast.parse(f.read_text(encoding='utf-8'))):
                if not isinstance(n, ast.Call) or {'encoding', None} & {k.arg for k in n.keywords}: continue
                name = getattr(n.func, 'attr', getattr(n.func, 'id', '')); mode = [a.value for a in [*n.args, *(k.value for k in n.keywords)] if isinstance(a, ast.Constant) and re.fullmatch(r'[rwax]b?\+?', str(a.value))]
                if name == 'read_text' or name == 'write_text' and len(n.args) < 2 or name == 'open' and (mode or isinstance(n.func, ast.Name)) and 'b' not in ''.join(mode) or any(k.arg == 'text' and getattr(k.value, 'value', '') is True for k in n.keywords): bad.append(f'{f.relative_to(ROOT)}:{n.lineno}: {name}')
        self.assertEqual(bad, [])

    def test_nothing_is_left_open(self): self.assertEqual([f'{f.relative_to(ROOT)}: {m[0]}' for f in files('.md', '.json') for m in re.finditer(r'\b(TODO|FIXME|TBD|[A-Z]+_LINE)\b', f.read_text(encoding='utf-8'))], [])
    def test_guides_have_no_long_dashes(self): self.assertEqual([str(f.relative_to(ROOT)) for f in files('.md') if re.search('[\u2013\u2014]', f.read_text(encoding='utf-8'))], [])


if __name__ == '__main__': unittest.main()
