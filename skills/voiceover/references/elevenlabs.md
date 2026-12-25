# ElevenLabs

Best for: the most natural emotional delivery with your own cloned voice, long lessons in one request, and people who want a web app as well as an API.

Verified against the official docs on 2026-12-25. Prices and limits change, so check the linked pages before a big order.

| Question | Answer |
|---|---|
| API address | `https://api.elevenlabs.io` (also US, EU, India and Singapore addresses) |
| Key | Header `xi-api-key`, environment variable `ELEVENLABS_API_KEY` |
| Emotion control | Audio tags in square brackets inside the text, plus punctuation and CAPITALS |
| Cloning | Instant (1 to 2 minutes of audio, Starter plan and up), Professional (30 minutes to 3 hours, Creator plan and up) |
| Word times for captions | Yes, per character, from the `/with-timestamps` address |
| Commercial use | Paid plans only |
| Output | mp3, wav, pcm, opus. 192 kbps mp3 needs Creator, 44.1 kHz wav or pcm needs Pro |

## Models

| Model | Use it for | Languages | Longest request | API price per 1,000 characters |
|---|---|---|---|---|
| `eleven_v4` | Narration, courses, audiobooks. The default choice | 90+ | 100,000 characters (about 100 minutes) | $0.08 |
| `eleven_v4_turbo` | Live agents, cheaper drafts with v4 expression | 90+ | see the models page | $0.04 |
| `eleven_v3` | Dramatic delivery, older projects | 70+ | 5,000 characters | $0.08 |
| `eleven_multilingual_v2` | Steady long narration, SSML pauses | 29 | 10,000 characters | $0.08 |
| `eleven_flash_v2_5` | Cheapest and fastest | 32 | 40,000 characters | $0.04 |

If `model_id` is missing, the API still uses `eleven_multilingual_v2`. Always send the model you want.

A 10-minute lesson is about 8,500 to 9,000 characters, so about $0.70 on `eleven_v4`.

## With voice.py

```bash
python3 scripts/voice.py voices --provider elevenlabs --search "teacher"
python3 scripts/voice.py speak lesson/ --provider elevenlabs --voice YOUR_VOICE_ID --set stability=0.4 --set similarity=0.8
```

Settings for `--set` or `course.txt`: `stability`, `similarity`, `clone_strength`, `seed`, `output_format` (for example `mp3_44100_192`), and for v2 and Flash also `speed` and `exaggeration` (the API calls it `style`). Directions from the script become `[tags]`, `*stress*` becomes CAPITALS, and the text before and after each piece is sent along so that the melody fits.

## The request itself

```bash
curl -X POST "https://api.elevenlabs.io/v1/text-to-speech/$VOICE_ID?output_format=mp3_44100_128" \
  -H "xi-api-key: $ELEVENLABS_API_KEY" -H "Content-Type: application/json" \
  -d '{
    "text": "[cheerful] Hello everyone, and WELCOME back! [curious] Will you ever hear about it?",
    "model_id": "eleven_v4",
    "voice_settings": {"stability": 0.4, "similarity_boost": 0.8}
  }' --output line.mp3
```

Fields that matter for narration:

| Field | What it does |
|---|---|
| `voice_settings.stability` | 0 to 1, default 0.5. Lower is more expressive and less predictable. Higher is steadier and can become flat |
| `voice_settings.similarity_boost` | 0 to 1, default 0.75. How closely the output follows the reference voice |
| `voice_settings.style`, `speed` | Work on v2 and Flash models. **v4 ignores them.** Speed range is 0.7 to 1.2 |
| `voice_settings.clone_strength` | Only for professional clones on v4. Start at 0, try 0.5 for unusual accents |
| `previous_text`, `next_text` | The text around this request, so a lesson cut into pieces keeps its flow |
| `previous_request_ids`, `next_request_ids` | The same idea with up to 3 earlier results. Best for repairing one passage in the middle |
| `seed` | Repeats a result as closely as possible, without a guarantee |
| `language_code` | Forces a language. Not for `eleven_multilingual_v2` |
| `apply_text_normalization` | `auto`, `on` or `off`: whether numbers and dates are written out for you |
| `pronunciation_dictionary_locators` | Up to 3 dictionaries |
| `audio_effects` | Room, distance, background noise and pan, at no extra cost |

## Emotion and delivery

v3 and v4 do not support SSML. Direct them with these tools:

