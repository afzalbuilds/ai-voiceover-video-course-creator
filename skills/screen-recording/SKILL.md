---
name: screen-recording
description: Makes clean screen recordings and demos for tutorials. Records a website or web app from a written demo with a smooth pointer, clicks, natural typing, zooms and highlights, so the same demo can be recorded again when the product changes. Runs terminal commands for real and keeps their output for slides, warns when a key, token or private address is in them, and shows later what has changed. Also explains how to record a desktop, an app or the camera with OBS or the tools of macOS and Windows. Use it whenever somebody wants a product demo, screencast, walkthrough, software tutorial, app demo, terminal or CLI recording, wants to show a website in a video, or asks about OBS settings, resolution, frame rate, zoom, blurry text or hiding passwords in a recording.
---

# Showing software

Three ways, in this order. Take the first one that can show what you need.

| Way | For | Why |
|---|---|---|
| **1. A slide that types** | commands, output, code | always sharp, readable on a phone, changed in a minute |
| **2. A written demo** | websites and web apps | no hand that trembles, no notification, no private tab. Can be repeated when the product changes |
| **3. A real recording** | desktop programs, phones, hardware, your face | when nothing else can show it |

`scripts/record.py` does 1 and 2. For 3, [record-your-screen.md](references/record-your-screen.md) has the settings and a checklist, and the skill `edit-video` cuts the result.

It needs Python 3.9 or newer, ffmpeg 5.1 or newer, and Chrome, Edge or Chromium. Commands start in the folder of this skill. The files belong into the user's lesson folder, never into the plugin. On Windows, write `python` in place of `python3`.

## 1. Commands and their output

```bash
python3 scripts/record.py run "dig +short example.com" -o lesson/run/dig.txt
```

The command really runs, and its output is kept, so nothing on the slide is invented. The program prints the lines for the slide:

```html
<p class="cmd" data-step="1">dig +short example.com</p>
<p class="out" data-file="run/dig.txt" data-step="2"></p>
```

It stops with a warning when a key, a password, an address or a name from `private.txt` is in the output. `--replace "real=shown"` puts a harmless word in its place. Months later, `record.py again lesson/run/ --yes` runs all kept commands again and shows what is different today. More in [commands-and-output.md](references/commands-and-output.md).

Before you run a command for the user, think about what it does. A demo for "how to delete a server" needs a test server.

## 2. A demo for the browser

Write what happens as a text file, one action per line, for example `lesson/demos/login.txt`:

```text
# Signing in and looking at the numbers
open http://localhost:8000
step 1
type "User name" "ada"
type "Password" env:DEMO_PASSWORD
click "Sign in"
wait "Welcome"
step 2
zoom .chart
wait 1.5
zoom out
```

```bash
python3 scripts/record.py browser lesson/demos/login.txt
```

This makes `footage/login.mp4` and an entry in `footage.json`. On the slide, `<div class="shot" data-clip="login"></div>` shows it. Each `step` belongs to a paragraph of the script, and the recording is fitted to the spoken words later: long parts run faster, short ones wait on the last picture. So the demo does not have to match the voice.

All actions, and how to find the right element, are in [browser-demo.md](references/browser-demo.md).

How to work:

1. Open the page yourself first and look at it. Take the words that are really on the buttons.
2. Write the demo, short: one demo for one thing.
3. Record, then look at it: `python3 ../edit-video/scripts/video.py sheet footage/login.mp4` puts moments of it on one picture. Open that picture and check that every click hit something and nothing private is there.
4. Change the text file, record again. That takes a minute.

**Accounts and data.** Use a test account with invented data, never the user's real one. Passwords stand in the environment (`env:NAME`), not in the file, and the user sets them there themselves. The browser starts empty: no cookies, no history, not signed in anywhere. Record only sites that the user may use like this, and do nothing in a demo that buys, sends, deletes or publishes something real.

## 3. The user records

You cannot record the user's screen for them, and you should not try: private things are on it. Give them the short list from [record-your-screen.md](references/record-your-screen.md) that fits their case. When they bring the file:

```bash
python3 ../edit-video/scripts/video.py scan recording.mov        # is anything private in it?
python3 ../edit-video/scripts/video.py sheet recording.mov       # what happens when?
```

Then describe the parts in `footage.json`. The skill `edit-video` explains it.

## Always

- **One thing at a time.** Zoom in on what you talk about, and out again before you go on.
- **Text has to be readable on a phone.** In a web page: a window of 1280 points, not 1920, or zoom.
- **Never show waiting.** Installations and loading are cut.
- **Before you publish,** scan the finished video for keys, addresses and names. It is much easier to hide something now than after 1,000 people have seen it.
