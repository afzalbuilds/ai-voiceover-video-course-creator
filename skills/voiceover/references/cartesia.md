# Cartesia Sonic

Best for: natural reading without any directions, codes and numbers, real-time use, and a cheap entry to cloning ($5 plan).

Verified against the official docs on 2026-12-25.

| Question | Answer |
|---|---|
| API address | `https://api.cartesia.ai/tts/bytes` |
| Keys | Header `Authorization: Bearer ...` and a date header `Cartesia-Version: 2026-08-14`. Environment variable `CARTESIA_API_KEY` |
| Emotion control | One `emotion` word per request (English only, beta), speed and volume. The model also reads the mood from the text |
| Cloning | Instant with 10 to 60 seconds (Pro plan, $5 a month), professional with 30+ minutes (Startup plan, $49 a month) |
| Word times for captions | Yes, on `/tts/sse` and the WebSocket with `add_timestamps` |
| Commercial use | From the Pro plan on. Not on the free plan |
| Price | About 1 credit per character. Free 20,000 credits, Pro 100,000, Startup 1.25 million a month |

## With voice.py

```bash
python3 scripts/voice.py voices --provider cartesia --search teacher
python3 scripts/voice.py speak lesson/ --provider cartesia --voice YOUR_VOICE_ID
```

Settings: `speed`, `volume`. A free direction becomes the nearest of Cartesia's emotion words, with one request per mood.

## The request itself

```bash
curl -X POST https://api.cartesia.ai/tts/bytes \
  -H "Authorization: Bearer $CARTESIA_API_KEY" -H "Cartesia-Version: 2026-08-14" -H "Content-Type: application/json" \
  -d '{
    "model_id": "sonic-3.6",
    "transcript": "Hello everyone, and welcome back!",
    "voice": "YOUR_VOICE_ID",
    "language": "en",
    "output_format": {"container": "wav", "encoding": "pcm_s16le", "sample_rate": 44100},
    "generation_config": {"emotion": "excited", "speed": 1.0, "volume": 1.0}
  }' --output line.wav
```

`sonic-3.6` follows the newest stable version. A dated name such as `sonic-3.6-2026-08-27` never changes, which is useful in the middle of a course.

## Emotion and delivery

- Emotions with the best results: `neutral`, `calm`, `angry`, `content`, `sad`, `scared`. More are accepted, for example `excited`, `enthusiastic`, `curious`, `proud`, `confident`, `surprised`, `mysterious`, `sympathetic`, `skeptical`, `determined`.
- An emotion works only when it fits the words. A sad tag on happy words does nothing useful.
- Change the mood with a new request per passage. Cartesia calls changes in the middle of a request highly experimental.
- Pauses: punctuation first, then `<break time="1s"/>` (up to 30 seconds). Each break splits the text, so use few.
- Spelling out: `<spell>ABC123</spell>`.
- `speed` 0.6 to 1.5 and `volume` 0.5 to 2 are guidance, not exact values. Professional clones ignore both.
- **Capitals are not for stress here.** A word in capitals may be spelled out. `voice.py` turns them back to normal letters for this provider.

## Clone a voice

```bash
curl -X POST https://api.cartesia.ai/voices/clone \
  -H "Authorization: Bearer $CARTESIA_API_KEY" -H "Cartesia-Version: 2026-08-14" \
  -F "clip=@sample.wav" -F "name=My course voice" -F "language=en"
```

- 10 seconds are enough, up to 60 keep the accent better. The file may have 16 MB.
- The clone copies the mood of the clip. Record it in the mood of your lessons.
- One clone speaks one language. Other languages are added with "Add Voice Accents" (225 credits each).

## Sources

[Sonic 3.6](https://docs.cartesia.ai/build-with-cartesia/tts-models/latest), [Volume, speed and emotion](https://docs.cartesia.ai/build-with-cartesia/capability-guides/volume-speed-emotion), [SSML tags](https://docs.cartesia.ai/build-with-cartesia/capability-guides/ssml-tags), [Cloning](https://docs.cartesia.ai/build-with-cartesia/capability-guides/clone-voices), [API](https://docs.cartesia.ai/api-reference/tts/bytes), [Plans](https://cartesia.ai/pricing)
