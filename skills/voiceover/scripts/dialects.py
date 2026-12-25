"""How each voice family takes directions, stress, sounds and pauses.

The script says it once: [excited, big smile] This is *really* good. [sigh] [short pause]
A dialect turns that into what one service understands. What a service cannot do is left out, never read aloud.
"""
from __future__ import annotations

import re

from script import Pause, Passage, Sound, plain

# Words people write in directions -> one feeling. The first match in the direction counts first.
FEELINGS = [
    ('whisper', r'whisper|hushed|under (?:the|your|my|their) breath'), ('mysterious', r'myster|secret|conspirat|suspens'),
    ('excited', r'excit|thrill|energetic|upbeat|hyped?|anticipat|enthusias|high energy'), ('cheerful', r'cheer|happ|joy|smil|delight|bright'),
    ('curious', r'curio|intrigu|wonder|inquisit'), ('surprised', r'surpris|amaz|astonish|shock|wow'), ('impressed', r'impress|awe'),
    ('proud', r'proud|triumph|victor'), ('playful', r'playful|teas|mischiev|jok|amus|fun'), ('sarcastic', r'sarcas|ironic|dry|unimpressed'),
    ('relieved', r'reliev|relief'), ('reassuring', r'reassur|comfort|sooth'), ('encouraging', r'encourag|motivat|support'), ('hopeful', r'hope|optimis'),
    ('urgent', r'urgen|warn|alarm|hurry'), ('worried', r'worr|concern|anxious|nervous|uneasy|tense'), ('serious', r'serious|grave|solemn|stern|firm|formal'),
    ('sad', r'\bsad|sorrow|disappoint|melanchol'), ('angry', r'angr|furious|annoy|irritat'), ('confident', r'confiden|assured|authorit|certain'),
    ('thoughtful', r'thought|reflect|pensive|ponder'), ('warm', r'warm|friendly|kind|welcom'), ('calm', r'calm|relax|patient|gentle|steady|clear'),
    ('slow', r'\bslow|deliberate|measured'), ('fast', r'\bfast|quick|rapid|brisk'), ('quiet', r'\bsoft|quiet'), ('loud', r'\bloud|shout'),
]


def feelings(direction: str) -> list:
    """The feelings a direction names, in the order they are written."""
    d = direction.lower(); found = [(m.start(), name) for name, p in FEELINGS for m in [re.search(p, d)] if m]
    return [name for _, name in sorted(found)]


def nearest(direction: str, table: dict) -> str:
    """The fixed word of a service that fits a free direction best, or ''."""
    if direction.lower() in table.values(): return direction.lower()
    return next((table[f] for f in feelings(direction) if f in table), '')


class Dialect:
    """The plain one: no directions, no stress, no sounds."""
    several = False                 # several directions fit into one request
    field = False                   # the direction travels beside the text, in a field of its own
    pauses = False                  # the model can pause by itself
    sounds: dict = {}
    reset = ''                      # written when a passage has no direction after one that had
    beside_table: dict = {}         # one of these fixed words travels beside the text
    def direction(self, d): return ''
    def beside(self, d): return d if self.field else nearest(d, self.beside_table)
    def stress(self, word): return word
    def sound(self, name): return self.sounds.get(name, '')


class Gemini(Dialect):
    several, field, pauses = True, True, True
    sounds = {'laugh': '<laugh>', 'chuckle': '<chuckle>', 'giggle': '<giggle>', 'sigh': '<sigh>', 'breath': '<breath>', 'exhale': '<exhales>', 'gasp': '<gasp>',
              'clear throat': '<throat-clearing>', 'cough': '<cough>', 'short pause': '<short pause>', 'long pause': '<long pause>'}
    def stress(self, word): return word.upper()


class Instructions(Dialect):
    """A free text beside the words, one per request (OpenAI's form)."""
    field = True


class ElevenLabs(Dialect):
    several, pauses = True, True
    sounds = {'laugh': '[laughs]', 'chuckle': '[chuckles]', 'giggle': '[giggles]', 'sigh': '[sighs]', 'breath': '[inhales]', 'exhale': '[exhales]', 'gasp': '[gasps]',
              'clear throat': '[clears throat]', 'cough': '[coughs]', 'short pause': '[short pause]', 'long pause': '[long pause]'}
    def direction(self, d): return f'[{d}]'
    def stress(self, word): return word.upper()


