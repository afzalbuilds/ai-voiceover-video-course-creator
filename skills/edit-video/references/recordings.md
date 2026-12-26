# Recordings in a lesson

`footage.json` in the lesson folder says which parts of which recordings are shown. The original files stay as they are.

```json
{
  "signup": {
    "file": "footage/signup.mov",
    "about": "The sign-up form is filled in and sent",
    "parts": [
      { "step": 1, "from": "0:12", "to": "0:31" },
      { "step": 2, "from": "0:35.5", "to": "0:42", "view": [0.1, 0.2, 0.45] }
    ],
    "hide": [
      { "from": "0:12", "to": "0:42", "box": [0.7, 0.02, 0.28, 0.06], "how": "blur" }
    ]
  }
}
```

On the slide:

```html
<section class="slide screen">
  <h2>Two fields are enough</h2>
  <div class="shot" data-clip="signup"></div>
</section>
```

| Word | Meaning |
|---|---|
| `file` | the recording, seen from the lesson folder. Any format that ffmpeg reads |
| `about` | one sentence for people who cannot see it. It becomes the alt text |
| `parts` | what is shown, and when |
| `step` | the paragraph of the scene at which this part begins |
| `from`, `to` | times in the recording: `12`, `"0:12"`, `"1:02:03.5"` |
| `after` | starts so many seconds later than the step. With it, one step can have several parts |
| `speed` | a fixed speed, `2` is twice as fast. Usually you do not need it |
| `view` | zoom: `[left, top, width]` in parts of the picture. `[0.5, 0, 0.5]` is the right half. The height follows by itself |
| `hide` | covers a box `[left, top, width, height]`, in parts of the picture, for a time. `"how": "fill"` (a grey block, safe) or `"blur"` |
| `sync` | `true` for a camera that belongs to the voice: it runs in step with the narration, and is not cut |
| `offset` | with `sync`, when the sound comes from another device: at which second of the camera file the narration begins |

## How the times fit together

You speak for eight seconds, but the recording of the step has 20. Then it runs 2.5 times as fast. You speak for 20 seconds, and the recording has eight: it plays, and its last picture stays. So **record without looking at the clock,** and let the words lead.

Above three times the speed nobody can follow a mouse. The program tells you, and you have the choice: show less of it (`from`, `to`), cut the waiting out by using two parts, or say more.

To leave something out in the middle of a step, use two parts for it. The second one begins `after` some seconds of the step:

```json
"parts": [
  { "step": 1, "from": "0:12", "to": "0:16" },
  { "step": 1, "after": 4, "from": "0:48", "to": "0:53" }
]
```

## Work

```bash
python3 scripts/video.py sheet lesson/footage/signup.mov     # moments with their times
python3 scripts/video.py scan lesson/footage/signup.mov      # private things, prints finished "hide" lines
python3 scripts/video.py footage lesson/                     # prepares everything, shows it on one picture
python3 scripts/video.py render lesson/ --scenes 3 --draft   # one scene, to look at
```

1. `sheet`, open the picture, and choose the times. `--from 1:00 --to 1:20 --count 20` looks closer. Do not take the times from a transcript: people often speak about a thing before or after it can be seen.
2. Write the entry.
3. `scan`, and take over the `hide` lines it prints.
4. `footage`, and look at `build/clip-signup.png`: is the right thing shown at every step? Its times count from the start of the slide. Look at the first and last second of every part closely, there the window from before can still be open. When you change `from` or `to` later, check the times of `hide` too.
5. Render the scene as a draft. Is something cut off by the zoom?

A whole course from recordings that you already have: [old-recordings.md](old-recordings.md).

## A camera

The picture comes from the camera and the sound from the narration, so both have to come from the same file:

```bash
python3 scripts/video.py tighten talk.mov --script lesson/ -o lesson/footage/me.mp4         # cut it first
python3 ../voiceover/scripts/voice.py use lesson/ lesson/footage/me.mp4 --whole              # its sound becomes the narration, uncut
```

```json
{ "me": { "file": "footage/me.mp4", "about": "The teacher speaks", "sync": true } }
```

```html
<div class="cam" data-clip="me"></div>
```

The face appears in a round window on every slide that has this line, and leaves on the slides that do not. If the voice was recorded by another device, clap once at the beginning and give the difference as `offset`.

For a person who speaks to the camera during the whole video, you do not need slides at all: use `tighten --script` and `sound --clean`.

## The browser recorder

`record.py browser` of the skill `screen-recording` writes the entries itself. What you change by hand (`about`, `view`, `hide`) stays when you record again.
