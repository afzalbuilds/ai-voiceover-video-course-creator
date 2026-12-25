# The craft of cutting

Contents: [what editing is for](#what-editing-is-for) · [the order](#the-order) · [rhythm](#rhythm) · [cuts](#cuts) · [zoom and highlight](#zoom-and-highlight) · [titles and effects](#titles-and-effects) · [sizes and settings](#sizes-and-settings) · [with another editor](#with-another-editor)

## What editing is for

Every second either helps the viewer or costs you viewers. In a tutorial they came to be able to do something. So the question at every place is not "is this nice?", but **"what would they miss without it?"** If nothing, it goes out.

Three things go out almost always: the long hello, the waiting, and the second explanation of the same thing.

## The order

Do it in this order. Everything else means doing work twice.

1. **Look at everything** and note times (`video.py sheet`).
2. **Rough cut:** only the good takes, in the right order. Pauses may still be too long.
3. **Is the story right?** Watch it now, before you polish. Is the promise at the start kept? Is something explained twice?
4. **Fine cut:** pauses, breaths, slips of the tongue.
5. **Picture:** zooms, covers for private things, inserts.
6. **Sound:** cleaning, loudness, music.
7. **Captions and chapters.** Last, because every cut moves them.

## Rhythm

- **Pauses:** 0.3 to 0.4 seconds between sentences, up to one second before something new, three seconds after a question to the viewer. `tighten` shortens pauses above 0.7 seconds to 0.35. For calm explanations use `--pause 1 --keep .6`.
- **Do not cut all air out.** A video without a breath is hard to follow, and it sounds like an advertisement. After something difficult the viewer needs a moment.
- **Something changes in the picture every 5 to 15 seconds:** another view, a zoom, a new line. In a study of 862 course videos, engagement was highest with short videos of up to six minutes and with people who speak rather fast and with energy.
- **The first 30 seconds** decide. Show the result, say what they get, begin.
- **Stop when it is over.** What was learned, what comes next, end. YouTube needs 5 to 20 seconds at the end for the end screen: keep speaking there, or let a calm picture stand.

## Cuts

- **A hard cut** is right in 95 of 100 cases. Crossfades mean "time passes" or "another place", and nothing else.
- **Two pictures of the same person from the same place** next to each other look like a jump. Hide the cut: with the screen or an insert, or with a zoom of 10 to 20 percent. In fast YouTube videos open jumps are normal, in a course they are tiring.
- **Cut on a movement** or at the beginning of a word, not in the silence in the middle.
- **Let the sound run first.** When the voice of the next scene begins half a second before its picture, the change feels natural. The other way round works too.
- **At a cut in the sound** fade a few thousandths of a second, otherwise it clicks. The tools here do this.
- **Never cut a sentence so that it says something else** than the person said.

## Zoom and highlight

- Zoom when a detail matters, and stay at least three seconds. In and out in under a second each, softly.
- Zoom to 150 to 250 percent. The recording needs the pixels for it: record larger than you deliver.
- One highlight at a time: a frame, a pale surrounding, or an arrow. Not all three.
- The pointer is a highlight too. Rest it at the right place.

## Titles and effects

- A title in the picture only where it helps: the name of a tool when it is mentioned first, a number to remember, the step you are at.
- Text stays long enough to be read twice.
- No intro animation of ten seconds with a logo. Two seconds, or none.
- Sound effects: a soft click or whoosh now and then can help in short videos. In a course, after 50 lessons, everybody hates them.
- No flashing, more than three flashes per second can cause seizures.

## Sizes and settings

| For | Picture | Length |
|---|---|---|
| YouTube, course platforms, own site | 16:9, 1920 x 1080. 2560 x 1440 or 3840 x 2160 when text has to be very sharp | as long as needed |
| YouTube Shorts | 9:16, 1080 x 1920, square works too | up to 3 minutes |
| Reels, TikTok | 9:16, 1080 x 1920 | their limits change, look there |
| LinkedIn, X, feeds | 1:1, 1080 x 1080, or 16:9 | short |

| Setting | Value |
|---|---|
| File | MP4 with fast start |
| Picture | H.264, High profile, 4:2:0, BT.709, SDR |
| Rate | as recorded, constant: 24, 25, 30, 50 or 60 |
| Quality | CRF 16 to 18 for the upload. As a bitrate for 1080p at 30 pictures: 8 Mbit/s and more |
| Sound | AAC, 48 kHz, stereo, 320 to 384 kbit/s |
| Loudness | -16 LUFS, peak below -1 dB |

`render`, `tighten` and `sound` write files like this. `check` tells you when a file of somebody else is different. A platform makes its own smaller versions, so upload good quality and do not shrink the file before.

## With another editor

The tools here do not replace DaVinci Resolve, Premiere or Final Cut for a film with many cameras. They go well together:

- Before: `tighten --script` makes the rough cut, `scan` finds what has to be hidden, `sound --clean` repairs the voice.
- After: `captions`, `check`, `short`.
- Slides as inserts: `video.py render lesson/ --scenes 4` gives a single scene as a file, `slides.py stills` gives pictures.

## Sources

Read on 2026-12-25: [Guo, Kim, Rubin 2014, how video production affects student engagement](https://up.csail.mit.edu/other-pubs/las2014-pguo-engagement.pdf), [YouTube upload settings](https://support.google.com/youtube/answer/1722171), [length of Shorts](https://support.google.com/youtube/answer/15424877), [end screens](https://support.google.com/youtube/answer/6388789), [flashes, W3C](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html). Times for pauses and zooms are our own practice.
