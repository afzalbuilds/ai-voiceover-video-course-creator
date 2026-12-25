# Translating a finished lesson

Four ways, from cheap to good. Start with the first, and look at YouTube Analytics before you pay for the others: which countries already watch you?

| Way | Work | What viewers get |
|---|---|---|
| [Translated captions](#1-translated-captions) | minutes | your voice, readable in their language |
| [A second sound track](#2-a-second-sound-track-for-the-same-video) | translate the script | one video with a language menu. The pictures stay as they are |
| [The whole lesson again](#3-the-whole-lesson-again) | translate script and slides | voice, slides and captions in one language. Best for courses |
| [Automatic dubbing](#4-automatic-dubbing) | none | a quick test. You cannot correct it |

One or two languages done completely help more than ten that were started.

## Rules for the translation

- **Translate what is meant, not the words.** Jokes, comparisons and examples have to work in the other country.
- **Leave commands, file names, code and error messages alone.** Name a menu the way it stands on the screen. If the program is shown in English, say the English label and explain it once.
- **Decide each technical term once** and write the list down before you start. Many languages keep the English word.
- **Make it shorter.** Text of more than 70 letters grows to about 130 percent on the way from English into other European languages ([W3C, with numbers from IBM](https://www.w3.org/International/articles/article-text-size)). A slide that was full before is too full now.
- **Make a new `pronunciation.txt`.** "SQL" is spelled out in German and may be read as a word in English. Keep one list for each language in the folder of that language.
- **Let somebody read it who grew up with the language,** at least the first lesson. If nobody is there, have another model translate it back and compare the meaning. That finds wrong sentences, not clumsy ones.
- Directions like `[friendly, clear]` stay in English, also in a Spanish script. Gemini, HeyGen and Inworld ask for that.

## 1. Translated captions

Copy `build/lesson.srt`, translate the text, and leave numbers and times as they are. Then:

```bash
python3 ../edit-video/scripts/video.py captions lesson.es.srt --video lesson/build/lesson.mp4 -o lesson/build/lesson.es.vtt
```

This breaks long lines again, writes the other format, and names every caption that is on the screen for too short a time to be read. Shorten those. YouTube takes `.srt` and `.vtt`, Udemy only `.vtt`.

Translate title and description as well. YouTube shows them to people who use that language, and they are found by its search.

## 2. A second sound track for the same video

YouTube can hold several audio tracks for one video, if your channel has the advanced features. The file has to be about as long as the video, and every sentence has to come at the right picture.

1. Copy `script.md` into a new folder and translate it. **Keep all headings and paragraphs**, one for one.
2. Write two lines at the top:

```
---
title: Cómo encuentra el DNS una página
language: es
fit: ../lesson
---
```

3. Make the voice as always: `python3 scripts/voice.py speak lesson-es/`

`fit` names the finished lesson. Every step starts at the moment when it starts there, and the track is exactly as long as the video. A step that is too long is spoken up to a fifth faster. If that is not enough, it is listed as "too long for the picture": say it shorter, that is better than hurrying.

Upload `lesson-es/build/narration.wav` in YouTube Studio under Languages, Add language, Dub. If an automatic dub of that language is there already, delete it first ([YouTube](https://support.google.com/youtube/answer/13338784)).

To make a video file with this voice instead, for a course platform:

```bash
ffmpeg -i lesson/build/lesson.mp4 -i lesson-es/build/narration.wav -map 0:v -map 1:a -c:v copy -af "pan=stereo|c0=c0|c1=c0" -c:a aac -b:a 320k lesson-es.mp4
```

## 3. The whole lesson again

Copy the folder without `build/` and `takes/`. Translate `script.md` and the text in `slides.html`, set `language: es`, and leave out `fit`. Then make voice, slides and video as for a new lesson. Everything is timed anew, so nothing has to be squeezed.

Two things to look at:

- `data-word="..."` in the slides waits for a word of the script. It has to be a word of the translated script now. `slides.py check` names those that are not found.
- Commands, terminal output and screenshots can usually stay. Recordings of a program in the wrong language are better made again: `record.py browser` needs only the new labels in its text file.

## 4. Automatic dubbing

- **YouTube** dubs by itself. It is switched on for most channels that may use it, up to videos of 120 minutes, and you cannot correct the result. If you do not want surprises, choose "Publish manually" in Studio under Settings, Content, Automatic dubbing, and listen before it goes out ([YouTube](https://support.google.com/youtube/answer/15569972)). Technical words and names are its weak side, as YouTube says itself.
- **ElevenLabs** [Dubbing](https://elevenlabs.io/docs/overview/capabilities/dubbing) and **HeyGen** [video translation](https://developers.heygen.com/docs/video-translate.md) take a finished video and copy the speaker's voice. Good when the script no longer exists. If you have it, way 2 or 3 is cheaper, and you control each word.

## Your own voice in another language

| Service | What its documentation says |
|---|---|
| ElevenLabs v4 | fluent and without a foreign accent. A professional clone with more `clone_strength` keeps more of it |
| Inworld TTS 2 | speaks the other language natively, but sounds most like you in the language of the sample. Voices can be "localized" |
| Fish Audio | names dubbing as a use of its clones |
| HeyGen | send `language` with the text. A wrong one gives a wrong accent |
| Cartesia | one clone speaks one language, others are added for credits |
| Gemini | more than 130 languages, but nothing about the accent of a cloned voice. Try it |

Listen to a whole minute before you order a course. A clone from an English sample can have an accent in one language and none in another. A sample in the target language helps, if you speak it.

Tell people that it is a translation by machine, and where they can report mistakes. The rules are in [consent and disclosure](consent-and-disclosure.md).

Verified on 2026-12-25 against the pages of YouTube, ElevenLabs, HeyGen and the W3C that are linked above.
