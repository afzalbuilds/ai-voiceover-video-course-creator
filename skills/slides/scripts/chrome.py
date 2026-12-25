"""Drives Chrome, Edge or Chromium through its debugging port. Needs no package: the WebSocket part is written here."""
from __future__ import annotations

import atexit
import base64
import json
import os
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

MAC = ['Google Chrome', 'Microsoft Edge', 'Chromium', 'Brave Browser', 'Google Chrome Canary']
LINUX = ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge', 'microsoft-edge-stable', 'brave-browser']
WINDOWS = [r'Google\Chrome\Application\chrome.exe', r'Microsoft\Edge\Application\msedge.exe', r'Chromium\Application\chrome.exe']
TRIES = 25, 40, 60                # seconds. On a busy computer a browser sometimes hangs at the start, and the next one does not
BUSY = 'The browser did not start in two minutes. Is the computer very busy? Close something and try again'
HELP = 'Chrome, Edge or Chromium is needed for slides and video. Install one, or name its program file in the environment variable CHROME_PATH'


def find() -> str:
    if os.environ.get('CHROME_PATH'): return os.environ['CHROME_PATH']
    if sys.platform == 'darwin': places = [Path(root) / f'{n}.app/Contents/MacOS/{n}' for n in MAC for root in ('/Applications', Path.home() / 'Applications')]
    elif os.name == 'nt': places = [Path(os.environ[v]) / p for p in WINDOWS for v in ('PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA') if os.environ.get(v)]
    else: places = [Path(p) for p in map(shutil.which, LINUX) if p]
    return next((str(p) for p in places if p.is_file()), '')