class ElevenLabsOld(Dialect):
    """v2 and Flash read tags in brackets aloud. Only the break mark works."""
    pauses = True
    sounds = {'short pause': '<break time="0.4s" />', 'long pause': '<break time="1.0s" />'}


class Fish(Dialect):
    several, pauses = True, True
    sounds = {'laugh': '[laughing]', 'chuckle': '[chuckling]', 'giggle': '[chuckling]', 'sigh': '[sigh]', 'breath': '[breath]', 'exhale': '[sigh]', 'gasp': '[gasping]',
              'clear throat': '[clear throat]', 'short pause': '[break]', 'long pause': '[long-break]'}
    def direction(self, d): return f'[{d}]'
    def stress(self, word): return f'<emphasis>{word}</emphasis>'


HEYGEN = {'excited': 'excited', 'cheerful': 'cheerful', 'curious': 'curious', 'mysterious': 'as if sharing a secret', 'calm': 'calm', 'warm': 'warm', 'reassuring': 'reassuring',
          'relieved': 'relieved', 'proud': 'proud', 'surprised': 'surprised', 'impressed': 'genuinely impressed', 'worried': 'worried', 'serious': 'serious', 'urgent': 'rushed',
          'sad': 'sad', 'angry': 'angry', 'playful': 'playful', 'sarcastic': 'sarcastic', 'whisper': 'whispers', 'confident': 'confident', 'thoughtful': 'thoughtful',
          'hopeful': 'hopeful', 'encouraging': 'encouraging', 'slow': 'slowly', 'fast': 'quickly', 'quiet': 'softly', 'loud': 'loudly'}


class HeyGen(Dialect):
    """Takes only the tags of its own list, so a free direction becomes the nearest one."""
    several, pauses = True, True
    sounds = {'laugh': '[laughs]', 'chuckle': '[chuckles]', 'giggle': '[giggles]', 'sigh': '[sighs]', 'breath': '[inhales]', 'exhale': '[exhales]', 'gasp': '[gasps]',
              'clear throat': '[clears throat]', 'cough': '[coughs]', 'short pause': '[pause]', 'long pause': '[pause]'}
    def direction(self, d): t = nearest(d, HEYGEN); return f'[{t}]' if t else ''


class Inworld(Dialect):
    several, pauses, reset = True, True, '[reset]'
    sounds = {'laugh': '[laugh]', 'chuckle': '[laugh]', 'giggle': '[laugh]', 'sigh': '[sigh]', 'breath': '[breathe]', 'clear throat': '[clear throat]', 'cough': '[cough]',
              'short pause': '<break time="0.4s" />', 'long pause': '<break time="1s" />'}
    def direction(self, d): return f'[{d.lower()}]'
    def stress(self, word): return word.upper()


class MiniMax(Dialect):
    pauses = True
    sounds = {'laugh': '(laughs)', 'chuckle': '(chuckle)', 'giggle': '(chuckle)', 'sigh': '(sighs)', 'breath': '(breath)', 'exhale': '(exhale)', 'gasp': '(gasps)',
              'clear throat': '(clear-throat)', 'cough': '(coughs)', 'short pause': '<#0.4#>', 'long pause': '<#1.0#>'}
    beside_table = {'excited': 'happy', 'cheerful': 'happy', 'proud': 'happy', 'playful': 'happy', 'surprised': 'surprised', 'impressed': 'surprised', 'sad': 'sad', 'angry': 'angry',
                'worried': 'fearful', 'calm': 'calm', 'reassuring': 'calm', 'serious': 'calm'}


class Cartesia(Dialect):
    """Capitals are spelled out here, so stress is left to the model."""
    pauses = True
    sounds = {'laugh': '[laughter]', 'short pause': '<break time="400ms"/>', 'long pause': '<break time="1s"/>'}
    beside_table = {'excited': 'excited', 'cheerful': 'happy', 'curious': 'curious', 'mysterious': 'mysterious', 'calm': 'calm', 'warm': 'affectionate', 'reassuring': 'sympathetic',
                'relieved': 'content', 'proud': 'proud', 'surprised': 'surprised', 'impressed': 'amazed', 'worried': 'anxious', 'serious': 'determined', 'urgent': 'alarmed', 'sad': 'sad',
                'angry': 'angry', 'sarcastic': 'sarcastic', 'confident': 'confident', 'thoughtful': 'contemplative', 'encouraging': 'enthusiastic'}


