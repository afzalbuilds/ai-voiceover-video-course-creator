"""What a program says while it works: in UTF-8 on every system, every line at once, and how long a job will still take."""
from __future__ import annotations

import errno
import io
import os
import sys
import time


class Patient(io.FileIO):
    """Somebody who stops reading, for example "| head", must not stop a program in the middle of paid work."""
    def write(self, data):
        try: return super().write(data)
        except OSError as e:
            if isinstance(e, BrokenPipeError) or os.name == 'nt' and e.errno == errno.EINVAL: return len(data)      # Windows has another name for it
            raise


def set_up():
    for name in ('stdout', 'stderr'):
        s = getattr(sys, name)
        if not hasattr(s, 'reconfigure') or isinstance(getattr(s.buffer, 'raw', None), Patient): continue
        s.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
        try: number = None if s.isatty() else s.fileno()
        except (OSError, ValueError): continue                      # the text goes to another program part, as in tests
        if number is not None: s.flush(); setattr(sys, name, io.TextIOWrapper(io.BufferedWriter(Patient(number, 'w', closefd=False)), 'utf-8', 'replace', line_buffering=True))


def span(seconds: float) -> str: return f'{seconds:.0f} s' if seconds < 90 else f'{seconds / 60:.0f} min'


def progress(total: int, what: str, every=20.0):
    """A function that takes the number that is done. A person sees one line that changes. An agent or a log gets a new line now and then, with the time that is left."""
    live, began = sys.stderr.isatty(), time.monotonic(); told = [began]

    def step(done: int):
        now = time.monotonic()
        if live: print('\r' + (f'  {done} of {total} {what}'.ljust(60) if done < total else ' ' * 60 + '\r'), end='', file=sys.stderr, flush=True)
        elif 0 < done < total and now - told[0] >= every: told[0] = now; print(f'  {done} of {total} {what}, about {span((now - began) / done * (total - done))} left', flush=True)
    return step
