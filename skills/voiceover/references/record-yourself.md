# Recording your own voice

Your real voice is still the strongest choice for a channel or a course with your name on it. It also makes the sample for a clone. This page is for both.

## The room beats the microphone

A cheap microphone in a room full of soft things sounds better than an expensive one in a kitchen.

- Small room, carpet, curtains, bed, open wardrobe with clothes. Clap once: if you hear a ring, hang up blankets.
- Turn off fans, fridge, air conditioning and notifications. Move the computer away.
- Record ten seconds of silence at the start. You need it to judge and to remove noise.

## Equipment, from cheap to good

| Level | What | Good for |
|---|---|---|
| 0 | the phone as a recorder, a hand width from the mouth, under a blanket if needed | a test, a first video |
| 1 | a USB microphone with a pop filter | most channels and courses |
| 2 | a dynamic microphone (it hears less of the room) with an audio interface | rooms you cannot treat |
| 3 | a condenser microphone in a treated room | when everything else is solved |

Closed headphones while you edit, not laptop speakers. A boom arm keeps the desk noise away.

## Settings and technique

- 48,000 Hz, 24 bit if possible, mono, WAV. The loudest words should peak between -12 and -6 dB. Red means record it again: distortion cannot be repaired.
- One hand width from the microphone, slightly to the side of it. Same distance the whole time.
- Stand, or sit upright. Smile when the text is friendly: it is audible.
- Drink water, not coffee or milk. Record at the same time of the day, a morning voice is lower.
- Made a mistake? Stop, wait a second, and say the whole sentence again. Do not stop the recording. The script finds the last good try by itself.
- Mark the script: one word per sentence to stress, a line for a breath. Speak to one person you know.

## From recording to lesson

Write the script first, then read it. That is what makes the rest automatic.

```bash
python3 scripts/voice.py use lesson/ recording.wav
```

The recording may be a sound file or a video, with everything in it that went wrong. `voice.py` listens to it, follows your way through the script, and keeps **the last complete try of every sentence**:

- Sentences that were broken off or repeated are cut out.
- Remarks between them ("sorry, once more", the phone) are left out and listed, so that you can put a good idea into the script.
- A sentence that you recorded again at the very end goes to its right place.
- Long pauses become normal ones, filled with the silence of your own room. `[pause 2]` in the script counts here too.
- What is missing is named. Record only those sentences and name both files: `voice.py use lesson/ recording.wav more.wav`. The same helps when you recorded each scene in its own file.

The result is the same `narration.wav` and `narration.json` as with an AI voice, so slides, captions and video work the same way. Listening takes a fifth of the length of the recording when you speak in long stretches, and up to half of it when it falls into many short ones (measured on an Apple M1 Pro with whisper's large turbo model).

If there is a steady noise, clean it gently first and listen to the difference. A little noise is better than a voice under water:

```bash
python3 ../edit-video/scripts/video.py sound recording.wav --clean light -o clean.wav
```

## When you are in the picture

The same works for a camera recording, with picture and sound:

```bash
python3 ../edit-video/scripts/video.py tighten talk.mov --script lesson/ -o lesson/footage/me.mp4
python3 scripts/voice.py use lesson/ lesson/footage/me.mp4 --whole
```

The first line makes the cut video with captions. That can already be your finished video. The second line is for a lesson with slides, where you appear in a corner: it takes the sound of the cut video as the narration (`--whole` means that nothing more is cut), so that your lips and the voice stay together. Then add `"me": {"file": "footage/me.mp4", "sync": true}` to `footage.json` and place it on a slide with `<div class="cam" data-clip="me"></div>`.

Jump cuts are normal on YouTube. If they bother you, zoom in by a tenth on every second part, or show the screen while the picture jumps.

## Mix both

Many teachers speak the beginning and the end themselves and let the clone read the long middle part. It works when the clone was made with the same microphone in the same room. Tell your viewers: see [consent and disclosure](consent-and-disclosure.md).
