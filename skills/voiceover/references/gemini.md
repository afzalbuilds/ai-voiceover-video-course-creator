# Google Gemini TTS

Best for: long courses on a small budget. It takes free-text directions for every sentence, clones your voice on a normal paid key, and has a batch mode at half price.

Verified against the official docs and with real requests on 2026-12-25. Also used to voice a complete online course of more than 50 lessons.

| Question | Answer |
|---|---|
| API address | `https://generativelanguage.googleapis.com/v1beta/interactions` (TTS needs `v1beta`, `v1` answers 404) |
| Key | Header `x-goog-api-key`, environment variable `GEMINI_API_KEY` |
| Emotion control | A free-text `style` for each passage, plus tags in angle brackets and CAPITALS |
| Cloning | Yes ("voice replication"), 10 to 30 seconds of audio and a spoken consent sentence. Paid tier needed |
| Word times for captions | Not from Google. `voice.py` finds them itself when whisper.cpp is installed |
| Commercial use | Yes. On the free tier your text is used to improve Google's products |
| Output | 24 kHz mono wav, raw pcm, mu-law, A-law. All audio carries a SynthID watermark you cannot hear |

## Models and prices

| Model | Use it for | Input per 1M tokens | Audio per 1M tokens | Until / from |
|---|---|---|---|---|
| `gemini-3.8-flash-tts` | Narration, acting, accents, 130+ languages | $0.50 | $9.00 | until 31 December 2026 |
| | | $1.00 | $18.00 | **from 1 January 2027** |
| `gemini-3.8-flash-lite-tts` | Simple reading, speed, 100+ languages | $0.50 | $6.00 | until 31 December 2026 |
| | | $1.00 | $12.00 | **from 1 January 2027** |

Batch and Flex cost half. Audio is 25 tokens per second, so 10 minutes of `gemini-3.8-flash-tts` cost about $0.14 in 2026 and $0.27 from January 2027. In batch it is half of that.

One request can return at most 16,384 audio tokens, about 11 minutes. Shorter pieces of 1 to 2 minutes are easier to repair.

## With voice.py

```bash
python3 scripts/voice.py voices --provider gemini
python3 scripts/voice.py speak lesson/ --provider gemini --voice Charon
python3 scripts/voice.py speak lesson/ --provider gemini --voice voice_YOUR_ID --batch
```

Directions from the script become a `style` for each passage, `*stress*` becomes CAPITALS, `[sigh]` and `[short pause]` become Google's own tags. There is nothing to set: loudness is made even afterwards.

## The request itself

One request can hold many passages, and each passage has its own style:

```bash
curl -X POST https://generativelanguage.googleapis.com/v1beta/interactions \
  -H "x-goog-api-key: $GEMINI_API_KEY" -H "Content-Type: application/json" \
  -d '{
    "model": "gemini-3.8-flash-tts",
    "input": [{"type": "user_input", "content": [
      {"type": "text", "text": "Hello everyone, and WELCOME back!",
       "annotations": [{"type": "speech_metadata", "style": "very cheerful, big smile, high energy"}]},
      {"type": "text", "text": "Will you EVER hear about it?",
       "annotations": [{"type": "speech_metadata", "style": "intrigued, sharing a secret, softer"}]}
    ]}],
    "response_format": {"type": "audio", "mime_type": "audio/l16", "sample_rate": 24000},
    "generation_config": {"speech_config": [{"voice": "Kore"}]}
  }'
```

The sound is base64 in `steps[].content[].data` where the step type is `model_output`. `usage` holds the tokens you pay for.

Voices: 30 studio voices (for teaching try `Charon`, `Rasalgethi` or `Iapetus` for clear and informative, `Sulafat` or `Achird` for warm and friendly), hundreds more from `GET /v1beta/voices`, or your own `voice_...` ID.

## Emotion and delivery

Gemini 3.8 reads `text` word for word. Directions written into the text ("Say cheerfully: ...") are spoken aloud. Split them like this:

