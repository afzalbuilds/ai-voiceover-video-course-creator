"""The voice of your own computer. Free, offline, no feeling: for drafts, for timing a video before you pay for a voice."""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import wav

from . import Provider, Take


class Service(Provider):
    name = 'system'
    default_model = 'system'
    at_once = 4
    tested = 'live on macOS'
    signup = 'nothing to sign up for'

    def speak(self, passages, voice, model, before='', after=''):
        text = self.text(passages, model); speed = self.number('speed', 1.0)
        with tempfile.TemporaryDirectory() as d:
            out, words = Path(d) / 'a.wav', Path(d) / 'a.txt'; words.write_text(text, encoding='utf-8')
            if sys.platform == 'darwin':
                cmd = ['say', '-o', str(out), '--data-format=LEI16@24000', '--file-format=WAVE', '-r', str(int(175 * speed)), '-f', str(words)] + (['-v', voice] if voice else [])
            elif sys.platform == 'win32':
                q = lambda x: "'" + str(x).replace("'", "''") + "'"                       # a name like O'Brien must not end the string
                pick = f'$s.SelectVoice({q(voice)});' if voice else ''
                cmd = ['powershell', '-NoProfile', '-Command', f"Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; {pick} $s.SetOutputToWaveFile({q(out)}); $s.Speak([IO.File]::ReadAllText({q(words)})); $s.Dispose()"]
            else:
                tool = shutil.which('espeak-ng') or shutil.which('espeak')
                if not tool: raise SystemExit('No system voice found. Install one: sudo apt install espeak-ng')
                cmd = [tool, '-w', str(out), '-s', str(int(165 * speed)), '-f', str(words)] + (['-v', voice] if voice else [])
            subprocess.run(cmd, check=True, capture_output=True)
            return Take(*wav.read(out), None, 0.0)

    def price(self, model, letters, seconds): return 0.0

    def voices(self, search='', model=''):
        if sys.platform == 'darwin':
            lines = subprocess.run(['say', '-v', '?'], capture_output=True, encoding='utf-8', errors='replace').stdout.splitlines()
            rows = [(x.split('#')[0].rsplit(None, 1)[0].strip(), x.split('#')[0].split()[-1]) for x in lines if '#' in x]
        elif sys.platform == 'win32':
            rows = [(x.strip(), '') for x in subprocess.run(['powershell', '-NoProfile', '-Command', 'Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).GetInstalledVoices() | % { $_.VoiceInfo.Name }'], capture_output=True, encoding='utf-8', errors='replace').stdout.splitlines() if x.strip()]
        else:
            rows = [(x.split()[1], x.split()[3]) for x in subprocess.run([shutil.which('espeak-ng') or 'espeak', '--voices'], capture_output=True, encoding='utf-8', errors='replace').stdout.splitlines()[1:]]
        return [r for r in rows if search.lower() in ' '.join(r).lower()]
