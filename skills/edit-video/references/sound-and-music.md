# Sound and music

Contents: [what to aim for](#what-to-aim-for) · [clean a recording](#clean-a-recording) · [loudness](#loudness) · [music under a voice](#music-under-a-voice) · [which music you may use](#which-music-you-may-use) · [sound effects](#sound-effects) · [problems](#problems) · [sources](#sources)

## What to aim for

| | Value |
|---|---|
| Loudness of the whole file | -16 LUFS |
| Highest peak (true peak) | -1 dB or lower |
| Background between the words | 40 dB or more below the voice |
| Music under the voice | at least 20 dB quieter than the voice |
| Format | 48 kHz, voice on both sides |

## Clean a recording

```bash
python3 scripts/video.py sound talk.mp4 --clean          # also: --clean light, --clean strong
```

It takes out rumble below 80 Hz, measures the background and lowers it, softens sharp "s" sounds, evens out loud and quiet words, and sets the loudness. The picture is copied, not made again.

- **Begin with `light`** and compare. Too much cleaning makes a voice sound as if it were under water, and nobody can repair that. A little noise is the smaller problem.
- **It works for steady noise:** fan, hum, hiss. Not for echo, neighbours, music or a second voice. For those, record again. A room with curtains, a sofa and a full bookshelf does more than any program.
- **Never clean a sample for a voice clone.** The clone copies the traces of the cleaning.
- A cleaned file is not cleaned again. Always start from the original.

## Loudness

LUFS is how loud people hear it, measured over the whole file. The number is only useful to make things equal, so that nobody reaches for the volume between two lessons.

| Where | Value |
|---|---|
| Lessons, own site, course platforms | -16 LUFS. The same in every lesson matters more than the exact number |
| Apple Podcasts | about -16, one more or less is fine, peak below -1 |
| Speech in streaming, advice of the Audio Engineering Society | -18 |
| YouTube | it publishes no target. Many people measure that it turns down what is louder than about -14. -16 is not turned up, and that is fine |
| Television in Europe | -23. Not for the web |

`sound` measures first and corrects then, in two passes. `--lufs -14` is another target. Making it louder than -14 only makes it flat.

## Music under a voice

```bash
python3 scripts/video.py sound talk.mp4 --music song.mp3
python3 scripts/video.py render lesson/ --music song.mp3
```

The song is repeated if it is too short, fades in and out, lies 20 dB under the voice, goes further down while somebody speaks and comes back in long pauses.

**Does a lesson need music?** Usually not. It makes listening harder for people who hear badly or listen in a second language, and it gets on the nerves over 50 lessons. The W3C asks for 20 dB distance, or for a way to switch it off, on the highest level of its rules. Good places are the trailer, the first and last ten seconds, and shorts.

If you use it: no singing, steady, few high notes, and the same piece in the whole course.

## Which music you may use

"Royalty-free" does not mean free, and "no copyright music" in a title means nothing. What counts is the licence text for exactly this piece.

| Source | On YouTube | In a paid course or on your own site |
|---|---|---|
| **YouTube Audio Library** | yes, also with ads. Pieces with the CC mark need a credit in the description | YouTube says that it gives no guidance for use elsewhere. Read the licence of the piece, or take another source |
| **CC BY** (for example Kevin MacLeod) | yes, with credit | yes, with credit where people find it |
| **CC0**, public domain | yes | yes. But the recording of an old piece has its own rights |
| **CC BY-NC** | not when you earn money with it | no |
| **CC BY-ND** | no. Music under a picture counts as an adaptation, and adaptations may not be shared | no |
| **CC BY-SA** | only if your whole video gets the same licence | the same |
| **Subscription libraries** (Epidemic Sound, Artlist and others) | read your plan: for which channels, and what happens to old and new videos after you cancel | read it again: many plans treat paid courses and customers' projects separately |
| **Songs from the radio** | no, also not for ten seconds, and not "with credit to the artist" | no |
| **Music made by AI** | depends on the plan of the service. Free plans are often not for business use. YouTube wants the AI label when it is the main thing people hear | the same |

**Keep proof:** the song, the licence as a PDF, the address and the date, in a folder `licences/` next to the course. A claim can come years later.

**Credit,** in the description or on the last slide:

```text
Music: "Title" by Artist (https://address-of-the-piece), licensed under CC BY 4.0
https://creativecommons.org/licenses/by/4.0/
```

**A claim on YouTube** can come although you are right, because a computer compares sounds. You can dispute it with your licence. Usually the video stays online, but the owner may earn from it or block it in some countries. **Shorts between one and three minutes are blocked as long as a claim is active.**

This is not legal advice.

## Sound effects

One quiet click or whoosh for something important, never on every slide. Freesound and the YouTube Audio Library have them, with the same rules for licences as above.

## Problems

| You hear | Reason | Do |
|---|---|---|
| Voice only on one side | the microphone was recorded in stereo on one channel | `sound` puts a mono file on both sides. If one side is silent: `ffmpeg -i in.mp4 -c:v copy -af "pan=stereo\|c0=c0\|c1=c0" out.mp4` |
| Hum, deep and steady | mains, 50 or 60 Hz | `--clean`, and next time another cable or battery power |
| Echo | hard walls, microphone too far away | record again, closer, about a hand's width and a half |
| Pops at "p" and "b" | air hits the microphone | speak past it, use a pop filter |
| Crackling at loud words | recorded too loud | cannot be repaired. Record again so that the peaks stay below -6 dB |
| Loudness jumps between lessons | different days | `sound` for every file, with the same target |
| Sound comes later than the picture | headphones without cable, or a variable frame rate | record with a cable. `check` names a variable rate |

## Sources

Read on 2026-12-25: AES TD1008, [summary](https://productionadvice.co.uk/td1008/) · Apple, [audio requirements](https://podcasters.apple.com/support/893-audio-requirements) · EBU, [R 128](https://tech.ebu.ch/docs/r/r128v4_0.pdf) · W3C, [background sound](https://www.w3.org/WAI/WCAG22/Understanding/low-or-no-background-audio.html) · YouTube, [Audio Library](https://support.google.com/youtube/answer/3376882), [copyright claims](https://support.google.com/youtube/answer/6013276), [AI label](https://support.google.com/youtube/answer/14328491) · Creative Commons, [the licences](https://creativecommons.org/share-your-work/cclicenses/), [text of CC BY 4.0, section 1a on music and moving pictures](https://creativecommons.org/licenses/by/4.0/legalcode.en) · Kevin MacLeod, [how to credit](https://incompetech.com/music/royalty-free/faq.html)
