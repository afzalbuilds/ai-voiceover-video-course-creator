"""Reads a lesson script: one Markdown file with the words, the way to say them, and notes for the picture.

    ---
    title: What a message broker does
    provider: gemini
    voice: Charon
    ---
    ## One phone, ten sensors                  a scene: one slide or one shot
    [excited, big smile] Imagine ten sensors.  a paragraph is one step of the scene
    > the phone appears                        a note for the picture, never spoken

    [pause 1.5]                                silence, in seconds
    Open port {1883|eighteen eighty-three}.    captions show the left side, the voice says the right side
    This is *really* important.                stress
    Well [sigh] that failed.                   a single sound at one point
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

from files import read

LETTERS_PER_SECOND = 14.3          # calm teaching pace, about 150 words a minute

# A sound a person makes, or a pause the voice model makes itself. Everything else in [brackets] is a direction.
SOUNDS = {
    'laugh': 'laugh', 'laughs': 'laugh', 'laughter': 'laugh', 'chuckle': 'chuckle', 'chuckles': 'chuckle',
    'giggle': 'giggle', 'giggles': 'giggle', 'sigh': 'sigh', 'sighs': 'sigh', 'breath': 'breath', 'breathes': 'breath',
    'inhale': 'breath', 'inhales': 'breath', 'exhale': 'exhale', 'exhales': 'exhale', 'gasp': 'gasp', 'gasps': 'gasp',
    'clear throat': 'clear throat', 'clears throat': 'clear throat', 'cough': 'cough', 'coughs': 'cough',
    'short pause': 'short pause', 'long pause': 'long pause',
}
HAN = r'\u3400-\u9fff'                                                 # signs that are a whole word or half a word
CJK = r'\u3040-\u30ff' + HAN                                            # Chinese and Japanese signs
NO_SPACE = re.compile(r'[\u2e80-\u9fff\uff00-\uff60]')                   # Chinese and Japanese write without spaces. Thai puts one between phrases, and that one stays
WIDE = re.compile(r'[\u3000-\u303f\uff00-\uff0f\uff1a-\uff20\uff3b-\uff40\uff5b-\uff65]')      # wide punctuation brings its own space
SIGN = re.compile(r'[「『（《【“‘(]*(?:[' + CJK + r']|[^\s' + CJK + r'、。，．！？：；…」』）》】”’]+)[、。，．！？：；…」』）》】”’),.!?:;]*')


RIGHT_TO_LEFT = {'ar', 'fa', 'ur', 'he', 'iw', 'yi', 'ps', 'sd', 'ug', 'dv', 'ckb', 'ku'}


def side(language) -> str:
    """In which direction a language is written, as HTML names it."""
    return 'rtl' if re.split(r'[-_]', language or 'en')[0].lower() in RIGHT_TO_LEFT else 'ltr'


def join(words) -> str:
    """Words as a text, with spaces only where the writing has them."""
    out = ''
    for w in words: out += (' ' if out and w and not (NO_SPACE.match(w[0]) and NO_SPACE.match(out[-1]) or WIDE.match(w[0]) or WIDE.match(out[-1])) else '') + w
    return out


PAUSE = re.compile(r'^pause\s+([\d.]+)\s*s?$', re.I)
BRACKET = re.compile(r'\[([^\[\]]+)\](?!\()')


@dataclass
class Word:
    shown: str                     # as written in the captions
    spoken: str                    # as sent to the voice
    stress: bool = False


@dataclass
class Sound:
    name: str


@dataclass
class Pause:
    seconds: float


@dataclass
class Passage:
    direction: str                 # how it is said, '' for plain
    items: list                    # Word and Sound


@dataclass
class Step:
    scene: int                     # counted from 1, like the slides
    number: int
    line: int                      # line in the file, for messages
    parts: list                    # Passage and Pause
    notes: list = field(default_factory=list)

    @property
    def id(self): return f'{self.scene}.{self.number}'

    @property
    def words(self): return [w for p in self.parts if isinstance(p, Passage) for w in p.items if isinstance(w, Word)]

    @property
    def shown(self): return join(w.shown for w in self.words if w.shown)

    @property
    def spoken(self): return join(w.spoken for w in self.words if w.spoken)

    @property
    def seconds(self):
        return (len(self.spoken) + 2 * len(re.findall('[' + CJK + ']', self.spoken))) / LETTERS_PER_SECOND + sum(p.seconds for p in self.parts if isinstance(p, Pause))


@dataclass
class Scene:
    title: str
    line: int
    steps: list = field(default_factory=list)
    notes: list = field(default_factory=list)


@dataclass
class Script:
    path: Path
    meta: dict
    scenes: list
    silent: list = field(default_factory=list)          # scenes without words. They get no time and no slide

    @property
    def title(self): return self.meta.get('title') or self.path.stem

    @property
    def steps(self): return [s for scene in self.scenes for s in scene.steps]

    @property
    def seconds(self): return sum(s.seconds for s in self.steps) + .5 * len(self.steps) + .5 * len(self.scenes)

    @property
    def mark(self):
        """Becomes another one when anything changes that can be heard. Colours and notes do not count."""
        about = sorted((k, v) for k, v in self.meta.items() if k not in ('theme', 'format', 'music'))
        return hashlib.sha1(repr([about, [(s.title, [x.parts for x in s.steps]) for s in self.scenes]]).encode()).hexdigest()[:12]


def plain(items, stress=None, sound=None) -> str:
    """The items as text for a voice. stress(word) and sound(name) return how a service writes them."""
    out = []
    for i in items:
        if isinstance(i, Sound):
            out.append(sound(i.name) if sound else '')
        elif i.spoken:
            if i.stress and stress:
                a, core, b = re.match(r'^(\W*)(.*?)(\W*)$', i.spoken, re.S).groups()
                out.append(a + stress(core) + b)
            else:
                out.append(i.spoken)
    return re.sub(r'\s+', ' ', join(x for x in out if x)).strip()


def number(meta: dict, name: str, usual: float) -> float:
    try: return float(meta.get(name) or usual)
    except ValueError: raise SystemExit(f'"{name}" has to be a number, not "{meta[name]}"') from None


def read_lexicon(folder: Path) -> dict:
    """pronunciation.txt next to the script or in a folder above it. Lines: written = spoken"""
    words = {}
    for d in [folder, *list(folder.parents)[:3]]:
        f = d / 'pronunciation.txt'
        if f.is_file():
            for line in read(f).splitlines():
                if '=' in line and not line.lstrip().startswith('#'):
                    a, b = (x.strip() for x in line.split('=', 1))
                    if a and b: words.setdefault(a, b)
    return words


def read_course(folder: Path) -> dict:
    """course.txt in the folder or above it holds what all lessons share. Lines: provider = gemini, or provider: gemini as in a script"""
    for d in [folder, *list(folder.parents)[:3]]:
        f = d / 'course.txt'
        if f.is_file():
            pairs = (re.match(r'\s*([^#=:][^=:]*?)\s*[=:]\s*(.*?)\s*$', line) for line in read(f).splitlines()); return {m[1].lower(): m[2] for m in pairs if m and m[2]}
    return {}


def apply_lexicon(text: str, words: dict) -> str:
    if not words: return text
    find = re.compile(r'(?<!\w)(' + '|'.join(map(re.escape, sorted(words, key=len, reverse=True))) + r')(?!\w)')
    parts = re.split(r'(\{[^{}]*\}|\[[^\[\]]*\])', text)            # leave {shown|spoken} and [directions] alone
    return ''.join(p if i % 2 else find.sub(lambda m: '{' + m[1] + '|' + words[m[1]] + '}', p) for i, p in enumerate(parts))


def split_words(text: str) -> list:
    text = re.sub(r'\{[^{}]*\}', lambda m: re.sub(r'\s', '\x00', m[0]), text)
    text = re.sub(r'(?<![\w*])(\*{1,2})(?=\S)([^*\n]+?)(?<=\S)\1(?![\w*])', lambda m: ' '.join('\x01' + w for w in m[2].split()), text)
    text = re.sub(r'`([^`]*)`', r'\1', text)
    out = []
    for chunk in text.split():
        stress = '\x01' in chunk
        chunk = chunk.replace('\x01', '')
        shown = re.sub(r'\{([^{}|]*)\|([^{}]*)\}', r'\1', chunk).replace('\x00', ' ').strip()
        spoken = re.sub(r'\{([^{}|]*)\|([^{}]*)\}', r'\2', chunk).replace('\x00', ' ').strip()
        if not re.search(r'\w', shown + spoken):                    # a dash or a lone sign belongs to the word before it
            if out: out[-1].shown = (out[-1].shown + ' ' + shown).strip(); out[-1].spoken = (out[-1].spoken + ' ' + spoken).strip()
            continue
        if shown == spoken and not stress and re.search('[' + CJK + ']', shown): out += [Word(x, x) for x in SIGN.findall(shown)]       # every sign is a word, so that captions can break and pictures can wait for it
        else: out.append(Word(shown, spoken, stress))
    return out


def split_paragraph(text: str, default: str) -> list:
    """Passages and pauses of one paragraph. A direction holds until the next one or the end of the paragraph."""
    parts, direction, items, at = [], default, [], 0

    def close():
        nonlocal items
        if items: parts.append(Passage(direction, items))
        items = []
    for m in BRACKET.finditer(text):
        items += split_words(text[at:m.start()]); at = m.end()
        inside = re.sub(r'\s+', ' ', m[1]).strip()
        pause = PAUSE.match(inside)
        if pause: close(); parts.append(Pause(float(pause[1])))
        elif inside.lower() in SOUNDS: items.append(Sound(SOUNDS[inside.lower()]))
        else: close(); direction = '' if inside.lower() in ('plain', 'reset', 'normal') else inside
    items += split_words(text[at:]); close()
    return parts


def parse(text: str, path='script.md', lexicon: dict | None = None, course: dict | None = None, force: dict | None = None) -> Script:
    lines, meta, start = text.replace('\r\n', '\n').split('\n'), {k: v for k, v in (course or {}).items() if k != 'title'}, 0
    if lines and lines[0].strip() == '---':
        for n in range(1, len(lines)):
            if lines[n].strip() == '---': start = n + 1; break
            if ':' in lines[n]:
                k, v = lines[n].split(':', 1); meta[k.strip().lower()] = v.strip().strip('"\'')
    meta.update({k: v for k, v in (force or {}).items() if v})
    body = re.sub(r'<!--.*?-->', lambda m: '\n' * m[0].count('\n'), '\n'.join(lines[start:]), flags=re.S).split('\n')
    scenes, para, first, lead, fence = [], [], 0, [], False
    default = meta.get('style', '')

    def scene(title='', line=1): scenes.append(Scene(title, line)); return scenes[-1]

    def close():
        nonlocal para, lead
        if not para: return
        parts = split_paragraph(apply_lexicon(' '.join(para), lexicon or {}), default); para = []
        here = scenes[-1] if scenes else scene(meta.get('title', ''), first)
        if any(isinstance(p, Passage) for p in parts):
            here.steps.append(Step(len(scenes), len(here.steps) + 1, first, lead + parts)); lead = []
        elif here.steps: here.steps[-1].parts += parts
        else: lead += parts
    for n, line in enumerate(body, start + 1):
        bare = line.strip()
        if bare.startswith(('```', '~~~')): close(); fence = not fence; continue
        if fence: continue
        if re.match(r'^##\s+', bare): close(); lead = []; scene(re.sub(r'^##\s+', '', bare), n)
        elif re.match(r'^#\s+', bare): close(); meta.setdefault('title', re.sub(r'^#\s+', '', bare))
        elif bare.startswith('#'): close()
        elif bare.startswith('>'):
            note = bare.lstrip('> ').strip(); close()
            if scenes: (scenes[-1].steps[-1].notes if scenes[-1].steps else scenes[-1].notes).append(note)
        elif not bare: close()
        else:
            if not para: first = n
            para.append(bare)
    close(); full = [s for s in scenes if s.steps] or scenes
    for i, s in enumerate(full, 1):                                 # numbers count the scenes that are left, like the slides
        for x in s.steps: x.scene = i
    return Script(Path(path), meta, full, [s for s in scenes if not s.steps and s not in full])


def load(path, **force) -> Script:
    path = Path(path)
    if path.is_dir(): path = path / 'script.md'
    if not path.is_file(): raise SystemExit(f'There is no script at {path}')
    here = path.resolve().parent
    s = parse(read(path), path, read_lexicon(here), read_course(here), force)
    if not s.steps: raise SystemExit(f'{path} holds no text to speak')
    return s


# ---- things a voice stumbles over, and things that age ----
HARD = [
    (r'https?://\S+|www\.\S+', 'a web address. Show it on the slide and say its name'),
    (r'\b\d{1,3}(?:\.\d{1,3}){3}\b', 'an IP address. Write how it is said: {192.168.1.10|one ninety-two dot ...}'),
    (r'(?<![\d.])\d+\.\d+\.\d+(?!\.?\d)', 'a version number. Write how it is said: {3.1.1|three point one point one}'),
    (r'(?<![\w.,])\d{4,}(?![\w%]|[.,]\d)', 'a long number. Is it a year, a port or a quantity? Example: {1883|eighteen eighty-three}'),
    (r'\w+[_/\\]\w+', 'a path or name with signs. Say what it is and show it on the slide'),
    (r'->|=>|[<>=|~^]|&&', 'a sign that is not a word'),
    (r'(?<!\w)-{1,2}[A-Za-z]\b', 'an option. A single letter is easily swallowed: say "the debug option"'),
]
AGES = re.compile(r'\b(currently|right now|at the moment|latest version|newest version|as of (?:today|now|20\d\d)|this year|last year|recently|coming soon)\b', re.I)
FILLER = re.compile(r'\b(basically|actually|obviously|simply|just|very very|kind of|sort of|in order to|as you can see)\b', re.I)


def advice(s: Script) -> list:
    """[(line, level, message)] with level 'fix' or 'look'."""
    out = [(x.line, 'fix', f'scene "{x.title}" has no words, so it gets no time in the video. Write a sentence for it, or take it out') for x in s.silent]
    for scene in s.scenes:
        if sum(x.seconds for x in scene.steps) > 60 and len(scene.steps) < 3:
            out.append((scene.line, 'look', f'scene "{scene.title}": over a minute with {len(scene.steps)} step(s). Let something change on screen more often'))
    for step in s.steps:
        spoken = step.spoken
        for pattern, why in HARD:
            for m in re.finditer(pattern, spoken): out.append((step.line, 'fix', f'{step.id}: "{m[0]}" is {why}'))
        if step.seconds > 25: out.append((step.line, 'look', f'{step.id}: about {step.seconds:.0f} seconds without a new step. Split the paragraph'))
        if len(step.words) < 5: out.append((step.line, 'look', f'{step.id}: only {len(step.words)} words. Very short pieces can sound rushed. Join it with a neighbour if you can'))
        for sentence in re.split(r'(?<=[.!?])\s+', spoken):
            if len(sentence.split()) > 28: out.append((step.line, 'look', f'{step.id}: a sentence with {len(sentence.split())} words is hard to follow by ear: "{sentence[:50]}..."'))
        for m in AGES.finditer(spoken): out.append((step.line, 'look', f'{step.id}: "{m[0]}" will be wrong one day. Put dates, prices and versions on the slide, which is easy to change'))
        for p in step.parts:
            if isinstance(p, Passage) and len(p.direction) > 70: out.append((step.line, 'look', f'{step.id}: the direction is long ({len(p.direction)} letters). Short ones are followed better'))
    fillers = [m[0].lower() for x in s.steps for m in FILLER.finditer(x.spoken)]
    for f in sorted(set(fillers)):
        if fillers.count(f) > 3: out.append((1, 'look', f'"{f}" is used {fillers.count(f)} times'))
    directions = [p.direction for x in s.steps for p in x.parts if isinstance(p, Passage)]
    if len(directions) > 6 and len(set(directions)) == 1 and s.meta.get('provider') != 'system':        # the voice of the computer takes no directions
        out.append((1, 'look', 'every line has the same direction. A voice that never changes sounds flat: vary it where the content changes' if directions[0] else 'no line has a direction, so the voice has to guess the mood. Write one in front of a sentence: [calm, warm]'))
    return out


if __name__ == '__main__':
    import sys
    x = load(sys.argv[1])
    for step in x.steps:
        for p in step.parts: print(step.id, p.seconds if isinstance(p, Pause) else (p.direction, plain(p.items)))