1. **Audio tags** in square brackets, placed right before the words they change:
   - Feelings: `[excited]`, `[curious]`, `[thoughtful]`, `[surprised]`, `[sarcastic]`, `[warm]`, `[reassuring]`, `[annoyed]`
   - Manner: `[whispers]`, `[whispering]`, `[shouting]`, `[measured]`, `[quick, light, playful pace]`, `[low, gravelly voice]`
   - Sounds a person makes: `[laughs]`, `[chuckles]`, `[sighs]`, `[exhales]`, `[clears throat]`
   - Pauses: `[short pause]`, `[long pause]`, `[pauses]`
2. **CAPITALS** for stress, **ellipses** for a pause with weight, normal punctuation for rhythm.
3. **IPA between slashes** for a hard word on v4: `The term "/ˌbaɪoʊˈkemɪstri/" means...`

What helps in practice:

- Describe the *voice*, not a scene. The model can also make sound effects, so `[low, gravelly voice]` is safer than a word that could be a noise.
- A tag works best when the reference voice already sounds like that. A calm clone will not become a hyped one because of a tag.
- Lower `stability` a little (0.3 to 0.45) when tags have no effect. Raise it when takes differ too much.
- One tag per sentence is plenty for teaching. Too many tags sound acted.

On `eleven_multilingual_v2` and Flash, use `<break time="1.5s" />` (up to 3 seconds) for pauses. Tags in brackets are read aloud there.

## Clone a voice

| | Instant | Professional |
|---|---|---|
| Audio | 1 to 2 minutes. More than 3 minutes can make it worse | At least 30 minutes, better 1 to 3 hours. v4 is already very good from about 20 minutes |
| Time | Seconds | Usually 3 to 6 hours of training |
| Plan | Starter and up | Creator and up |
| Whose voice | One you have the right and consent to use | Only your own. The owner reads a check text aloud |

```bash
curl -X POST https://api.elevenlabs.io/v1/voices/add \
  -H "xi-api-key: $ELEVENLABS_API_KEY" \
  -F "name=My course voice" -F "files=@sample.mp3" -F "remove_background_noise=false"
# answer: {"voice_id": "...", "requires_verification": false}
```

Recording advice from ElevenLabs:

- One speaker, one speaking style, no music, no echo. v4 copies the room, the hiss and the mouth clicks too.
- Loudness between -23 and -18 LUFS, true peak -3 dBTP. MP3 at 192 kbps is recommended.
- Speak the way you want the lessons to sound. The clone repeats your energy, or your lack of it.
- Record in the language you will use most.
- `remove_background_noise` makes a clean recording worse. Use it only when there is noise.

v4 speaks a foreign language like a native, so your accent is not carried into another language. A professional clone with a higher clone strength keeps more of it.

A professional clone through the API: `voices.pvc.create`, `voices.pvc.samples.create`, `voices.pvc.verification.captcha.get` and `.verify`, then `voices.pvc.train` with the model you want. The voice cannot be downloaded, so keep the original recordings.

## Captions

`POST /v1/text-to-speech/{voice_id}/with-timestamps` returns JSON with `audio_base64`, `alignment` and `normalized_alignment`: a start and end time for every character. `voice.py` turns this into word times. The times belong to the text you sent, so they need no speech recognition.

## Limits

- Requests at the same time: Free 2, Starter 3, Creator 5, Pro 10, Scale 15 (twice as many for Flash). Extra requests wait in a queue, which costs a little time and is no error.
- The voice library is not available through the API on the free plan.
- Up to two free regenerations of the same text, but only with exactly the same text, voice and settings. The page does not say whether calls through the API count, so look at your usage page once before you rely on it.

## Traps

- `style` and `speed` do nothing on v4. Change the words, the punctuation or the tag.
- A clone made for v3 sounds different on v4. Compare both on your own text before you switch a running course.
- Capital letters inside tags, file names or commands can be spelled out. Keep capitals for words you want stressed.
- Professional clones must be trained per model. "No model found for this voice" means the training for that model is not finished.

## Sources

[Models](https://elevenlabs.io/docs/overview/models), [Eleven v4](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/eleven-v4), [Best practices](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices), [Create speech](https://elevenlabs.io/docs/api-reference/text-to-speech/convert), [Create speech with timing](https://elevenlabs.io/docs/api-reference/text-to-speech/convert-with-timestamps), [Instant cloning](https://elevenlabs.io/docs/eleven-creative/voices/voice-cloning/instant-voice-cloning), [Professional cloning](https://elevenlabs.io/docs/eleven-creative/voices/voice-cloning/professional-voice-cloning), [API prices](https://elevenlabs.io/pricing/api)
