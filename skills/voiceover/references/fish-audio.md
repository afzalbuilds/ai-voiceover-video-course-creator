# Fish Audio

Best for: directing single words, free testing with the same model, and cheap cloning with a short sample.

Verified against the official docs on 2026-12-25.

| Question | Answer |
|---|---|
| API address | `https://api.fish.audio/v1/tts` |
| Key | Header `Authorization: Bearer ...`, environment variable `FISH_API_KEY` |
| Emotion control | Free directions in square brackets, plus paired tags around single words |
| Cloning | Yes. About 30 seconds of clean speech, stored voice or sent with each request |
| Word times for captions | Yes, `POST /v1/tts/stream/with-timestamp` (events) |
| Commercial use | The paid API, within the terms and the rights in the voice |
| Output | mp3 (up to 192 kbps), wav, pcm (up to 44.1 kHz), opus 48 kHz. Always mono |

## Models

| Model (sent as a **header**, not in the body) | Use it for | Price per 1M bytes of text |
|---|---|---|
| `s3-pro` (default) | Steady narration, numbers, names. 68 languages | $15 |
| `s3-pro-free` | The same model for tests, with fair-use limits | $0 |
| `drama-3` | Acting: storytelling, trailers, characters | $50 (the $10 launch price ended on 14 December 2026) |

Bytes are not letters: Cyrillic and Arabic letters count twice, Chinese, Japanese and Korean ones three times. `s1` closes on 31 December 2026.

A 10-minute lesson in English costs about $0.14 on `s3-pro` and $0.45 on `drama-3`.

## With voice.py

```bash
python3 scripts/voice.py voices --provider fish --search teacher
python3 scripts/voice.py speak lesson/ --provider fish --model s3-pro --voice YOUR_VOICE_ID --set temperature=0.7
```

Settings: `temperature`, `speed`. Directions become `[tags]`, `*stress*` becomes `<emphasis>`. Unknown model names are refused, because Fish would bill them as `s3-pro`.

## The request itself

```bash
curl --fail -X POST https://api.fish.audio/v1/tts \
  -H "Authorization: Bearer $FISH_API_KEY" -H "Content-Type: application/json" -H "model: s3-pro" \
  -d '{
    "text": "[excited, big smile] Hello everyone, and welcome back! This is <emphasis>really</emphasis> important.",
    "reference_id": "YOUR_VOICE_ID",
    "format": "wav", "latency": "normal"
  }' --output line.wav
```

- `latency: "normal"` gives the best quality. The default is `balanced`.
- `temperature` (default 0.7): higher is more varied, lower is steadier.
- `prosody.speed` and `prosody.volume` change pace and loudness.
- `normalize` writes out numbers, dates and units in 11 languages. It is on by default.

## Emotion and delivery

```text
[whispers sweetly] Don't tell anyone. [laughing nervously] I mean it.
I'm fine. Really. <whisper>Go on without me.</whisper>
```

- **Square brackets**: any direction in your own words, before the text it applies to. Emotions such as `[happy]`, `[curious]`, `[confident]`, `[worried]`, manners such as `[in a hurry tone]`, `[soft tone]`, sounds such as `[laugh]`, `[sigh]`, `[shaky breath]`.
- **Paired tags** change only the words inside: `<whisper>`, `<emphasis>`, `<soft>`, `<fast>`, `<slow>`, `<stress>`, `<forceful>`.
- **Pronunciation**: `<|phoneme_start|>EH1 N JH AH0 N IH0 R<|phoneme_end|>` (CMU Arpabet for English).
- **Two or more speakers** in one request: a list of voice IDs in `reference_id` and `<|speaker:0|>`, `<|speaker:1|>` in the text.

## Clone a voice

```bash
curl -X POST https://api.fish.audio/model -H "Authorization: Bearer $FISH_API_KEY" \
  -F type=tts -F title="My course voice" -F visibility=private -F train_mode=fast \
  -F voices=@sample.wav --form-string "texts=The exact words of the sample."
# the answer holds "_id": use it as reference_id
```

- Record about 30 seconds: one speaker, steady volume, one mood, short pauses, quiet room.
- Up to 20 clips with their transcripts are allowed. Transcripts improve the pronunciation.
- For several moods, record the same text in each mood and make one voice per mood.
- Sending the sample with each request (`references`) needs MessagePack instead of JSON.
- A professional clone needs at least 10 minutes and exists only in the web app.

## Traps

- **A misspelled model name is not an error.** The request runs on `s3-pro` and is billed as `s3-pro`. This matters most for `s3-pro-free`.
- S3 Pro removes Markdown (links, bold, headings, lists) before it reads the text.
- `[text](/path)` is taken as a direction, so its words are not spoken.

## Sources

[S3 Pro](https://docs.fish.audio/developer-guide/models-pricing/models/s3-pro), [Drama 3](https://docs.fish.audio/features/text-to-speech/drama-3), [Emotions](https://docs.fish.audio/developer-guide/core-features/emotions), [Voice cloning](https://docs.fish.audio/features/voice-cloning), [Prices and limits](https://docs.fish.audio/developer-guide/models-pricing/pricing-and-rate-limits), [API](https://docs.fish.audio/api-reference/endpoint/openapi-v1/text-to-speech)
