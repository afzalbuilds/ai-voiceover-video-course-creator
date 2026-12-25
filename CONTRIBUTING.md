# Contributing

Thank you for helping. Small corrections are as welcome as new parts.

- **A price, a limit or a rule has changed:** open an issue with a link to the official page. That is enough.
- **A service answers in another way than expected:** open an issue with the command, the message and the model. **Remove your key** and the ID of your cloned voice first.
- **Something looks wrong on a slide:** add the `<section>` of the slide and a picture.

## Run the tests

There is nothing to install except Python 3.9 or newer, ffmpeg 5.1 or newer, and Chrome, Edge or Chromium.

```bash
python3 -m unittest discover -s tests
```

One file for each part: `python3 tests/test_voice.py`, `test_slides.py`, `test_record.py`, `test_video.py`, `test_publish.py`, `test_course.py`. `test_repo.py` checks the links, the files for other agents and that no key is in any file. The tests cost no money. They talk to small stand-in servers on your own computer. Tests for something you do not have are skipped.

## Rules for the code

- Python 3.9 and its standard library, no packages. That is why the plugin works after one command on every computer.
- An error message says what is wrong and what to do now, in one or two sentences.
- A job that can take longer than 20 seconds says how far it is (`talk.progress`), and saves on the way what took time or money.
- Nothing is overwritten that cost money or work. `takes/` is never deleted. A script that writes a file asks `files.make_room` first, or uses `files.save`: what the scripts did not make themselves gets another name.
- Temporary files have a name of their own and go away, also after a mistake.
- Text files are read with `files.read` and written with `encoding='utf-8'`. A test looks for places that forget it.
- Nothing is sent anywhere except to the voice service that the user chose.
- The programs only prepare files. They never upload and never publish.

## Rules for the guides

- Short sentences and simple words. Many readers do not have English as their first language.
- A number has a source, or the note that it is own practice.
- Say when a page was read: "Read on 2026-12-25".
- `SKILL.md` stays short. Details go into `references/`.

## Add a voice service

A service is one file in `skills/voiceover/scripts/providers/`. This is a complete one:

```python
"""Example voices. Docs: https://example.com/docs"""
from __future__ import annotations

import wav
import web
from dialects import Dialect

from . import Provider, Take


class Service(Provider):
    name = 'example'
    keys = ('EXAMPLE_API_KEY',)                 # where the key can be
    default_model = 'voice-1'
    default_voice = 'anna'
    longest = 2000                              # letters in one request
    signup = 'https://example.com/keys'

    def dialect(self, model): return Dialect()                              # how it wants directions and pauses, see dialects.py
    def price(self, model, letters, seconds): return letters * 15 / 1e6     # dollars

    def speak(self, passages, voice, model, before='', after=''):
        text = self.text(passages, model)
        sound, _ = web.request('https://api.example.com/v1/speech', {'text': text, 'voice': voice, 'model': model}, {'Authorization': 'Bearer ' + self.key})
        return Take(wav.from_bytes(sound), 24000, None, self.price(model, len(text), 0))     # 16-bit mono. Word times instead of None, if the service sends them
```

Then:

1. Add the name to `NAMES` in `providers/__init__.py`.
2. If the service has tags for emotions or pauses, write a dialect in `dialects.py`. The dialects there show the four usual kinds: free tags, a fixed list, one word for each request, a field beside the text.
3. Add a test in `tests/test_voice.py` with an answer as in the official documentation. The tests of the other services show how.
4. Write a page in `skills/voiceover/references/`: models, prices, limits, one request that works, the tags, cloning, traps, sources. Add a line to `choose-a-voice.md` and to the table in the README.
5. Say what you really tried: `tested = 'live'` only if a real answer was heard.

Busy servers, wrong keys and broken lines are handled in `web.py`. The key never appears in a message. If a service counts letters in its own way for the bill, for example without the tags, say so in `size(text, model)`, so that the estimate is right.

## Add a theme or an icon

A theme is a CSS file with colours and fonts, see `skills/slides/assets/themes/`. `python3 tests/test_slides.py Themes` measures the contrast. An icon is one line in `skills/slides/assets/icons.js`, drawn on a grid of 64 x 64. Please add only icons that you drew yourself or that are free for everybody (CC0).

## Files for other agents

The manifests for Codex, Cursor, Gemini, Copilot and others are written by a program. Change `.claude-plugin/plugin.json`, a skill or an agent, and then run:

```bash
python3 tools/ports.py
```

## Please keep out

Keys, IDs of cloned voices, recordings of people, texts and videos of others, and the folders `build/` and `takes/`.