class Azure(Dialect):
    pauses = True
    sounds = {'laugh': '[laughter]', 'chuckle': '[laughter]', 'sigh': '[sighing]', 'breath': '[breathing]', 'clear throat': '[throat_clearing]', 'cough': '[coughing]',
              'short pause': '\x02400\x03', 'long pause': '\x021000\x03'}          # turned into <break> after the text is made safe for XML
    beside_table = {'excited': 'excited', 'cheerful': 'happy', 'curious': 'curious', 'mysterious': 'secretive', 'calm': 'calm', 'warm': 'sympathetic', 'reassuring': 'reassuring',
              'relieved': 'reassuring', 'surprised': 'surprised', 'impressed': 'impressed', 'worried': 'concerned', 'serious': 'serious', 'urgent': 'urgent', 'sad': 'sad', 'angry': 'angry',
              'playful': 'amused', 'sarcastic': 'sarcastic', 'whisper': 'whispering', 'confident': 'confident', 'thoughtful': 'reflective', 'hopeful': 'optimistic',
              'encouraging': 'encouraging', 'slow': 'slow', 'fast': 'fast', 'quiet': 'quiet', 'loud': 'shouting'}


VOXTRAL = {'excited': 'excited', 'cheerful': 'happy', 'curious': 'curious', 'calm': 'calm', 'proud': 'proud', 'surprised': 'surprised', 'serious': 'determined', 'urgent': 'urgent',
           'worried': 'tense', 'playful': 'playful', 'confident': 'confident', 'thoughtful': 'reflective', 'sad': 'sad', 'angry': 'angry'}


class Voxtral(Dialect):
    """Tags with fixed values. Keep the tagged sentences short: a tag before a long one can end the sound early."""
    several, pauses = True, True
    sounds = {'short pause': '[pause]', 'long pause': '[pause=long]'}
    def direction(self, d): t = nearest(d, VOXTRAL); return f'[emotion={t}]' if t else ''


class Grok(Dialect):
    pauses = True
    sounds = {'laugh': '[laugh]', 'chuckle': '[chuckle]', 'giggle': '[giggle]', 'sigh': '[sigh]', 'breath': '[breath]', 'exhale': '[exhale]', 'short pause': '[pause]', 'long pause': '[long-pause]'}
    def stress(self, word): return f'<emphasis>{word}</emphasis>'


class Chatterbox(Dialect):
    """The Turbo model performs three sounds. Everything else would be read aloud."""
    sounds = {'laugh': '[laugh]', 'chuckle': '[chuckle]', 'cough': '[cough]'}


def text_of(passages, d: Dialect) -> str:
    """The words of several passages as one text, with the directions inside when the dialect writes them there."""
    out, active = [], False
    for p in passages:
        tag = '' if d.field else d.direction(p.direction) if p.direction else d.reset if active else ''
        active = bool(p.direction) and bool(tag)
        out.append((tag + ' ' if tag else '') + plain(p.items, d.stress, d.sound))
    return re.sub(r'\s+', ' ', ' '.join(out)).strip()


def fit(parts, d: Dialect) -> list:
    """Splits the parts of a step into requests: [(passages, seconds of silence after them)]. Exact pauses are made by us.
    A pause mark the service does not know becomes exact silence too."""
    flat = []
    for p in parts:
        if isinstance(p, Pause): flat.append(p); continue
        items = []
        for i in p.items:
            if isinstance(i, Sound) and i.name.endswith('pause') and not d.pauses:
                if items: flat.append(Passage(p.direction, items)); items = []
                flat.append(Pause(1.0 if i.name.startswith('long') else .4))
            else: items.append(i)
        if items: flat.append(Passage(p.direction, items))
    out, group = [], []
    for p in flat:
        if isinstance(p, Pause):
            if group: out.append([group, p.seconds]); group = []
            elif out: out[-1][1] += p.seconds
            else: out.append([[], p.seconds])
        elif group and not d.several and group[-1].direction != p.direction: out.append([group, None]); group = [p]
        else: group.append(p)
    if group: out.append([group, None])
    return out
