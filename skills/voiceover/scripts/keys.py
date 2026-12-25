"""Finds API keys without ever showing them: first the environment, then the password store of the computer."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys

STORE = 'video-course-creator'     # name of the entry in the password store


def find(provider: str, names: tuple) -> str:
    for n in names:
        if os.environ.get(n, '').strip(): return os.environ[n].strip()
    try:
        if sys.platform == 'darwin':
            cmd = ['security', 'find-generic-password', '-s', STORE, '-a', provider, '-w']
        elif shutil.which('secret-tool'):
            cmd = ['secret-tool', 'lookup', 'service', STORE, 'account', provider]
        else:
            return ''
        return subprocess.run(cmd, capture_output=True, encoding='utf-8', errors='replace', timeout=20).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ''


def how_to_store(provider: str, names: tuple) -> str:
    if sys.platform == 'darwin':
        first = f'security add-generic-password -U -s {STORE} -a {provider} -w'
        return f'Store the key once (you are asked for it and it is not shown):\n    {first}\nor set the environment variable {names[0]} in your own shell profile.'
    if shutil.which('secret-tool'):
        return f'Store the key once (you are asked for it):\n    secret-tool store --label="{provider} key" service {STORE} account {provider}\nor set the environment variable {names[0]}.'
    return f'Set the environment variable {names[0]} in your own shell profile or in the Windows settings. Do not write it into the project.'


def checked(key: str, name: str) -> str:
    """A key with a line break or a strange letter cannot be sent, and Python would print it in the error."""
    if not re.fullmatch(r'[\x21-\x7e]*', key): raise SystemExit(f'The key for {name} holds a space, a line break or a letter that no key has. Copy only the key itself and store it again')
    return key
