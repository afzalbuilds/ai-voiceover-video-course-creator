# Captions

People watch without sound, in a second language, in a loud train, or they cannot hear. Captions are also what search and AI systems read. For a course they are not a decoration, they are a part of it.

Contents: [make them](#make-them) · [what good captions look like](#what-good-captions-look-like) · [correct them](#correct-them) · [formats](#formats) · [in the picture](#in-the-picture) · [the transcript](#the-transcript) · [where to upload](#where-to-upload) · [sources](#sources)

## Make them

| You have | Do |
|---|---|
| A lesson made here | nothing. `render` writes `lesson.srt` and `lesson.vtt` from the script, word by word in step with the voice, with the right spelling |
| A recording cut with `tighten --script` | nothing. The captions lie beside it |
| Any other video | `python3 scripts/video.py captions talk.mp4 --language en --names names.txt` |
| A caption file from somebody else | `python3 scripts/video.py captions old.srt --video talk.mp4` checks it, `-o new.vtt` writes it again |

`names.txt` holds names and technical words, one per line, so that the recognizer writes "Kubernetes" and not "Cooper Netties". A `pronunciation.txt` works too.

## What good captions look like

| Rule | Value |
|---|---|
| Letters in a line | 42 at most, about 25 in upright video |
| Lines | 2 at most, 1 when they are burned into a lesson |
| Speed | 20 letters per second at most, 15 is comfortable |
| Shortest and longest time | 5/6 of a second, 7 seconds |
| In step with the voice | within about a third of a second |
| Text | what is said, word for word, without "um" |

- **Break lines where the sentence breathes:** before "and", "because", "that", before a preposition. Never between an article and its noun, or a first and a last name.
- One caption, one thought. A sentence that is over does not share a caption with the next one, if there is room.
- **Commands and names in their real spelling:** `docker compose up`, not "docker compose up" spoken as words like "dot slash".
- Numbers as digits when they are technical: "port 8080", "3 seconds".
- Sounds only when they matter: `[error sound]`, `[applause]`.
- Several people: a name before the text when it changes, `ANNA: Exactly.`

The program here does the line breaks and times by these rules. `captions file.srt` names every caption that breaks one.

## Correct them

Captions from speech recognition are a draft. The W3C counts automatic captions only when they are fully correct.

1. Read the whole text once **without** the video. Wrong words jump out.
2. Look especially at names, commands, numbers, "can" and "can't", and at the end, where recognizers like to invent a "Thank you for watching".
3. Then check: `python3 scripts/video.py captions talk.srt --video talk.mp4 --listen` compares them with the sound and tells you when they come too early or too late.
4. All of them late by the same time? `--shift -0.4 -o talk-new.srt`.

## Formats

| File | For |
|---|---|
| `.srt` | YouTube, LinkedIn, most editors |
| `.vtt` | Udemy, web pages, course platforms |

Convert: `python3 scripts/video.py captions talk.srt -o talk.vtt`. Both are plain text in UTF-8. Position and colour are lost on many platforms, so do not use them.

**Never change a caption file after the video was cut again** by guessing. Make it anew, or shift it.

## In the picture

`render --burn` and `short` draw captions into the picture.

- In shorts: yes. Many people watch them without sound, and the apps show separate captions badly.
- In lessons: better no. They cover something, cannot be switched off, translated, searched or enlarged. Give the file instead.

The slide check knows about them: with `--burn`, everything that captions would cover is reported.

## The transcript

`render` also writes `transcript.md`: the whole text with a heading and time for each scene. Put it below the video on your own page, people search in it, and search engines read it.

For people who can neither see nor hear, a transcript has to say what is shown as well ("The terminal answers with one line, the address"). If your narration already says what can be seen, it is almost there: that is one more reason not to say "as you can see here".

## Where to upload

- **YouTube:** Studio, Subtitles, choose the language, Add, Upload file, With timing. The automatic ones stay in the list. Delete them if yours are better, so that nobody gets the wrong ones.
- **Udemy:** `.vtt` for each lecture. Automatic captions may appear for a moment after the upload. Check a day later that yours are active.
- **Own page:** `publish.py page` puts them into the player.
- **Moodle and others:** `publish.py scorm` packs them with the video.

Other languages: see [translating a finished lesson](../../voiceover/references/translate-and-dub.md).

## Sources

Read on 2026-12-25: Netflix, [English style guide](https://partnerhelp.netflixstudios.com/hc/en-us/articles/217350977-English-USA-Timed-Text-Style-Guide) and [general requirements](https://partnerhelp.netflixstudios.com/hc/en-us/articles/215758617-Timed-Text-Style-Guide-General-Requirements) · BBC, [subtitle guidelines](https://www.bbc.co.uk/accessibility/forproducts/guides/subtitles/) · W3C, [captions](https://www.w3.org/WAI/media/av/captions/) and [transcripts](https://www.w3.org/WAI/media/av/transcripts/) · YouTube, [file types](https://support.google.com/youtube/answer/2734698), [adding captions](https://support.google.com/youtube/answer/2734796)
