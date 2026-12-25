# More cloud voices in short

One section per service: what it is good for, how to call it, how to direct emotion, how to clone. All facts come from the official pages, read on 2026-12-25. `voice.py` speaks to Microsoft Azure directly (`--provider azure`). Most of the others are also on [OpenRouter](openrouter.md), where `voice.py` can use them with one key.

| Service | Emotion control | Cloning | Price per 1M characters |
|---|---|---|---|
| [Mistral Voxtral](#mistral-voxtral) | 29 emotion tags, 5 pace tags | Yes, up to 30 seconds | $13 |
| [xAI Grok](#xai-grok) | Sounds and paired tags | Only in the USA without Illinois | $15 |
| [Microsoft Azure](#microsoft-azure) | Fixed style words | Only after approval | $15 neural, $22 HD |
| [Google Cloud](#google-cloud) | See [Gemini](gemini.md) | See [Gemini](gemini.md) | $30 for Chirp 3 HD |
| [Amazon Polly](#amazon-polly) | None for generative voices | Preview | $30 generative |
| [Speechify](#speechify) | None. Pauses, speed and pitch only | Yes, with a spoken consent phrase | $15 on OpenRouter |
| [Deepgram](#deepgram) | One dial from calm to animated | Not in the documentation we read | $45 Flux, $30 Aura-2 on OpenRouter |
| [Murf](#murf) | Named styles per voice | Yes, with a spoken consent statement | See their price page |
| [Rime](#rime) | Little | Enterprise only | See their price page |
| [Qwen Audio](#qwen-audio) | Free text and tags | Only the `next` model | $30 for 3.1 Plus on OpenRouter |

## Mistral Voxtral

`POST https://api.mistral.ai/v1/audio/speech`, Bearer key, model `voxtral-mini-tts-3-1` or `voxtral-mini-tts-3-0`. The sound comes back as base64 in `audio_data`.

- Tags before the text: `[emotion=excited]`, `[pace=slow]`, `[pause]`, `[pause=long]`. Emotions include `amused`, `calm`, `confident`, `curious`, `determined`, `excited`, `happy`, `playful`, `proud`, `reflective`, `surprised`, `tense`, `urgent`. A tag holds until the next one.
- **Keep tagged sentences short.** A tag before a long sentence can end the sound early, at a comma.
- `expressiveness` from 1.0 to 4.0. Higher is livelier but less like the voice.
- Clone with `ref_audio` (base64, up to 30 seconds) for one request, or save the voice with `POST /v1/audio/voices`.
- `watermarking: true` marks the sound as AI-made.
- [Speech generation](https://docs.mistral.ai/studio/audio/text-to-speech/generate-speech), [Emotion tags](https://docs.mistral.ai/studio/audio/text-to-speech/emotion-tags), [Voice cloning](https://docs.mistral.ai/studio/audio/text-to-speech/voice-cloning)

## xAI Grok

`POST https://api.grok.com/v1/tts`, Bearer key (`XAI_API_KEY`), body `text`, `voice_id`, `language`. Up to 60,000 characters in one request, the longest of all services here.

- Sounds: `[pause]` `[long-pause]` `[laugh]` `[chuckle]` `[giggle]` `[cry]` `[sigh]` `[breath]` `[inhale]` `[exhale]` `[tsk]` `[tongue-click]` `[lip-smack]` `[hum-tune]`.
- Paired tags: `<whisper>` `<soft>` `<loud>` `<slow>` `<fast>` `<emphasis>` `<higher-pitch>` `<lower-pitch>` `<build-intensity>` `<decrease-intensity>` `<singing>` `<sing-song>`.
- `replace` changes the spoken form of words: `{"nginx": "engine x"}`. `with_timestamps` gives the time of each character.
- Custom voices come from up to 120 seconds of speech and are offered only in the United States without Illinois.
- [Text to speech](https://docs.grok.com/developers/model-capabilities/audio/text-to-speech), [Custom voices](https://docs.grok.com/developers/model-capabilities/audio/custom-voices)

## Microsoft Azure

SSML through the Speech REST API or SDK. The name of the voice picks the model: `en-US-Ava:DragonHDV3Neural`, or `en-US-Harper:MAI-Voice-2.1` (preview, made for lectures and audiobooks).

- Style words: `<mstts:express-as style="excited">` or `[excited]` in the text for HD voices. The list has 45 or more words such as `amused`, `calm`, `cautious`, `confident`, `curious`, `encouraging`, `impressed`, `intrigued`, `reassuring`, `serious`, `surprised`. The effect follows the meaning of the text, and works on English.
- Neural voices $15, HD voices $22 per 1M characters. 0.5 million neural characters a month are free.
- Personal and custom voices need an application to Microsoft.
- With `voice.py`: `AZURE_SPEECH_REGION=eastus python3 scripts/voice.py speak lesson/ --provider azure --voice en-US-Ava`. Azure sends no word times, so `voice.py` finds them by listening.
- [HD voices](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/high-definition-voices), [MAI-Voice](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/mai-voices)

## Google Cloud

Chirp 3 HD voices cost $30 per 1M characters with 1 million free each month. **Instant custom voice takes no new customers any more.** Google sends new projects to voice replication with [Gemini](gemini.md), which is also cheaper.

- [Prices](https://cloud.google.com/text-to-speech/pricing), [Notice on custom voice](https://docs.cloud.google.com/text-to-speech/docs/chirp3-instant-custom-voice)

## Amazon Polly

`SynthesizeSpeech` with `Engine=generative`. 55 generative voices, no emotion tags. Amazon warns that a model update can change the sound of a voice slightly, so finish a course in one stretch. Cloning is in preview: making a voice is free, speech costs $30 per 1M characters.

- [Generative voices](https://docs.aws.amazon.com/polly/latest/dg/generative-voices.html), [Prices](https://aws.amazon.com/polly/pricing/)

## Speechify

`POST https://api.speechify.ai/v1/audio/speech`, model `simba-3.5` (48 languages), up to 2,000 characters.

- **Emotion styles no longer work.** `<speechify:style>` and `<emphasis>` are accepted and ignored. What works: `<break>`, `<prosody rate pitch volume>`, `<sub alias>`.
- Cloning asks the speaker to read a consent phrase that the API creates for that person. A good model for honest cloning.
- [Text to speech](https://docs.speechify.ai/build/text-to-speech-api), [Emotion styles](https://docs.speechify.ai/build/guides/text-to-speech/emotion-control), [Voice cloning](https://docs.speechify.ai/build/voice-cloning-quickstart)

## Deepgram

`POST https://api.deepgram.com/v2/speak?model=flux-haley-en`, header `Authorization: Token ...`, up to 2,000 characters. Made for phone and voice agents. `expressivity` goes from -2 (calm) to 2 (animated), is in beta, and adds reading errors at the ends of the range.

- [Flux batch](https://developers.deepgram.com/docs/flux-tts/batch), [Expressivity](https://developers.deepgram.com/docs/tts-expressivity)

## Murf

`POST https://api.murf.ai/v1/speech/generate`, header `api-key`, `modelVersion: "GEN3"`, up to 3,000 characters. Styles per voice (`style: "Promo"`), and `audioDuration` to fit a given length, which helps when a picture is already cut. The link to the sound lives for 72 hours. Instant clones (10 seconds to 2 minutes, with a consent recording) work only with the streaming model Falcon 2.1.

- [Synthesize](https://murf.ai/api/docs/text-to-speech/synthesize), [Instant cloning](https://murf.ai/api/docs/voices-styles/instant-voice-cloning)

## Rime

Voices trained on real phone talks, for voice agents. Cloning is for enterprise customers. Rarely the right choice for a course. [Documentation](https://docs.rime.ai/docs/introduction)

## Qwen Audio

On OpenRouter as `qwen/qwen-audio-3.1-tts-plus`: free style text in `instructions`, SSML and emotion tags. `qwen/qwen-audio-3.1-tts-next` also takes a voice sample. The open model Qwen3-TTS is on the [local page](local-models.md).

## Gone or closing

| Service | State on 2026-12-25 |
|---|---|
| OpenAI `tts-1`, `tts-1-hd`, `gpt-4o-mini-tts` | Close on 6 January 2027. See [OpenAI](openai.md) |
| Google Cloud instant custom voice | No new customers |
| Resemble | The documentation is now about deepfake detection. Its open model Chatterbox lives on, see the [local page](local-models.md) |
| Hume | No text-to-speech pages in the documentation any more |
