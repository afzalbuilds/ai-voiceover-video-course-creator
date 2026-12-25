#!/usr/bin/env python3
"""Writes the files that other agents need from .claude-plugin/plugin.json, the skills and the agents. Change those, then run this.

    python3 tools/ports.py            write them
    python3 tools/ports.py --check    only say what is out of date (the tests do this)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLOUR = '#1E54C7'
SHORT = {                                                                # the name, 25 to 64 letters about it, and what a user would say
    'make-lesson': ('Make a Lesson or Course', 'From an idea to a finished video or course', 'Use $make-lesson to make a five minute video about how DNS works, for beginners.'),
    'write-script': ('Write a Video Script', 'Scripts for the ear, outlines and quizzes', 'Use $write-script to write the script of a video about Docker volumes.'),
    'voiceover': ('AI Voiceover', 'Narration with emotion, checked word by word', 'Use $voiceover to read my script with a warm voice, and tell me the price first.'),
    'clone-voice': ('Clone Your Voice', 'Your own voice from a short recording', 'Use $clone-voice to clone my voice for a course.'),
    'slides': ('Slides and Presentations', 'Animated slides, PDF, PowerPoint and video', 'Use $slides to make a presentation from my notes, with a PDF handout.'),
    'screen-recording': ('Screen Demos', 'Browser demos and real command output', 'Use $screen-recording to record a demo of my web app.'),
    'edit-video': ('Edit Video', 'Cut, zoom, hide secrets, captions, Shorts', 'Use $edit-video to clean up my screen recording and add captions.'),
    'publish-video': ('Publish Video', 'Thumbnails, titles, chapters, course pages', 'Use $publish-video to write the title, description and chapters for my video.'),
}


def front(path: Path) -> tuple:
    """The fields and the text of a Markdown file that begins with ---."""
    _, head, text = path.read_text(encoding='utf-8').split('---\n', 2)
    return dict(re.findall(r'^([\w-]+): (.*)$', head, re.M)), text


def files() -> dict:
    main = json.loads((ROOT / '.claude-plugin/plugin.json').read_text(encoding='utf-8')); market = json.loads((ROOT / '.claude-plugin/marketplace.json').read_text(encoding='utf-8'))
    basic = {k: main[k] for k in ('name', 'version', 'description', 'author', 'homepage', 'repository', 'license', 'keywords')}; out = {}
    face = {'displayName': main['displayName'], 'shortDescription': 'AI voice, slides and video', 'longDescription': main['description'], 'developerName': main['author']['name'], 'category': 'Creativity', 'capabilities': ['Read', 'Write'],
            'defaultPrompt': ['Make a five minute YouTube video about how DNS works, for beginners.', 'Read my script with a warm AI voice. Tell me the price first.', 'Clean up this screen recording: cut the pauses, hide the API key, add captions.'],
            'websiteURL': main['homepage'], 'brandColor': COLOUR, 'logo': './assets/icon.png', 'composerIcon': './assets/icon.png'}
    out['.codex-plugin/plugin.json'] = {**basic, 'skills': './skills/', 'interface': face}
    out['.agents/plugins/marketplace.json'] = {'name': market['name'], 'interface': {'displayName': main['author']['name']}, 'plugins': [{'name': main['name'], 'source': {'source': 'local', 'path': './'}, 'policy': {'installation': 'AVAILABLE', 'authentication': 'ON_INSTALL'}, 'category': 'Creativity'}]}
    out['.cursor-plugin/plugin.json'] = {**basic, 'logo': 'assets/icon.png'}
    out['.grok-plugin/plugin.json'] = basic
    out['plugin.json'] = {'$schema': 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json', **basic}
    out['gemini-extension.json'] = {'name': main['name'], 'version': main['version'], 'description': main['description'], 'contextFileName': 'GEMINI.md'}
    out = {k: json.dumps(v, indent=2, ensure_ascii=False) + '\n' for k, v in out.items()}
    for name, (title, about, say) in SHORT.items():
        out[f'skills/{name}/agents/openai.yaml'] = f'interface:\n  display_name: {json.dumps(title)}\n  short_description: {json.dumps(about)}\n  brand_color: "{COLOUR}"\n  default_prompt: {json.dumps(say)}\n'
    for f in sorted((ROOT / 'agents').glob('*.md')):
        head, text = front(f); about = json.dumps(head['description'].strip('"'), ensure_ascii=False)
        out[f'com.github.copilot/agents/{f.stem}.agent.md'] = f'---\nname: "{f.stem}"\ndescription: {about}\n---\n{text}'
        out[f'opencode/agents/{f.stem}.md'] = f'---\ndescription: {about}\nmode: "subagent"\n---\n{text}'
    return out


def main():
    old = [k for k, v in files().items() if not (ROOT / k).is_file() or (ROOT / k).read_text(encoding='utf-8') != v]
    if '--check' in sys.argv: print('\n'.join(f'{k} is out of date' for k in old) or 'All files are up to date'); return 1 if old else 0
    for k in old: (ROOT / k).parent.mkdir(parents=True, exist_ok=True); (ROOT / k).write_text(files()[k], encoding='utf-8'); print(k)
    print(f'{len(old)} files written')


if __name__ == '__main__': sys.exit(main())
