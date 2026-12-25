"""Speech recognition on this computer: what was said, and when each word was said.

Uses the first of these that is installed: whisper.cpp (whisper-cli and a model file), the Python packages
faster-whisper or openai-whisper. Nothing is sent to a server.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import time
from functools import lru_cache
from pathlib import Path

import talk
import wav

PRESETS = {'tiny', 'tiny.en', 'base', 'base.en', 'small', 'small.en', 'medium', 'medium.en', 'large.v1', 'large.v2', 'large.v3', 'large.v3.turbo'}
PLACES = ['~/whisper-models', '~/.cache/whisper.cpp', '~/.cache/whisper-cpp', '~/whisper.cpp/models', '~/models', './models', '/opt/homebrew/share/whisper-cpp', '/usr/local/share/whisper-cpp', '/usr/share/whisper.cpp-models']
MODEL, SMALL = 'ggml-large-v3-turbo-q5_0.bin', 'ggml-small-q5_1.bin'


def get(model: str) -> str: return f'curl -L --create-dirs -o ~/whisper-models/{model} https://huggingface.co/ggerganov/whisper.cpp/resolve/main/{model}'


def how() -> str:
    """The shortest way to a recognizer on this computer."""
    model = get(MODEL)
    if shutil.which('whisper-cli'): return 'whisper.cpp is here, only its model is missing (574 MB): ' + model
    if sys.platform == 'darwin': return 'brew install whisper-cpp, and then its model (574 MB): ' + model
    if sys.prefix == sys.base_prefix and (Path(sysconfig.get_path('stdlib')) / 'EXTERNALLY-MANAGED').is_file():       # most Linux systems do not let pip into their own Python
        return 'python3 -m venv ~/whisper && ~/whisper/bin/pip install faster-whisper. Then start these programs with ~/whisper/bin/python'
    return ('python' if sys.platform == 'win32' else 'python3') + ' -m pip install faster-whisper'


def missing() -> str: return 'No speech recognition found. It checks the words and times the captions. The easiest way:\n    ' + how()


# Without a hint the recognizer sometimes writes everything small and without full stops. One tidy sentence before the start prevents that.
TIDY = {'en': "Hello, and welcome. Let's begin.", 'de': 'Hallo, und willkommen. Fangen wir an.', 'es': 'Hola, y bienvenidos. Empecemos.', 'fr': 'Bonjour, et bienvenue. Commençons.', 'it': 'Ciao, e benvenuti. Cominciamo.',
        'pt': 'Olá, e bem-vindos. Vamos começar.', 'nl': 'Hallo, en welkom. Laten we beginnen.', 'pl': 'Cześć, i witajcie. Zaczynajmy.', 'tr': 'Merhaba, ve hoş geldiniz. Başlayalım.', 'ru': 'Здравствуйте, и добро пожаловать. Начнём.',
        'id': 'Halo, dan selamat datang. Mari kita mulai.', 'hi': 'नमस्ते, और स्वागत है। चलिए शुरू करते हैं।', 'ur': 'السلام علیکم، اور خوش آمدید۔ آئیے شروع کرتے ہیں۔', 'ar': 'مرحبًا، وأهلًا بكم. لنبدأ.', 'zh': '你好，欢迎。我们开始吧。', 'ja': 'こんにちは、ようこそ。始めましょう。', 'ko': '안녕하세요, 환영합니다. 시작하겠습니다.'}


def model_file() -> Path | None:
    if os.environ.get('WHISPER_MODEL'): return Path(os.environ['WHISPER_MODEL']).expanduser()
    found = [f for p in PLACES for f in Path(p).expanduser().glob('ggml-*.bin') if 'silero' not in f.name and 'encoder' not in f.name]
    order = ['large-v3-turbo', 'large-v3', 'large-v2', 'medium', 'small', 'base', 'tiny']
    found.sort(key=lambda f: next((i for i, o in enumerate(order) if o in f.name), 99))
    return found[0] if found else None


def engine() -> str:
    """'whisper.cpp', 'faster-whisper', 'openai-whisper' or '' when nothing is installed."""
    if shutil.which('whisper-cli') and model_file(): return 'whisper.cpp'
    if importlib.util.find_spec('faster_whisper'): return 'faster-whisper'
    if shutil.which('whisper'): return 'openai-whisper'
    return ''


def hear(files: list, language: str = 'en', names=None) -> list:
    """For every sound file: {'text': str, 'words': [(word, start, end)]}, times in seconds.

    For captions give names: a list of names and technical words, or an empty one. It then writes tidy sentences and spells
    these words as you do. Leave it out when you check a voice, because a hint makes it hear what it expects."""
    which = engine()
    if not which: raise SystemExit(missing())
    if not files: return []
    code = (language or 'en').split('-')[0].lower(); hint = '' if names is None else ' '.join(x for x in (TIDY.get(code, ''), ', '.join(names)[:600] + '.' if names else '') if x)
    with tempfile.TemporaryDirectory(prefix='listen-') as tmp:
        try: return {'whisper.cpp': _cpp, 'faster-whisper': _faster, 'openai-whisper': _openai}[which](files, code, Path(tmp), hint)
        except Exception as e: raise SystemExit(f'The speech recognizer {which} does not work here: {type(e).__name__}: {e}') from None      # it is a program of others, and changes without us


def in_portions(files: list, language: str = 'en', what='takes heard'):
    """Like hear, but gives [(number of the file, result)] in portions of about 20 seconds of work, so that you can save them. A slow computer or a stopped program then goes on where it was."""
    done, size, began, tell = 0, 1, time.monotonic(), talk.progress(len(files), what)
    while done < len(files):
        yield list(enumerate(hear(files[done:done + size], language), done)); first = not done; done = min(len(files), done + size)
        each = (time.monotonic() - began) / done; size = max(1, min(40, round(20 / max(each, .01)))); tell(done)
        if first and each > 12 and done < len(files):
            print(f'  This computer needs {each:.0f} s to listen to one piece, so {len(files)} take about {talk.span(each * len(files))}. You can stop me and start again, what I heard is kept', flush=True)
            if engine() == 'whisper.cpp' and 'large' in model_file().name: print(f'  A smaller model is much faster, but it makes more mistakes: {get(SMALL)}, and then set WHISPER_MODEL=~/whisper-models/{SMALL}', flush=True)


def _small(f, to, *more):
    """One channel with 16 kHz, as the recognizers want it."""
    if subprocess.run([wav.ffmpeg(), '-v', 'error', '-y', '-i', str(f), *more, '-ar', '16000', '-ac', '1', str(to)], stderr=subprocess.DEVNULL).returncode: raise SystemExit(f'{f} has no sound that I can read')


def _cpp(files, language, tmp, hint=''):
    model = model_file(); preset = re.sub(r'-q\d.*$', '', model.stem.replace('ggml-', '', 1)).replace('large-v', 'large.v').replace('v3-turbo', 'v3.turbo')
    exact = ['--dtw', preset, '-nfa'] if preset in PRESETS else []          # the precise word times, about 0.1 to 0.4 s accurate
    out = [None] * len(files)
    for pad in (0.4, 1.7, 3.3, 5):          # the recognizer can crash on a tiny rest of sound at the end. Silence behind the voice helps
        todo = [i for i, x in enumerate(out) if x is None]
        if not todo: break
        for group in ([todo] if pad == 0.4 else [[i] for i in todo]):
            small = {i: tmp / f'{i}-{pad}.wav' for i in group}
            for i in group: _small(files[i], small[i], '-af', f'apad=pad_dur={pad}')
            subprocess.run(['whisper-cli', '-m', str(model), '-l', language, '-ml', '1', '-sow', '-ojf', *exact, *(['--prompt', hint] if hint else []), '-np', *map(str, small.values())], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for i in group:
                j = Path(str(small[i]) + '.json')
                if j.exists():
                    try: out[i] = _read_cpp(json.loads(j.read_text(encoding='utf-8', errors='replace')))
                    except (ValueError, KeyError): pass
    if None in out: raise SystemExit(f'the speech recognizer failed on {files[out.index(None)]}')
    return out


def _read_cpp(data):
    text, words = '', []
    for part in data['transcription']:
        text += part['text']; bare = part['text'].strip()
        if not re.search(r'\w', bare): continue
        exact = [t['t_dtw'] / 100 for t in part.get('tokens', []) if t.get('t_dtw', -1) >= 0 and re.search(r'\w', t['text'])]
        a, b = (exact[0] - .17, exact[-1] + .2) if exact else (part['offsets']['from'] / 1000, part['offsets']['to'] / 1000)
        if text and not part['text'].startswith(' ') and words and not re.search(r'\s$', text[:len(text) - len(part['text'])]): words[-1] = (words[-1][0] + bare, words[-1][1], b)
        else: words.append((bare, max(0.0, a), b))
    return {'text': re.sub(r'\s+', ' ', text).strip(), 'words': words}


@lru_cache(maxsize=1)
def _model(name):
    from faster_whisper import WhisperModel
    load = lambda here: WhisperModel(name, device='auto', compute_type='auto', local_files_only=here)
    try: return load(True)                                                    # asks no server when the model is on this computer
    except Exception: print(f'  faster-whisper loads its model "{name}" now. This happens only once, and can take some minutes', flush=True); return load(False)


def _faster(files, language, tmp, hint=''):
    import numpy                                                              # comes with faster-whisper
    model, out = _model(os.environ.get('WHISPER_MODEL', 'small')), []
    for i, f in enumerate(files):                                             # it gets the sound and not the file: its own reader fails with new versions of the package "av"
        _small(f, tmp / f'{i}.wav'); a = numpy.frombuffer(wav.read(tmp / f'{i}.wav')[0], dtype=numpy.int16).astype(numpy.float32) / 32768
        parts, _ = model.transcribe(a, language=language, word_timestamps=True, initial_prompt=hint or None); parts = list(parts)
        out.append({'text': ' '.join(p.text.strip() for p in parts), 'words': [(w.word.strip(), w.start, w.end) for p in parts for w in p.words or []]})
    return out


def _openai(files, language, tmp, hint=''):
    small = [tmp / f'{i}.wav' for i in range(len(files))]                    # its results are named after the files, and all takes are called 1.wav
    for f, s in zip(files, small): _small(f, s)
    p = subprocess.run(['whisper', *map(str, small), '--model', os.environ.get('WHISPER_MODEL', 'small'), '--language', language, '--word_timestamps', 'True', '--output_format', 'json', '--output_dir', str(tmp), *(['--initial_prompt', hint] if hint else [])],
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, encoding='utf-8', errors='replace')
    out = []
    for s in small:
        if not s.with_suffix('.json').is_file(): raise SystemExit('the speech recognizer "whisper" failed: ' + (p.stderr.strip()[-300:] or f'no result, code {p.returncode}'))
        d = json.loads(s.with_suffix('.json').read_text(encoding='utf-8'))
        out.append({'text': d['text'].strip(), 'words': [(w['word'].strip(), w['start'], w['end']) for p in d['segments'] for w in p.get('words', [])]})
    return out


if __name__ == '__main__':
    import sys
    if len(sys.argv) < 2: print(engine() or missing(), model_file() or '')
    for name, r in zip(sys.argv[1:], hear(sys.argv[1:])):
        print(name, '|', r['text']); print('  ', ' '.join(f'{w}@{a:.2f}' for w, a, b in r['words']))
