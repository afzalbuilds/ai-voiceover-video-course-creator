# HeyGen Voice

Best for: a quick, free instant clone, a long list of ready-made delivery tags, and people who also make avatar videos with HeyGen.

Verified against the official docs on 2026-12-25.

| Question | Answer |
|---|---|
| API address | `https://api.heygen.com/v3/models/audio/tts` |
| Key | Header `X-Api-Key`, environment variable `HEYGEN_API_KEY` |
| Emotion control | Tags in square brackets, and `expressiveness_boost` for the whole request |
| Cloning | Instant from about 1 minute of speech (free during the preview), professional from 20+ minutes (paid slot) |
| Word times for captions | Yes, per character with `"with_timestamps": true` |
| Price | On OpenRouter: `heygen-voice-1` $15 and `heygen-voice-1-turbo` $4 per 1M characters |
| Output | 44.1 kHz mono wav by default, or mp3 up to 192 kbps. The answer holds a link (`audio_url`), not the sound |

## With voice.py

```bash
python3 scripts/voice.py voices --provider heygen --search teacher
python3 scripts/voice.py speak lesson/ --provider heygen --voice YOUR_VOICE_ID --set expressiveness=0.8
```

A free direction such as `[excited, building anticipation]` becomes the nearest tag of HeyGen's own list, because other words in brackets are not performed.

## The request itself

```bash
curl -X POST https://api.heygen.com/v3/models/audio/tts \
  -H "X-Api-Key: $HEYGEN_API_KEY" -H "Content-Type: application/json" \
  -d '{
    "model": "heygen-voice-1",
    "voice_id": "YOUR_VOICE_ID",
    "text": "[excited] Hello everyone, and welcome back! [as if sharing a secret] Will you ever hear about it?",
    "language": "en",
    "with_timestamps": true
  }'
```

A request takes up to 10,000 characters. `heygen-voice-1-turbo-free` gives 3 free generations per workspace.

## Emotion and delivery

Use the tags exactly as HeyGen lists them, in lowercase English, also when the text is in another language. A phrase of your own is not a tag.

| Kind | Tags that suit teaching |
|---|---|
| Feeling | `[cheerful]` `[excited]` `[enthusiastic]` `[curious]` `[proud]` `[relieved]` `[worried]` `[surprised]` `[thoughtful]` `[hopeful]` `[playful]` `[serious]` `[calm]` `[warm]` `[confident]` |
| Manner | `[softly]` `[slowly]` `[quickly]` `[matter-of-fact]` `[encouraging]` `[reassuring]` `[enunciating clearly]` `[as if sharing a secret]` `[genuinely impressed]` `[speaking through a smile]` `[with a knowing smile]` |
| Sounds | `[laughs]` `[chuckles]` `[sighs]` `[gasps]` `[clears throat]` `[exhales]` |
| Pause | `[pause]` |

- A feeling lasts for up to about 230 characters, or until the next tag. Repeat it in long passages.
- `expressiveness_boost` goes from 0 to 1 and is already 1. Lower it for a flatter, closer copy. It has no effect when the text contains a tag other than `[pause]`.
- Professional clones do not perform tags. They take `speed` (0.75 to 1.25), `pitch_shift`, `pitch_variance` and `<break>` instead.

## Clone a voice

1. Send the recording in the request (base64, up to 16 MB), as a link, or as an uploaded asset.
2. `POST /v3/models/audio/voices` with `"mode": "instant"`, a name and the audio.
3. Ask `GET /v3/models/audio/voices/{voice_id}` until the status is `ACTIVE`, usually after seconds.

- One minute of clear speech is ideal. Only the first 3 minutes are used.
- `similarity`: `medium`, `high`, `extra_high` (default) or `max`. Higher copies more of the room too. For the closest copy HeyGen suggests `max` together with `expressiveness_boost` 0.5.
- `remove_background_noise` is on by default. It does not remove echo.
- An instant voice cannot be trained further. Make a new one.
- Instant voices also take `speed`, `pitch_shift` and `pitch_variance`, a `pronunciation_dictionary`, and `seed` for the same result again.

## Repair one passage

Each answer has an `X-Request-Id`. Send the IDs of the passages before and after as `previous_request_ids` and `next_request_ids`, and the new take fits between them. The IDs must be less than two hours old.

## Traps

- `audio_url` expires after about 7 days. Download the file at once.
- Through OpenRouter only `pcm` works, and `instructions` has no effect. Use tags.

## Sources

[HeyGen Voice](https://developers.heygen.com/docs/models/heygen-voice), [Text to speech](https://developers.heygen.com/docs/voices/heygen-voice-speech), [Audio tags](https://developers.heygen.com/docs/voices/heygen-voice-audio-tags), [Instant clone](https://developers.heygen.com/docs/voices/heygen-voice-instant-clone), [Professional clone](https://developers.heygen.com/docs/voices/professional-voice-clone)
