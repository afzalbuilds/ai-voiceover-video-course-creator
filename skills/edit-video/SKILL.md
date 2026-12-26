---
name: edit-video
description: Turns slides, narration and recordings into a finished video, and edits or repairs any video that already exists, from the command line with ffmpeg. Renders lessons with captions, chapters and transcript, cuts a raw recording to its script so that of every sentence only the last good take stays, shortens pauses, zooms into screen recordings, finds and hides passwords, keys, addresses and names, cleans noise, sets loudness, lays music under a voice, makes upright shorts, writes and converts SRT and VTT captions, and checks a file before the upload. Use it whenever somebody wants to render, cut, edit, tighten, clean up or subtitle a video or podcast, blur something, fix quiet or noisy sound, add background music, make a Short or Reel, or asks about LUFS, codecs, captions or export settings, even if they only say "my video is too quiet" or "cut out the mistakes".
---

# Editing video

`scripts/video.py` does all of it. Commands start in the folder of this skill, and `lesson/` stands for the user's lesson folder, which lies in their project and never inside the plugin. It needs Python 3.9 or newer and ffmpeg 5.1 or newer. Rendering slides also needs Chrome, Edge or Chromium. Listening (captions from speech, cutting by script) needs whisper, `python3 ../voiceover/scripts/voice.py doctor` tells you what is missing. The original file is never changed: every command writes a new one. If you correct captions by hand and render again, your version is kept as `lesson.old.srt`. On Windows, write `python` in place of `python3`. Rendering, listening and searching can take minutes. Run them in the background or with a long time limit. A rendering that was stopped goes on where it was when you start it again.

## What do you have?

| You have | You want | Command |
|---|---|---|
| A lesson folder with slides and narration | the video | `python3 scripts/video.py render lesson/` |
| | a short upright one | `python3 scripts/video.py short lesson/ --scenes 3` |
| A raw recording of somebody speaking a script | the clean version | `python3 scripts/video.py tighten raw.mp4 --script script.md` |
| A recording with long pauses | a tighter one | `python3 scripts/video.py tighten raw.mp4` |
| Any video or sound file | even loudness, less noise | `python3 scripts/video.py sound talk.mp4 --clean` |
| | music under the voice | `python3 scripts/video.py sound talk.mp4 --music song.mp3` |
| | captions | `python3 scripts/video.py captions talk.mp4` |
| | private things found and hidden | `python3 scripts/video.py scan talk.mp4 --cover` |
| | a look at what happens when | `python3 scripts/video.py sheet talk.mp4` |
| A finished video | a last check | `python3 scripts/video.py check talk.mp4 --captions talk.srt --for youtube` |

`python3 scripts/video.py COMMAND --help` lists the options.

## A lesson

```bash
python3 scripts/video.py render lesson/ --draft            # quick, to look at. The file is marked, "check" does not let it be published
python3 scripts/video.py render lesson/ --scenes 3 --draft # one scene again
python3 scripts/video.py render lesson/                    # the real one
```

The result is in `lesson/build/`: `lesson.mp4` (1080p, 30 pictures per second, H.264, chapters inside), `lesson.srt`, `lesson.vtt`, `transcript.md` and `chapters.txt`. Then the program checks the file and lists what it found.

- `--size 1440` or `2160` gives sharper text on YouTube, because it gets more data there. Rendering takes longer.
- `--music song.mp3` puts music under the voice. Read [sound-and-music.md](references/sound-and-music.md) before you choose a song.
- `--burn` puts captions into the picture. Only for places where people cannot switch them on.
- After a change only the changed scenes are drawn again.

Recordings in the lesson come from `footage.json`: which part belongs to which step, where to zoom in, what to hide. See [recordings.md](references/recordings.md).

## A raw recording of a person

Tell people this before they record: speak the script, and when something goes wrong, stop for a second and say the whole sentence again. No cutting needed. Then:

```bash
python3 scripts/video.py sheet raw.mp4                         # look at it first
python3 scripts/video.py tighten raw.mp4 --script script.md    # keeps the last complete try of every sentence
python3 scripts/video.py sound raw-tight.mp4 --clean           # noise and loudness
python3 scripts/video.py check raw-tight-sound.mp4 --captions raw-tight.srt
```

`tighten --script` compares what was said with the script. Sentences that are missing are named. Without a script it only shortens pauses.

## How to work

1. **Look before you cut.** `sheet` puts moments with their times on one picture. Open that picture, do not guess.
2. **Search for private things** in every recording of a screen, before anything else: [privacy.md](references/privacy.md).
3. **Cut for the viewer:** out goes what they do not need. [editing.md](references/editing.md) has the craft: rhythm, zooms, cuts, transitions, and which sizes and settings each platform wants.
4. **Sound counts more than picture.** People forgive a mediocre picture and leave when the sound is bad.
5. **Captions always,** corrected and as a separate file: [captions.md](references/captions.md).
6. **Check,** then watch it once from the beginning to the end at normal speed, with sound. No program replaces that. The full list is in [final-check.md](references/final-check.md).

Tell the user what you changed and what you saw, with times ("from 2:10 the terminal shows a home folder with a name, now covered"). If you could not look at or listen to something, say that.

## Guides

| Read | When |
|---|---|
| [editing.md](references/editing.md) | cutting anything, choosing export settings |
| [recordings.md](references/recordings.md) | screen recordings or a camera in a lesson, `footage.json` |
| [old-recordings.md](references/old-recordings.md) | a new course or video from recordings that already exist |
| [sound-and-music.md](references/sound-and-music.md) | noise, loudness, music and its licences |
| [captions.md](references/captions.md) | making, repairing, converting, translating captions |
| [short-videos.md](references/short-videos.md) | Shorts, Reels, TikTok, square videos |
| [privacy.md](references/privacy.md) | anything that shows a real screen |
| [final-check.md](references/final-check.md) | before every upload |
