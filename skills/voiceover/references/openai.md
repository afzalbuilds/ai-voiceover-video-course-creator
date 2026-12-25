# OpenAI text to speech

**Do not start a new project on it.** `gpt-4o-mini-tts`, `tts-1` and `tts-1-hd` are closed on **6 January 2027**. OpenAI's replacement, `gpt-realtime-2.1-mini`, does not work on the `/v1/audio/speech` address. It needs the Realtime API, which is built for live conversations and not for narration.

Verified against the official docs on 2026-12-25.

## If you have an existing project

| Before | After |
|---|---|
| `gpt-4o-mini-tts` with `instructions` | Gemini with `style`, or OpenRouter with `instructions`. Both take free text, so your directions can stay |
| `tts-1`, `tts-1-hd` | Any OpenRouter voice model. The address has the same form: change the base address, the key, the model and the voice |
| A custom voice made from a recording | Clone it again elsewhere. OpenAI offers recorded voices only to selected customers |

## The address lives on

Many servers copy the form of `POST /v1/audio/speech` (`model`, `input`, `voice`, `response_format`, `speed`, `instructions`): OpenRouter, Inworld, and local servers for Kokoro, Chatterbox and others. `voice.py` speaks to all of them:

```bash
python3 scripts/voice.py speak lesson/ --provider openai-compatible --base-url http://localhost:8880/v1 --model kokoro --voice af_heart
```

It knows one address of your own, and [free voices on your own computer](local-models.md) says where to write it.

## Rule worth keeping

OpenAI's usage policy asks you to tell listeners that the voice is made by AI. Do this with every provider. See [consent and disclosure](consent-and-disclosure.md).

## Sources

[Text to speech](https://developers.openai.com/api/docs/guides/text-to-speech), [Deprecations](https://developers.openai.com/api/docs/deprecations), [Custom voices](https://developers.openai.com/api/docs/guides/custom-voices)
