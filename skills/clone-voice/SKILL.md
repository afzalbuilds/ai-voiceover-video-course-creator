---
name: clone-voice
description: Makes an AI copy of the user's own voice for narration, with Google Gemini voice replication, ElevenLabs instant or professional cloning, Fish Audio, HeyGen, Cartesia, MiniMax, Inworld, OpenRouter or a free local model. Covers the text to read, the check of the sample, consent, the API calls, a listening test and how to keep the voice safe. Use it whenever somebody wants to clone a voice, make a custom voice or a digital double of their voice, narrate a course in their own voice without recording every lesson, or asks why a clone sounds flat, robotic, noisy or not like them. Also use it for questions such as how long a sample has to be, which service clones best or cheapest, or whether cloning somebody else is allowed.
---

# Cloning a voice

Six steps from a recording to a voice that reads whole courses. The tool is `voice.py` of the skill `voiceover` (`../voiceover/scripts/voice.py` from this folder). On Windows, write `python` in place of `python3`.

## 1. Whose voice is it?

Ask, if it is not clear. The user's own voice is fine. For anybody else, a written yes to exactly this use comes first: [consent and disclosure](../voiceover/references/consent-and-disclosure.md) has a note to copy. Do not clone celebrities, politicians, other creators, children, or a person who "surely would not mind", and do not describe a real person to a voice designer to get around it. Without consent, offer a library voice instead.

## 2. Choose the service

| The user wants | Take |
|---|---|
| A long course for a few dollars, directed sentence by sentence | Gemini: half a minute of sample, a spoken consent sentence, a normal paid key |
| The most lively delivery | ElevenLabs: Starter plan for an instant clone, Creator for a professional one |
| To try it without paying | HeyGen instant clone (free during the preview), or Fish Audio's free model |
| Nothing stored anywhere | OpenRouter: the sample goes along with each request (`--sample`) |
| Nothing leaves the computer | a [local model](../voiceover/references/local-models.md): VoxCPM2, Qwen3-TTS and others |

Prices and limits are in [choose-a-voice.md](../voiceover/references/choose-a-voice.md). If the user already has an account, take that one: two clones of the same sample differ less than two samples of the same person.

## 3. Record the sample

Give the user the text and the rules in [record-a-sample.md](references/record-a-sample.md). The most important one: speak in the mood that the lessons should have. Then check the file:

```bash
python3 ../voiceover/scripts/voice.py sample recording.wav -o sample.wav --seconds 30
```

If it prints `LOOK`, tell the user what to change and have them record again. A better sample is worth more than any setting.

Gemini also needs a consent sentence, read aloud by the same person, word for word. `voice.py consent --language en` prints the valid one from Google's page.

## 4. Make the voice

```bash
python3 ../voiceover/scripts/voice.py clone --provider gemini --sample sample.wav --consent consent.wav --name "Course voice" --i-have-consent
```

`--provider` can be `elevenlabs`, `gemini`, `fish`, `heygen`, `cartesia`, `minimax` or `inworld`. Fish and Inworld also use `--transcript "the exact words of the sample"`. OpenRouter stores no voices: there you write `voice.py speak lesson/ --provider openrouter --model heygen/heygen-voice-1 --sample sample.wav --sample-text "the exact words"`. `--i-have-consent` says that step 1 is done, so add it only when that is true.

The sample goes to that company, so name the service to the user before you send it. The key is read from the environment or from the password store of the computer: `voice.py doctor --provider NAME` shows how to put it there. Never ask for it in the chat.

The page of each service shows the same steps with plain HTTP, for people who build their own tools: [ElevenLabs](../voiceover/references/elevenlabs.md), [Gemini](../voiceover/references/gemini.md), [Fish](../voiceover/references/fish-audio.md), [HeyGen](../voiceover/references/heygen.md), [Cartesia](../voiceover/references/cartesia.md), [MiniMax](../voiceover/references/minimax.md), [Inworld](../voiceover/references/inworld.md), [OpenRouter](../voiceover/references/openrouter.md).

## 5. Listen before you believe it

Let the clone speak what the user's lessons are full of, and let the user judge:

```bash
python3 ../voiceover/scripts/voice.py compare "Welcome back! Have you ever deleted the wrong file? I have. So today we make a backup, with one command: rsync, dash a, then the two folders." --with gemini:VOICE_ID --with gemini:Charon
```

The page `listen.html` hides which is which. Ask three questions: Is it you? Would you listen to it for an hour? Is every word clear on a phone? If the answer to the first is no, go back to step 3 and not to the settings.

## 6. Keep it

- Write the voice into `course.txt` beside the lessons (`provider = gemini`, `voice = ...`), so that every lesson uses it. If the project is a public repository, keep `course.txt` out of it.
- Keep the original recording and the consent note. Voices can expire: MiniMax deletes a clone that was not used for seven days, and models are replaced every year. With the sample you make the voice again in a minute.
- Tell the audience in one sentence. Course platforms ask for it, and so do some laws.

Then go on with the skill `voiceover` to write directions and to make the narration.
