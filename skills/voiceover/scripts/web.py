"""Requests with patience: waits and repeats when a service is busy, and never prints a key."""
from __future__ import annotations

import http.client
import ipaddress
import json
import random
import re
import sys
import time
import urllib.error
import urllib.request
import uuid
from urllib.parse import quote, urlsplit  # noqa: F401  (quote is used by the services)

AGENT = 'video-course-creator/1.0'


class ServiceError(Exception):
    def __init__(self, status, message): super().__init__(f'HTTP {status}: {message}' if 100 <= status < 600 else message); self.status = status; self.message = message


def clean(message: str, headers: dict) -> str:
    for v in headers.values():
        for part in re.split(r'\s+', str(v)):
            if len(part) > 12: message = message.replace(part, '***')
    return re.sub(r'\s+', ' ', message)[:500]


def local(url: str) -> bool:
    """This computer, or one in the same house."""
    host = urlsplit(url).hostname or ''
    if host == 'localhost' or host.endswith(('.localhost', '.local')): return True
    try: return ipaddress.ip_address(host).is_private
    except ValueError: return False


class Careful(urllib.request.HTTPRedirectHandler):
    """Follows a redirect, but another computer never gets the key."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl); a, b = urlsplit(req.full_url), urlsplit(newurl)
        if new and not (a.hostname == b.hostname and a.port == b.port and b.scheme in ('https', a.scheme)): new.headers = {k: v for k, v in new.headers.items() if k.lower() in ('user-agent', 'accept')}
        return new


OPENER, TOLD = urllib.request.build_opener(Careful), set()


def once(text: str):
    """One line for each kind of trouble, not one for each piece."""
    kind = re.sub(r'\d+', '', text)
    if kind not in TOLD: TOLD.add(kind); print('  ' + text, file=sys.stderr, flush=True)


def request(url, body=None, headers=None, method=None, timeout=240, tries=6, say=once):
    """(bytes, headers). body may be a dict (sent as JSON) or bytes."""
    headers = {'User-Agent': AGENT, **(headers or {})}; host = urlsplit(url).hostname or url; lost = 0
    if isinstance(body, (dict, list)): body = json.dumps(body).encode(); headers.setdefault('Content-Type', 'application/json')
    for n in range(tries):
        try:
            with OPENER.open(urllib.request.Request(url, body, headers, method=method), timeout=timeout) as r:
                return r.read(), r.headers
        except (ValueError, http.client.InvalidURL): raise ServiceError(0, f'the address or the key for {host} holds something that cannot be sent. Look for spaces, line breaks and other letters') from None      # the message of Python shows the key
        except urllib.error.HTTPError as e:
            try: message = clean(e.read().decode(errors='replace'), headers)
            except (OSError, http.client.HTTPException): message = str(e.reason)
            daily = e.code == 429 and re.search(r'per ?day|perday|daily|quota exceeded for the day', message, re.I)
            if e.code not in (408, 409, 425, 429, 500, 502, 503, 504, 529) or n == tries - 1 or daily: raise ServiceError(e.code, message) from None
            hint = e.headers.get('Retry-After') or (re.search(r'(?:retry in|retryDelay"?: ?"?)\s*([\d.]+)', message) or [0, ''])[1]
            wait = min(75.0, float(hint) + 1 if re.fullmatch(r'[\d.]+', str(hint)) else 2 ** n + random.random())
            say(f'{host} is busy, trying again in {wait:.0f} s')
        except urllib.error.URLError as e:                      # the request never arrived, so it cost nothing
            if n >= min(tries, 4) - 1: raise ServiceError(0, f'no connection to {host}: {clean(str(e.reason), headers)}') from None
            wait = 2 ** n + random.random(); say(f'no connection to {host}, trying again')
        except (OSError, http.client.HTTPException) as e:       # it arrived, but the answer got lost. The service may have done the work and billed it
            lost += 1
            if n == tries - 1 or body is not None and lost > 1: raise ServiceError(0, f'{host} did not finish its answer ({type(e).__name__}). It may have billed this all the same, so I do not ask again and again') from None
            wait = 2 ** n + random.random(); say(f'the answer of {host} got lost, asking once more' + ('. The service may bill both' if body is not None else ''))
        time.sleep(wait)
    raise ServiceError(0, 'no answer')


def get_json(url, headers=None, **more): return json.loads(request(url, None, headers, **more)[0])


def post_json(url, body, headers=None, **more): return json.loads(request(url, body, headers, **more)[0])


def form(fields: dict, files: dict):
    """A form with files as (body, content type). files: {field: (name, bytes, type)}"""
    line = uuid.uuid4().hex; out = b''
    for k, v in fields.items():
        out += f'--{line}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for k, (name, data, kind) in files.items():
        out += f'--{line}\r\nContent-Disposition: form-data; name="{k}"; filename="{name}"\r\nContent-Type: {kind}\r\n\r\n'.encode() + data + b'\r\n'
    return out + f'--{line}--\r\n'.encode(), f'multipart/form-data; boundary={line}'


def events(raw: bytes) -> list:
    """The JSON messages of a text/event-stream answer."""
    out = []
    for block in re.split(r'\r?\n\r?\n', raw.decode(errors='replace')):
        data = '\n'.join(x[5:].lstrip() for x in block.splitlines() if x.startswith('data:'))
        if data and data != '[DONE]':
            try: out.append(json.loads(data))
            except ValueError: pass
    return out
