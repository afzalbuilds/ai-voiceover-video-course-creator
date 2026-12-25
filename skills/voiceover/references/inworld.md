# Inworld TTS

Best for: free-text directions that hold until you change them, more than 200 languages and locales, and cloning on a pay-as-you-go account.

Verified against the official docs on 2026-12-25.

| Question | Answer |
|---|---|
| API address | `https://api.inworld.ai/tts/v1/voice` |
| Key | Header `Authorization: Basic ...` (not Bearer), environment variable `INWORLD_API_KEY` |
| Emotion control | Free directions in square brackets, in English. Only on `inworld-tts-2` |
| Cloning | Instant with 3 to 30 seconds, professional (beta) from a larger set of recordings |
| Word times for captions | Yes, in `timestampInfo` (word or character) |
| Commercial use | Yes, also on the pay-as-you-go plan |
| Output | mp3, wav, pcm, opus, flac up to 48 kHz. The sound is base64 in `audioContent` |

## Models

| Model | Price per 1M characters | Notes |
|---|---|---|
| `inworld-tts-2` | $20, less on monthly plans | Best quality, follows directions |
| `inworld-tts-2-flash` | $15, less on monthly plans | Faster. Ignores directions, performs only sounds such as `[laugh]` |

Batch jobs cost 20% less. One request takes 2,000 characters, a stream 4,000, an async job 10,000 on pay-as-you-go and 100,000 on paid plans.

## With voice.py

```bash
python3 scripts/voice.py voices --provider inworld --search en
python3 scripts/voice.py speak lesson/ --provider inworld --voice Dennis
```

Setting: `speed`. After a passage with a direction, `voice.py` writes `[reset]` when the next one has none. Otherwise the mood would stay.

## The request itself

```bash
curl -X POST https://api.inworld.ai/tts/v1/voice \
  -H "Authorization: Basic $INWORLD_API_KEY" -H "Content-Type: application/json" \
  -d '{
    "text": "[very cheerful, like greeting old friends] Hello everyone! [reset] Today we set up the server.",
    "voiceId": "Dennis",
    "modelId": "inworld-tts-2",
    "audioConfig": {"audioEncoding": "WAV", "sampleRateHertz": 48000},
    "timestampType": "WORD"
  }'
```

## Emotion and delivery

- **A direction holds until you change it.** The end of a sentence does not stop it. Write the next direction or `[reset]`.
- Describe the whole delivery: `[overwhelmed with excitement and barely able to contain yourself]` works better than `[excited]`.
- You can also set one property: `[articulate clearly]`, `[say with a rising pitch]`, `[very quiet]`, `[very slow]`, `[say playfully]`, `[whisper in a hushed style]`.
- `"synthesisContext": {"reasoning": "REASONING_ON", "reasoningContext": "Teacher in an online course."}` lets a language model write the directions for you. Useful for a first draft.
- `deliveryMode`: `STABLE` for reliable reading, or a more varied mode for acting.
- Pauses: `<break time="1s" />`. Hard words: IPA between slashes.

## Clone a voice

In the portal (Create Voice, Clone), with `voice.py clone --provider inworld`, or directly through `POST /voices/v1/voices:clone` (sample as base64, transcript optional). Samples of 3 to 30 seconds work, and 10 to 30 are best. Longer files are cut to 30 seconds. Use wav, mp3 or webm. Unusual accents need the professional clone.

## Sources

[Models](https://docs.inworld.ai/tts/tts-models), [Steering](https://docs.inworld.ai/tts/capabilities/steering), [Synthesize speech](https://docs.inworld.ai/api-reference/ttsAPI/texttospeech/synthesize-speech), [Instant cloning](https://docs.inworld.ai/tts/instant-voice-cloning), [Batch](https://docs.inworld.ai/tts/synthesize-speech-batch), [Prices](https://inworld.ai/pricing)
