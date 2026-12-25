# MiniMax Speech

Best for: a fixed emotion per request, exact pauses, sentence and word times, and mixing voices. Its HD model is one of the most expensive.

Verified against the official docs on 2026-12-25.

| Question | Answer |
|---|---|
| API address | `https://api.minimax.io/v1/t2a_v2` |
| Key | Header `Authorization: Bearer ...`, environment variable `MINIMAX_API_KEY` |
| Emotion control | One `emotion` value per request, sounds in round brackets, exact pauses |
| Cloning | Yes, 10 seconds to 5 minutes of audio, $1.50 per voice when you first use it |
| Word times for captions | Yes, `subtitle_enable` with `subtitle_type: "word"` |
| Output | The sound comes as **hex text** inside JSON (or as a link for 24 hours). mp3, wav, flac, pcm, opus up to 44.1 kHz |

## Models

| Model | Price per 1M characters | Longest request |
|---|---|---|
| `speech-2.8-hd` | $100 | 10,000 characters, or 100,000 in the async API |
| `speech-2.8-turbo` | $60 | the same |

## With voice.py

```bash
python3 scripts/voice.py voices --provider minimax --search English
python3 scripts/voice.py speak lesson/ --provider minimax --voice English_expressive_narrator
```

Setting: `speed`. MiniMax knows only eight emotions, so a free direction becomes the nearest one, and a new request starts whenever the mood changes.

## The request itself

```bash
curl -X POST https://api.minimax.io/v1/t2a_v2 \
  -H "Authorization: Bearer $MINIMAX_API_KEY" -H "Content-Type: application/json" \
  -d '{
    "model": "speech-2.8-hd",
    "text": "Will you ever hear about it?<#1.2#>The answer is (chuckle) no.",
    "voice_setting": {"voice_id": "English_expressive_narrator", "speed": 1, "vol": 1, "pitch": 0, "emotion": "happy"},
    "audio_setting": {"format": "wav", "sample_rate": 44100, "channel": 1},
    "pronunciation_dict": {"tone": ["MQTT/M Q T T"]},
    "subtitle_enable": true, "subtitle_type": "word"
  }'
```

## Emotion and delivery

- `emotion`: `happy`, `sad`, `angry`, `fearful`, `disgusted`, `surprised`, `calm`, `fluent`. `whisper` works only on `speech-2.6`. Without it the model chooses from the text, and that is often the better choice.
- One request has one emotion. Send one request per mood and join the parts.
- Pauses: `<#1.5#>` for 1.5 seconds, between words that are spoken.
- Sounds: `(laughs)`, `(chuckle)`, `(sighs)`, `(breath)`, `(inhale)`, `(exhale)`, `(gasps)`, `(clear-throat)`, `(emm)`.
- `speed` 0.5 to 2, `pitch` -12 to 12, and `voice_modify` with `pitch`, `intensity` and `timbre` from -100 to 100.
- Hard words: IPA in round brackets, `live is pronounced (lɪv) as a verb`, or the dictionary.
- `timbre_weights` mixes up to 4 voices.

## Clone a voice

1. Upload the sample: `POST /v1/files/upload` with `purpose=voice_clone`. The answer holds `file_id`.
2. `POST /v1/voice_clone` with `file_id` and your own `voice_id` (8 to 256 characters, starts with a letter). `voice.py clone` does the first two steps.
3. Use that `voice_id` within 7 days. **An unused cloned voice is deleted after 7 days.**

An extra example of up to 8 seconds with its transcript (`clone_prompt`) makes the copy more stable.

## Traps

- Errors come with HTTP status 200. Check `base_resp.status_code`: only 0 is success.
- Decode `data.audio` from hex, not from base64.
- Texts over 3,000 characters should be streamed.

## Sources

[Text to speech](https://platform.minimax.io/docs/api-reference/speech-t2a-http), [Voice cloning](https://platform.minimax.io/docs/guides/speech-voice-clone), [Prices](https://platform.minimax.io/docs/guides/pricing)
