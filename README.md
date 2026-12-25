<p align="center"><img src="assets/icon.png" width="104" height="104" alt=""></p>

# AI Voiceover, Voice Cloning and Video Course Creator

[![Tests on Linux, Windows and macOS](https://github.com/afzalbuilds/ai-voiceover-video-course-creator/actions/workflows/test.yml/badge.svg)](https://github.com/afzalbuilds/ai-voiceover-video-course-creator/actions/workflows/test.yml)

Open source skills for **Claude Code, Codex, Gemini CLI, Copilot, Cursor and other AI agents**. They turn an idea, an article or a code repository into a finished technical video: script, **AI voiceover** or your own **cloned voice**, animated slides, screen demos, captions, thumbnail and upload texts. Made for **YouTube** channels, **Udemy** courses and courses on your own site.

![A lesson about DNS: a diagram grows while the voice explains it, a terminal types a command, a quiz shows the answer](assets/demo.gif)

This lesson is in [examples/how-dns-works](examples/how-dns-works). One Markdown file has the words, one HTML file has the slides. The picture changes at the moment the voice says the word. A GIF has no sound, so [build it once](#try-it-without-an-agent) to hear it.

## What you can ask

- "Make a five minute YouTube video about how DNS works. The viewers are beginners."
- "Turn this repository into a course with ten lessons for Udemy."
- "Read this script with my ElevenLabs voice. Warm, a little excited, and calm where people type."
- "Clone my voice from this recording. What will the narration of 40 lessons cost?"
- "This voice sounds flat. Fix it."
- "Make slides from these notes, with the code from src/app.py, and a PDF handout."
- "Here is my recording with all the mistakes in it. Keep the good takes."
- "Clean up this screen recording. Cut the pauses, zoom in where I click, hide the API key, add captions."
- "Make three Shorts from this video."
- "Check this video before I upload it."

## The eight skills

| Skill | What it does |
|---|---|
| [make-lesson](skills/make-lesson/SKILL.md) | The whole way from an idea to a video. For courses it shows which lessons are missing or out of date and builds them with one command |
| [write-script](skills/write-script/SKILL.md) | Scripts for the ear, first sentences that hold the viewer, course outlines, quizzes, exercises |
| [voiceover](skills/voiceover/SKILL.md) | Narration with 11 voice services or your own recording. Emotion for each sentence, a listening test for every take, exact word times |
| [clone-voice](skills/clone-voice/SKILL.md) | Your own voice from a short recording: the text to read, the check of the sample, consent, a blind test |
| [slides](skills/slides/SKILL.md) | Presentations with moving diagrams, terminals that type, code, charts and quiz slides. HTML, PDF, PowerPoint and video from one file |
| [screen-recording](skills/screen-recording/SKILL.md) | Browser demos written as text, so you can record them again when the product changes. Real output of commands |
| [edit-video](skills/edit-video/SKILL.md) | Render, cut, zoom, hide private data, music, loudness, captions, Shorts, and the last check before you publish |
| [publish-video](skills/publish-video/SKILL.md) | Thumbnails, titles, descriptions, chapters, course pages, SCORM, streaming, accessibility |

Two reviewers come with them. `lesson-reviewer` reads the script as a beginner before you pay for a voice. `video-reviewer` looks at the finished video before the public does. They only report, they change nothing.

![Six slides in six looks: a network diagram, code, a chart, a quiz, a large number, and a diagram of DNS](assets/looks.png)

## One script, eleven voice services

You write the words, and how to say them:

```markdown
[excited, a little louder] It works! [short pause] And you wrote *one* command.
```

Every service wants this in another form. The plugin knows the form of each one:

| Service | What it receives |
|---|---|
| ElevenLabs | `[excited, a little louder] It works! [short pause] And you wrote ONE command.` |
| Fish Audio | `[excited, a little louder] It works! [break] And you wrote <emphasis>one</emphasis> command.` |
| Gemini | `It works! <short pause> And you wrote ONE command.` with the style "excited, a little louder" beside it |
| HeyGen | `[excited] It works! [pause] And you wrote one command.` |
| MiniMax | `It works! <#0.4#> And you wrote one command.` with the emotion `happy` |

Prices and limits, read on 25 December 2026:

| Service | 10 minutes of speech | Emotion | Your own voice from | Tested |
|---|---|---|---|---|
| ElevenLabs v4 | $0.69 | free tags in the text | 1 to 2 minutes, paid plan | live\*, own API with a stand-in |
| Gemini 3.8 Flash TTS | $0.14, in a batch $0.07 | free direction for each passage | 10 to 30 seconds and a spoken consent | live, with a cloned voice and in a batch |
| Fish Audio S3 Pro | $0.13 | free tags, stress on a single word | 30 seconds | live\*, own API with a stand-in |
| HeyGen Voice 1 | $0.13 | fixed list of tags | 1 minute | live\* (Turbo), own API with a stand-in |
| Inworld TTS 2 | $0.17 | free directions | 10 to 30 seconds | live\*, own API with a stand-in |
| MiniMax 2.8 HD | $0.86 | eight emotions | 10 seconds to 5 minutes | live\* (Turbo), own API with a stand-in |
| Cartesia Sonic 3.6 | $0.43 | one word for each request | 10 to 60 seconds | stand-in |
| Azure HD | $0.19 | fixed style words | only after an application | stand-in |
| Local models, for example Kokoro | free | depends on the model | 3 to 30 seconds | live\*, local server with a stand-in |
| The voice of your computer | free | none | no | live on macOS, Windows and Linux |

\* Through [OpenRouter](skills/voiceover/references/openrouter.md), the eleventh service: one key for many models. "Stand-in" is a small test server that behaves as the official documentation says. If one of these services answers differently in reality, please [tell me](https://github.com/afzalbuilds/ai-voiceover-video-course-creator/issues).

Each service has a page with its API, its tags, its limits and its traps, for people who build their own tools: [ElevenLabs](skills/voiceover/references/elevenlabs.md), [Gemini](skills/voiceover/references/gemini.md), [OpenRouter](skills/voiceover/references/openrouter.md), [Fish Audio](skills/voiceover/references/fish-audio.md), [MiniMax](skills/voiceover/references/minimax.md), [Cartesia](skills/voiceover/references/cartesia.md), [HeyGen](skills/voiceover/references/heygen.md), [Inworld](skills/voiceover/references/inworld.md), [OpenAI](skills/voiceover/references/openai.md), [Azure and others](skills/voiceover/references/other-providers.md), [local models](skills/voiceover/references/local-models.md). How to write directions is in [direct-the-voice.md](skills/voiceover/references/direct-the-voice.md).

## Install

The skills run programs on your computer, so you need an agent with a terminal.

**Claude Code**

```bash
claude plugin marketplace add afzalbuilds/ai-voiceover-video-course-creator
```

```bash
claude plugin install video-course-creator@afzalbuilds-creator
```

**Other agents**

| App | Command |
|---|---|
| OpenAI Codex | `codex plugin marketplace add afzalbuilds/ai-voiceover-video-course-creator`, then `codex plugin add video-course-creator@afzalbuilds-creator` |
| Gemini CLI | `gemini extensions install https://github.com/afzalbuilds/ai-voiceover-video-course-creator` |
| GitHub Copilot CLI | `copilot plugin marketplace add afzalbuilds/ai-voiceover-video-course-creator`, then `copilot plugin install video-course-creator@afzalbuilds-creator` |
| Grok Build | `grok plugin install afzalbuilds/ai-voiceover-video-course-creator` |
| Cursor, OpenCode, Cline, Amp, Goose and others | `npx skills add afzalbuilds/ai-voiceover-video-course-creator` and choose all eight skills, because they use each other |

I installed it in Claude Code. The files for the other apps follow the same format as my other plugins. Please tell me if one of them does not work.

**What it needs:** Python 3.9 or newer, ffmpeg 5.1 or newer, and Chrome, Edge or Chromium. There is nothing to install with pip or npm. A speech recognizer ([whisper.cpp](https://github.com/ggml-org/whisper.cpp) or faster-whisper) is optional. With it, every take is checked word by word. This shows what is missing, and how to get it:

```bash
python3 skills/make-lesson/scripts/course.py doctor
```

On Windows, write `python` in place of `python3`.

**Keys:** you need a key only for the voice service that you choose. Put it into the environment (`ELEVENLABS_API_KEY`, `GEMINI_API_KEY` and so on) or into the password store of your computer. `python3 skills/voiceover/scripts/voice.py doctor --provider gemini` prints the command. Never paste a key into a chat. How the programs treat your keys is in [SECURITY.md](SECURITY.md).

## Try it without an agent

The programs work alone too. This makes the lesson from the picture above with the free voice of your computer:

```bash
git clone https://github.com/afzalbuilds/ai-voiceover-video-course-creator && cd ai-voiceover-video-course-creator
```

```bash
python3 skills/voiceover/scripts/voice.py speak examples/how-dns-works --provider system
```

```bash
python3 skills/edit-video/scripts/video.py render examples/how-dns-works
```

The result is `examples/how-dns-works/build/lesson.mp4` with captions, chapters and a transcript beside it. With `--provider gemini` or another service you hear the difference.

| Program | Does |
|---|---|
| `course.py` | what is missing, new course, state of all lessons, build all, pack for upload |
| `voice.py` | voices, prices, speaking, checking, retakes, cloning, own recordings |
| `slides.py` | deck, check, pictures, PDF, PowerPoint, themes from your brand colour |
| `record.py` | real output of commands, written browser demos |
| `video.py` | render, Shorts, cut, sound, captions, privacy search, final check |
| `publish.py` | thumbnails, texts, web page, SCORM package, streaming files |

## How a lesson looks

```text
my-lesson/
  script.md          the words, scene by scene, with directions for the voice
  slides.html        one section for each scene
  footage/           screen recordings, if there are any
  takes/             everything that was ever spoken. Paid, so never deleted
  build/             the results: lesson.mp4, captions, transcript, thumbnail
```

Change a sentence, and only this sentence is ordered and paid again. Change a slide, and only this scene is drawn again. That is why a lesson can be corrected a year later.

## Why the results are better

- **The voice acts.** A direction for each sentence, not one style for the whole file. There are 20 tested directions for teaching: a warning, a joke, the moment when it works.
- **Somebody listens.** Every take is compared with the script. Swallowed words, repeated sentences and strange noises are found and ordered again before you hear them. For this it needs the optional speech recognizer.
- **Pictures wait for words.** Word times come from the service or from the recognizer, so an arrow grows when its word is spoken.
- **Slides are checked like code.** Overlaps, tiny letters, weak contrast, text that comes too early, sentences that are only read out.
- **It is based on research.** The guides use studies about learning with video, the W3C rules for accessibility, the caption rules of Netflix and the BBC, and the official help pages of YouTube. The list is in [SOURCES.md](SOURCES.md).

![The same three thumbnails in three sizes, as people see them on a computer and on a phone](assets/thumbnails.png)

## Money, privacy and consent

- **You see the price first.** `voice.py estimate` compares all services. An order stops by itself above 5 dollars, or above your own limit.
- **Only your text goes to the voice service that you choose.** Your voice sample goes there too when you clone. Slides, recordings and videos stay on your computer.
- **Before you publish,** `video.py scan` reads the pictures of your video and finds API keys, passwords, mail addresses and your own list of private words. It covers them if you want.
- **Clone only your own voice,** or the voice of somebody who agreed in writing. The skill has a note for that, and a summary of the rules in the EU and the USA. It is not legal advice.

## Questions

**Can I use an AI voice on YouTube and earn money with it?**
Yes. YouTube says that a copy of your own voice needs no label. Its help page does not name other AI voices, so the plugin writes one honest sentence about the voice into your description. Videos made in masses after one pattern earn nothing, with or without AI. The content has to be yours. Details: [youtube.md](skills/publish-video/references/youtube.md).

**Does Udemy accept AI voices?**
Yes, when the voice is clear and natural. You have to say in the course description that you used AI, and a course made completely by AI is not accepted. Details: [course-platforms.md](skills/publish-video/references/course-platforms.md).

**What does the narration of a whole course cost?**
40 lessons of five minutes are 200 minutes of speech. That is about $1.40 with Gemini in a batch and about $14 with ElevenLabs v4, at the prices above.

**Can I use it without paying anything?**
Yes. Use your own recording, a local model, or the voice of your computer as a draft.

**Is this an AI video generator like Sora or Veo?**
No. It makes no invented film scenes. It makes what technical viewers need: diagrams, code, terminals, real screens and a good voice.

**Which languages work?**
Every language your voice service speaks. Slides and captions also work from right to left (Arabic, Urdu, Hebrew) and without spaces (Chinese, Japanese, Thai). A translation can be fitted to the times of a finished video.

**Can I use my own slides or my own voice?**
Yes. `voice.py use` cuts a raw recording to the script. PowerPoint slides go into a video as pictures or as a recording.

## What was tested

In December 2026, on a Mac with an M1 Pro and on the test machines of GitHub:

- **Voices, live.** Gemini directly: speech, a cloned voice, a batch. Through OpenRouter, one line each with nine models: Gemini 3.8 Flash TTS, ElevenLabs v4, HeyGen Voice 1 Turbo, Fish S3 Pro, MiniMax 2.8 Turbo, Inworld TTS 2, Qwen Audio 3.1 TTS Plus, Voxtral Mini TTS and Kokoro. The speech recognizer understood every line correctly.
- **Voices, with a stand-in.** The direct connections to ElevenLabs, Fish Audio, MiniMax, Cartesia, HeyGen, Inworld, Azure and to servers that work like OpenAI, and the command that makes a clone. Nobody has tried these with the real service yet.
- **Whole lessons.** The DNS lesson above, with a cloned voice, from the script to the checked video. Smaller samples in German, Hebrew, Thai, Chinese and Arabic.
- **A new user.** A fresh AI agent got only this plugin and one sentence. It made a finished video about `git stash` in under four minutes. What it stumbled over is repaired.
- **The first steps above.** On new machines with Ubuntu and Windows, and in a new copy on the Mac: from the free voice to the captions, the privacy search, the PDF, the PowerPoint file and the thumbnails.
- **Automatic tests.** There are 151. They run after every change on Ubuntu, Debian, Windows and macOS, with Python 3.9 to 3.15 and ffmpeg 5.1 to 9.1.

Not tried yet: a SCORM package inside a real Moodle, and the installation in the other apps.

## Contributing

Ideas, corrections and new voice services are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) shows how to add a service in one file and how to run the tests. If prices or limits have changed, please open an issue with a link to the official page.

## License

[MIT](LICENSE). Made by [Muhammad Afzal](https://github.com/afzalbuilds). The fonts Instrument Sans, Inter, JetBrains Mono and Platypi are under the [SIL Open Font License](skills/slides/assets/fonts/OFL.txt). This project does not belong to any of the companies named here.
