---
name: voiceover
description: Turns a script into finished narration with AI voices (ElevenLabs, Google Gemini TTS, OpenRouter, Fish Audio, MiniMax, Cartesia, HeyGen, Inworld, Azure, OpenAI-compatible and local models such as Kokoro) or with the user's own recording. Directs emotion sentence by sentence, checks every word with speech recognition, repeats bad takes, and gives exact word times for captions and slides. Use it for any voiceover, narration, text to speech, TTS, AI voice, dubbing or translated audio, and also when somebody asks which voice service to take, how an API of these services works, how to add emotion, pauses or emphasis, why a voice sounds flat, robotic or says a word wrong, what a narration costs, or wants to clean up a recording with repeated sentences.
---

# Voiceover

Makes narration that people can listen to for an hour. The script file says what is spoken and how, `scripts/voice.py` does the rest: it translates the directions for the chosen service, orders the takes, listens to them, repeats what went wrong, joins everything at one loudness and writes down when each word is spoken.

`voice.py` needs Python 3.9 or newer and ffmpeg 5.1 or newer. A speech recogniser (whisper.cpp or faster-whisper) is optional, but without it nobody checks the words. Commands start in the folder of this skill, and `lesson/` stands for the user's lesson folder, which lies in their project and never inside the plugin. On Windows, write `python` in place of `python3`. `speak` can take minutes, because it listens to every take. Run it in the background or with a long time limit. If it was stopped, run the same command again: it goes on where it was, and nothing is paid twice.

## Before the first word is paid

1. **Look what is there.** `python3 scripts/voice.py doctor` shows ffmpeg, the recogniser and the services for which a key is found.
2. **Choose the voice with the user.** If they named one, or if `course.txt` names one, use that and nothing else. If not, read [choose-a-voice.md](references/choose-a-voice.md), suggest two that fit, and let them hear both: `voice.py compare "a real sentence" --with gemini:Charon --with system`. Voices are a matter of taste, so the user decides and not you.
3. **Say the price.** `voice.py estimate lesson/` shows length and cost, `--all` compares all services. Tell the user before you order more than a test, because it is their money. `speak` stops by itself above `--max-dollars` (5 by default).
4. **Never ask for a key in the chat.** Keys in a chat are stored in its history. Give the user the command that `voice.py doctor --provider NAME` prints. They run it themselves, and it asks for the key without showing it.
5. **Somebody else's voice?** Only with their written consent, see [consent-and-disclosure.md](references/consent-and-disclosure.md). Refuse imitations of real people who did not agree.

## The script

One file, `script.md`, in a folder for each lesson:

```markdown
---
title: How DNS finds a website
provider: gemini
voice: Charon
---

## Names for people, numbers for computers
> Left a person and a name, right a server and a number.

[friendly, clear] People remember names, like {example.com|example dot com}.

[delighted] So something has to translate one into the other. [short pause] That is *DNS*, the phone book of the internet.
```

| Write | Meaning |
|---|---|
| `## Heading` | a new scene. With slides: the next slide |
| a paragraph | a step: one request, one place where the picture may change |
| `[calm, clear]` | how to say what follows, until the next bracket or the end of the paragraph |
| `[short pause]` `[long pause]` `[pause 1.5]` | silence |
| `[sigh]` `[laugh]` `[chuckle]` `[breath]` | a sound, where the service can do it |
| `*word*` | stress |
| `{shown\|spoken}` | the captions show the left side, the voice says the right side |
| `> note` | for the picture, not spoken |

Settings for a whole course go into `course.txt` beside the lesson folders (`provider = gemini`, one per line). Words that are always spoken in a special way go into `pronunciation.txt`: start with [assets/pronunciation.txt](assets/pronunciation.txt), which has 40 technical words, and read [pronunciation.md](references/pronunciation.md).