| What | Where | Example |
|---|---|---|
| Feeling, pace, volume of a whole passage | `style` | `"excited, building anticipation, lively pitch"` |
| One sound at one point | tag inside `text` | `<short pause>`, `<long pause>`, `<breath>`, `<sigh>`, `<chuckle>`, `<laugh>`, `<gasp>`, `<throat-clearing>` |
| Stress on a word | CAPITALS in `text` | `This is a VERY important point!` |
| Hesitation | punctuation | `Let me think... <short pause> Alright.` |

What worked in a real course:

- **Change the style every one or two sentences.** One style for a whole lesson sounds flat, no matter how good the words are.
- **Be bold.** "Friendly" changes almost nothing. "Very cheerful, big smile, high energy" does. In our recordings the melody moved about as much as with ElevenLabs once the directions were bold (4.9 against 5.2 semitones). With timid directions it sounded read out.
- **Keep it short,** up to about 60 letters. Say *how* it is spoken, never who speaks. Age, gender, names and accents in `style` make the voice drift.
- Never write "keep the voice consistent". Google says such sentences increase the drift.
- Use a calm style ("patient, clear, encouraging") for commands, paths and numbers.
- Tags stay in English even when the text is in another language.

## Clone your voice

You need a paid project (Tier 1 or higher) and two real recordings of the same adult:

1. **Sample**: 10 to 30 seconds of natural speech, 24 kHz mono 16-bit wav.
2. **Consent**: the same person reads one fixed sentence from Google, word for word. `python3 scripts/voice.py consent` prints the valid one, `--language de` and others give it in that language.

```bash
python3 scripts/voice.py clone --provider gemini --sample sample.wav --consent consent.wav --name "My course voice" --i-have-consent
```

This calls `POST /v1beta/voices` with `"type": "replicated"` and returns `voice_...`.

- Record both clips in one session with the same microphone, distance and mood. "Voice mismatch" means they sounded like two people.
- Made-by-AI audio is refused, also when it is your own clone.
- The clone copies your energy. A tired sample gives a tired course. Smile, stand up, and read something you like.
- A stored voice is kept until one year after its last use. A project can hold 200.
- With `"store": false` Google keeps nothing and you get a `voicekey_...` that works for 7 days.

## Batch: half the price and no daily limit

A new paid project has a low daily request limit (10 a minute and 100 a day in our Tier 1 project; look at your own in AI Studio). When the day is used up, the answer is 429 and names the time to wait, once almost 11 hours for us. Count the lessons before you start, and make slides and recordings while you wait. Batch orders do not count against it. Google's target is an answer within 24 hours, so order in the evening and do not wait for it.

```bash
python3 scripts/voice.py speak lesson/ --provider gemini --batch
```

The batch address uses the older request form: `POST /v1beta/models/gemini-3.8-flash-tts:batchGenerateContent` with `contents[].parts[]`, where each part has `text` and `speechMetadata.style`. Requests inside one call can hold 20 MB. `voice.py` saves the name of the order at once. If it is stopped, run the same command again: it collects the result instead of paying twice.

## Traps

- **Noise at the end of a wav.** Google adds a C2PA chunk after the sound. Tools that cut 44 bytes and join the rest play it as a burst of noise. Read only the `data` chunk, or ask for `audio/l16`.
- **A direction is read aloud** now and then. `voice.py speak` listens to every take and tries again when words are wrong or added.
- **The SDKs moved to `v1`.** From version 3 on, pin `v1beta`, or TTS models are "not found".
- **Single letters disappear.** "minus d" was swallowed. Write "the debug option".

## Sources

[Speech generation](https://aistudio.google.com/docs/speech-generation), [Voice replication](https://aistudio.google.com/docs/voice-replication), [Voice design](https://aistudio.google.com/docs/voice-design), [Voice remixing](https://aistudio.google.com/docs/voice-remixing), [Prices](https://aistudio.google.com/docs/pricing), [Batch](https://aistudio.google.com/docs/batch-api), [Rate limits](https://aistudio.google.com/docs/rate-limits)
