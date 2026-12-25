# OpenRouter

Best for: trying many voices with one key. In December 2026 its speech address reaches 56 models from ElevenLabs, Google, Fish Audio, HeyGen, MiniMax, Qwen, Microsoft, Inworld, Mistral, Speechify, Deepgram, xAI, Resemble and others.

Verified against the official docs and the live model list on 2026-12-25.

| Question | Answer |
|---|---|
| API address | `https://openrouter.ai/api/v1/audio/speech` (same form as OpenAI's speech address) |
| Key | Header `Authorization: Bearer ...`, environment variable `OPENROUTER_API_KEY` |
| Emotion control | Depends on the model: a free-text `instructions` field, or tags inside the text |
| Cloning | On some models, without storing anything: you send the sample with every request (`input_references`) |
| Word times for captions | On some models (`timestamp_granularities`): among others ElevenLabs, HeyGen, Fish Audio, MiniMax, Speechify, AssemblyAI, Seed and Grok |
| Commercial use | Per model. Variants that end in `:free` are for trying out, read their terms first |
| Output | Raw sound, not JSON. `pcm` by default, so set `response_format` |

## Find models, voices and prices (no key needed)

```bash
curl "https://openrouter.ai/api/v1/models?output_modalities=speech"      # all voice models with prices
curl "https://openrouter.ai/api/v1/audio/speech/models/elevenlabs/eleven-v4"   # voices, formats, limits of one model
```

`voice.py` reads these lists itself, so its prices are always the current ones:

```bash
python3 scripts/voice.py models --provider openrouter
python3 scripts/voice.py voices --provider openrouter --model heygen/heygen-voice-1
python3 scripts/voice.py speak lesson/ --provider openrouter --model fish-audio/s3-pro --voice A_FISH_VOICE_ID
python3 scripts/voice.py speak lesson/ --provider openrouter --model heygen/heygen-voice-1 --sample me.wav --sample-text "The exact words of the sample."
```

Each model gets the directions in its own form: tags for ElevenLabs, Fish, HeyGen, Inworld, Voxtral and Grok, a style text for Gemini and Qwen, nothing for models that cannot act.

## A few models for narration

| Model | Price per 1M characters | How to direct it | Clone from a sample |
|---|---|---|---|
| `elevenlabs/eleven-v4` | $80 | `[tags]` in the text | No (your own ElevenLabs voice works with your own key) |
| `google/gemini-3.8-flash-tts` | $9 per 1M audio tokens, about $16 (it doubles in January 2027) | `instructions` | No (only through Google directly) |
| `heygen/heygen-voice-1` | $15 | fixed list of `[tags]` | Yes |
| `heygen/heygen-voice-1-turbo` | $4 | fixed list of `[tags]` | Yes |
| `fish-audio/s3-pro` | $15 | `[any direction]` or `instructions` | Yes |
| `fish-audio/drama-3` | $10 | `[any direction]` | Yes |
| `qwen/qwen-audio-3.1-tts-plus` | $30 | `instructions`, tags | No, but `qwen/qwen-audio-3.1-tts-next` can |
| `minimax/speech-2.8-hd` | $100 | voice settings | No |
| `resembleai/chatterbox-turbo` | $1 | tags | No |

## Speak

```bash
curl https://openrouter.ai/api/v1/audio/speech --fail \
  -H "Authorization: Bearer $OPENROUTER_API_KEY" -H "Content-Type: application/json" \
  -d '{
    "model": "google/gemini-3.8-flash-tts",
    "voice": "Kore",
    "instructions": "very cheerful, big smile, high energy",
    "input": "Hello everyone, and WELCOME back!",
    "response_format": "wav"
  }' --output line.wav
```

## Clone without storing a voice

```json
{
  "model": "heygen/heygen-voice-1",
  "input": "[excited] Hello everyone, and welcome back!",
  "response_format": "pcm",
  "input_references": [
    {"type": "input_audio", "input_audio": {"data": "data:audio/wav;base64,..."}},
    {"type": "text", "text": "The exact words of the sample."}
  ]
}
```

Leave out `voice` when you send a sample. Send the transcript: it makes the copy more stable. Which endpoints accept samples is listed in `supports_voice_cloning` of the endpoints API.

## Traps

- **Fish Audio models list no voices.** Pass the ID of a voice from fish.audio as `voice`.
- **`:free` variants are not for your videos.** They are for trying out, and their terms rule out commercial use.
- **Formats differ.** HeyGen gives only `pcm` (44.1 kHz), Gemini only `pcm` and `wav`, most others `mp3` and `pcm`. The sample rate of `pcm` is in the answer's `Content-Type`.
- **The same field means different things.** `instructions` goes to Gemini as the style, is put in brackets before the text for Fish, and has no effect on HeyGen.
- **`speed`** gives an error or nothing on models without a speed range.
- **Long clips:** MiniMax `pcm` fails above about 2.5 minutes. Use `mp3` or shorter pieces.
- **Your sample travels with every request.** Send only voices you may use, and look at the provider's data policy. `"provider": {"zdr": true}` limits the request to providers that store nothing.

## Sources

[Text-to-speech guide](https://openrouter.ai/docs/guides/overview/multimodal/tts), [Speech models](https://openrouter.ai/api/v1/audio/speech/models), [Models with prices](https://openrouter.ai/models?output_modalities=speech)