class Socket:
    """The small part of WebSocket that a debugging connection needs: text messages, any size, one at a time."""

    def __init__(self, url: str):
        host, path = url.split('://', 1)[1].split('/', 1); name, port = host.rsplit(':', 1)
        self.s = socket.create_connection((name, int(port)), timeout=120); self.s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall(f'GET /{path} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n'.encode())
        head = b''
        while not head.endswith(b'\r\n\r\n'):
            c = self.s.recv(1)
            if not c: raise ConnectionError('the browser closed the connection')
            head += c
        if b' 101 ' not in head.split(b'\r\n')[0]: raise ConnectionError(head.split(b'\r\n')[0].decode())

    def exactly(self, n: int) -> bytes:
        out = bytearray(n); view, at = memoryview(out), 0
        while at < n:
            k = self.s.recv_into(view[at:])
            if not k: raise ConnectionError('the browser closed the connection')
            at += k
        return bytes(out)

    def frame(self, kind: int, data: bytes):
        n = len(data); size = bytes([0x80 | n]) if n < 126 else b'\xfe' + n.to_bytes(2, 'big') if n < 65536 else b'\xff' + n.to_bytes(8, 'big')
        mask = os.urandom(4); long = (mask * (n // 4 + 1))[:n]
        self.s.sendall(bytes([0x80 | kind]) + size + mask + (int.from_bytes(data, 'big') ^ int.from_bytes(long, 'big')).to_bytes(n, 'big'))

    def send(self, text: str): self.frame(1, text.encode())

    def receive(self) -> str:
        parts = []
        while True:
            a, b = self.exactly(2); n = b & 127
            if n == 126: n = int.from_bytes(self.exactly(2), 'big')
            elif n == 127: n = int.from_bytes(self.exactly(8), 'big')
            data = self.exactly(n); kind = a & 15
            if kind == 9: self.frame(10, data)
            elif kind == 8: raise ConnectionError('the browser closed the connection')
            elif kind in (0, 1, 2):
                parts.append(data)
                if a & 128: return b''.join(parts).decode()


OPEN = set()                       # no browser stays behind, also when the program is stopped from outside


@atexit.register
def close_all():
    for p in list(OPEN): p.close()


if threading.current_thread() is threading.main_thread():
    for name in ('SIGTERM', 'SIGHUP'):
        if hasattr(signal, name) and signal.getsignal(getattr(signal, name)) == signal.SIG_DFL: signal.signal(getattr(signal, name), lambda number, _: sys.exit(128 + number))


class Page:
    """One browser with one page. Use it with "with", so that the browser is always closed."""

    def __init__(self, width=1920, height=1080, scale=1.0, flags=()):
        program = find(); self.more = list(flags)
        if not program: raise SystemExit(HELP)
        for n, wait in enumerate(TRIES, 1):
            try: self.start(program, width, height, scale, wait); return
            except TimeoutError:
                if n == len(TRIES): raise SystemExit(BUSY) from None

    def start(self, program, width, height, scale, wait):
        self.folder = tempfile.mkdtemp(prefix='slides-'); self.count, self.events, self.errors = 0, [], []
        flags = ['--headless=new', '--remote-debugging-port=0', f'--user-data-dir={self.folder}', '--no-first-run', '--no-default-browser-check', '--hide-scrollbars', '--force-color-profile=srgb', '--mute-audio', '--disable-extensions',
                 '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--allow-file-access-from-files', '--autoplay-policy=no-user-gesture-required', f'--window-size={width},{height}']
        if hasattr(os, 'geteuid') and os.geteuid() == 0: flags.append('--no-sandbox')              # in a container there is no other way
        if sys.platform == 'linux' and os.path.isdir('/dev/shm') and shutil.disk_usage('/dev/shm').total < 1 << 30: flags.append('--disable-dev-shm-usage')      # and Docker gives it 64 MB there, too little for large pictures
        flags += [*self.more, *shlex.split(os.environ.get('CHROME_FLAGS', ''))]; said = Path(self.folder) / 'said.txt'
        with said.open('wb') as f: self.process = subprocess.Popen([program, *flags, 'about:blank'], stdout=subprocess.DEVNULL, stderr=f)
        OPEN.add(self)
        try:
            file, until, port = Path(self.folder) / 'DevToolsActivePort', time.time() + wait, ''
            while port.count('\n') < 1:
                if self.process.poll() is not None: raise SystemExit(self.why(program, said))
                if time.time() > until: raise TimeoutError
                time.sleep(.05)
                try: port = file.read_text(encoding='utf-8')
                except OSError: pass                                                   # not there yet, or Windows still holds it
            base = f'http://127.0.0.1:{port.split()[0]}'; target = None
            while not target:
                try: target = next((t for t in json.load(urllib.request.urlopen(base + '/json/list', timeout=10)) if t['type'] == 'page'), None)
                except OSError: pass                                                   # not awake yet
                if time.time() > until: raise TimeoutError
                if not target: time.sleep(.05)
            self.socket = Socket(target['webSocketDebuggerUrl'])
            self.call('Page.enable'); self.call('Runtime.enable')
            self.call('Emulation.setDeviceMetricsOverride', width=width, height=height, deviceScaleFactor=scale, mobile=False)
        except BaseException: self.close(); raise

    def __enter__(self): return self
    def __exit__(self, *_): self.close()

    @staticmethod
    def why(program, said) -> str:
        text = said.read_text(encoding='utf-8', errors='replace'); line = next((l for l in text.splitlines() if 'FATAL' in l or 'rror' in l), '')
        return f'The browser did not start: {program}' + (f'\n  {line.strip()[:300]}' if line else '') + ('\nIn a container set the environment variable CHROME_FLAGS=--no-sandbox, and open only your own files then' if 'sandbox' in text else '')

    def call(self, method: str, **params):
        self.count += 1; me = self.count; self.socket.send(json.dumps({'id': me, 'method': method, 'params': params}))
        while True:
            m = json.loads(self.socket.receive())
            if m.get('id') == me:
                if 'error' in m: raise RuntimeError(f'{method}: {m["error"]["message"]}')
                return m['result']
            self.note(m)

    def note(self, m):
        if m.get('method') == 'Runtime.exceptionThrown': d = m['params']['exceptionDetails']; self.errors.append((d.get('exception') or {}).get('description') or d.get('text', ''))
        elif m.get('method') == 'Runtime.consoleAPICalled' and m['params']['type'] == 'error': self.errors.append(' '.join(str(a.get('value', a.get('description', ''))) for a in m['params']['args']))
        elif m.get('method') == 'Page.loadEventFired': self.events.append('load')

    def open(self, address: str, ready=''):
        """Opens a file or address and waits until it is loaded, and until the expression "ready" is true."""
        self.events.clear()
        if '://' not in address: name, _, query = (address, '', '') if os.path.exists(address) or '?' not in address else address.rpartition('?'); address = Path(name).resolve().as_uri() + ('?' + query if query else '')
        r = self.call('Page.navigate', url=address)
        if r.get('errorText'): raise SystemExit(f'Could not open {address}: {r["errorText"]}')
        began = time.time(); self.errors.clear()
        while time.time() - began < 40:
            if self.run(f'document.readyState === "complete" && !!({ready or "true"})'): return self
            if self.errors and time.time() - began > 4: break
            time.sleep(.03)
        raise SystemExit(f'{address} did not get ready' + (': ' + '; '.join(self.errors[:3]) if self.errors else ''))

    def run(self, code: str):
        r = self.call('Runtime.evaluate', expression=code, awaitPromise=True, returnByValue=True)
        if 'exceptionDetails' in r: d = r['exceptionDetails']; raise RuntimeError((d.get('exception') or {}).get('description') or d['text'])
        return r['result'].get('value')

    def shot(self, kind='png', quality=95, box=None, see_through=False) -> bytes:
        """A picture of the page, or of box = (left, top, width, height)."""
        if see_through: self.call('Emulation.setDefaultBackgroundColorOverride', color={'r': 0, 'g': 0, 'b': 0, 'a': 0})
        more = {'quality': quality} if kind == 'jpeg' else {}
        if box: more['clip'] = dict(zip(('x', 'y', 'width', 'height'), box), scale=1)
        return base64.b64decode(self.call('Page.captureScreenshot', format=kind, optimizeForSpeed=True, **more)['data'])

    def size(self, width, height, scale=1.0, mobile=False):
        self.call('Emulation.setDeviceMetricsOverride', width=int(width), height=int(height), deviceScaleFactor=scale, mobile=mobile); return self

    def whole(self, width) -> bytes:
        """A picture of the whole page. What lies outside the window is not painted, so the window becomes as high as the page."""
        self.size(width, max(1, self.run('Math.ceil(document.body.getBoundingClientRect().height)'))); return self.shot()

    def pdf(self) -> bytes: return base64.b64decode(self.call('Page.printToPDF', printBackground=True, preferCSSPageSize=True)['data'])

    def close(self):
        OPEN.discard(self)
        try: self.socket.s.close()
        except (AttributeError, OSError): pass
        self.process.terminate()
        try: self.process.wait(10)
        except subprocess.TimeoutExpired: self.process.kill()
        for _ in range(20):                                                            # its helpers need a moment to let go of their files
            shutil.rmtree(self.folder, ignore_errors=True)
            if not os.path.exists(self.folder): break
            time.sleep(.1)