**Directing is most of the work.** Read [direct-the-voice.md](references/direct-the-voice.md) before you write directions. It has the rules, 20 tested directions for teaching moments, and what each service makes of them. In short: write a feeling, an energy and a pace, change it every one or two sentences, be bolder than feels right, and stay calm for everything that people have to type.

## Make it

```bash
python3 scripts/voice.py lint lesson/          # what a voice will stumble over
python3 scripts/voice.py speak lesson/         # build/narration.wav and narration.json
python3 scripts/voice.py review lesson/        # a page with all takes, to listen
python3 scripts/voice.py redo lesson/ 2.3      # one more take of scene 2, step 3
python3 scripts/voice.py pick lesson/ 2.3 1    # take 1 was better
```

- Speak one scene first (`--only 1.1,1.2`) and let the user hear it. A wrong voice is cheap to change now.
- `speak` can be repeated at any time: only new or changed sentences are ordered. So change the text of a bad sentence instead of ordering it ten times. Never delete `takes/`, it is what the user paid for.
- For a course with many lessons, `--batch` with Gemini costs half. It can take hours.
- Places that still sound wrong are listed at the end. Listen to them, or ask the user to. [repair-a-take.md](references/repair-a-take.md) explains every message.

Report the length, the cost and the places worth listening to. Do not say that it "sounds great": you did not hear it.

## The user speaks

`voice.py use lesson/ recording.wav` takes a raw recording, sound or video, and keeps the last good try of every sentence. Everything that was said twice, and remarks in between, are cut out. Room, microphone and technique are in [record-yourself.md](references/record-yourself.md).

## Pages for each task

| Task | Read |
|---|---|
| Which service, prices, limits | [choose-a-voice.md](references/choose-a-voice.md) |
| Emotion, stress, pauses, pace | [direct-the-voice.md](references/direct-the-voice.md) |
| Technical words, names, numbers | [pronunciation.md](references/pronunciation.md) |
| A take is wrong, strange noises | [repair-a-take.md](references/repair-a-take.md) |
| Own recording | [record-yourself.md](references/record-yourself.md) |
| Other languages, dubbing | [translate-and-dub.md](references/translate-and-dub.md) |
| Consent, labels, laws | [consent-and-disclosure.md](references/consent-and-disclosure.md) |
| A clone of a voice | the skill `clone-voice` |

One page for each service, with the address of its API, a complete request, its tags and its traps. Read only the one you need: [ElevenLabs](references/elevenlabs.md), [Gemini](references/gemini.md), [OpenRouter](references/openrouter.md), [Fish Audio](references/fish-audio.md), [MiniMax](references/minimax.md), [Cartesia](references/cartesia.md), [HeyGen](references/heygen.md), [Inworld](references/inworld.md), [OpenAI](references/openai.md), [Azure, Mistral, xAI, Google Cloud, Deepgram, Amazon and others](references/other-providers.md), [free models on your computer](references/local-models.md).

If you have a connector (MCP) for a voice service but no key for `voice.py`, let the connector speak scene by scene, save the files, and put them together with `voice.py use lesson/ 1.mp3 2.mp3 3.mp3`. That checks them against the script and finds the word times as well.

## What comes out

`build/narration.wav` (48 kHz, -16 LUFS) and `build/narration.json`:

```json
{"title": "...", "audio": "narration.wav", "duration": 114.6, "word_times": "exact",
 "voice": "gemini / gemini-3.8-flash-tts / Charon", "made_from": "3f9a1c0be27d",
 "scenes": [{"title": "...", "start": 0.0, "duration": 12.1,
   "steps": [{"id": "1.1", "start": 0.5, "end": 5.2, "text": "...", "words": [["You", 0.5, 0.62]]}]}],
 "problems": [{"step": "2.3", "take": 1, "problem": "missing \"the\"", "text": "..."}]}
```

The skills `slides` and `edit-video` read this file. That is how the pictures know when a word is spoken. `made_from` is a fingerprint of the script: when the script changes, `course.py status` shows that the voice is out of date.
