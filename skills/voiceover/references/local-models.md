# Free voices on your own computer

Best for: no cost per lesson, private text, unlimited retakes. The price is setup time, a strong computer and less control over emotion.

Licences and facts from the model pages, read on 2026-12-25.

## Which model

| Model | Licence | Clone | Emotion | Notes |
|---|---|---|---|---|
| **VoxCPM2** | Apache-2.0 | Yes, with style control | Free text in round brackets at the start: `(slightly faster, cheerful tone)Hello.` | 48 kHz sound, 30 languages, about 8 GB of memory |
| **Qwen3-TTS 1.7B** | Apache-2.0 (code) | Yes, from 3 seconds plus transcript (Base model) | `instruct` text on the CustomVoice and VoiceDesign models, not on the clone model | 24 kHz, 10 languages |
| **MOSS-TTS** | Apache-2.0 | Yes, with a sample | No emotion tags. Exact pauses with `[pause 3.2s]` | 31 languages |
| **Chatterbox** | MIT | Yes, the example uses 10 seconds | `exaggeration` and `cfg_weight`, both 0.5 at first. For lively speech about 0.7 and 0.3 | 23 languages. Every file carries an inaudible watermark. **No longer maintained since August 2026** |
| **Chatterbox Turbo** | MIT | Yes | Sounds: `[laugh]` `[chuckle]` `[cough]` | English only, small and fast. Same remark |
| **Kokoro 82M** | Apache-2.0 | No | None, but good natural reading | Tiny, 8 languages and 54 voices. Runs without a graphics card. Good for drafts |

### Read the terms first

| Model | Why |
|---|---|
| Piper | The program moved to a GPL-3.0 version (`piper1-gpl`), the old MIT repository is closed. Each voice has a licence of its own |
| CosyVoice | The code is Apache-2.0, but the page says its content is for academic purposes only |
| VibeVoice | MIT, but Microsoft calls it a research model and does not recommend commercial use |
| IndexTTS-2 | Its own licence |

### Not for paid courses

The licence of these models forbids or limits commercial use. A monetised video or a paid course is commercial use.

| Model | Licence of the weights |
|---|---|
| F5-TTS | CC-BY-NC, although its code is MIT |
| OmniVoice (the default in some voice apps) | CC-BY-NC, although its code is Apache-2.0 |
| XTTS v2 | Coqui Public Model Licence, non-commercial |
| Fish S2 Pro, S1 mini | Research licence, CC-BY-NC-SA |
| Voxtral 4B TTS | CC-BY-NC 4.0. The paid API is allowed |

**The licence of the code is not the licence of the voice.** Look at the model page and not only at the GitHub page.

## The easy way: a local server that speaks the OpenAI format

`voice.py` can talk to any of them:

```bash
docker run -p 8880:8880 ghcr.io/remsky/kokoro-fastapi-cpu:latest
```

```bash
python3 scripts/voice.py speak lesson/ --provider openai-compatible --base-url http://localhost:8880/v1 --model kokoro --voice af_heart
```

`base_url = http://localhost:8880/v1` in `course.txt` saves the typing, for a server on this computer or in the same house. An address on the internet has to come from you, with `--base-url` or in the variable `TTS_BASE_URL`. A lesson that you got from somebody else can then not send your text and your key to a stranger. A key, if the server wants one, goes into `TTS_API_KEY` and never into the address.

On a Mac with an Apple chip, [mlx-audio](https://github.com/Blaizzy/mlx-audio) runs Qwen3-TTS, VoxCPM2, Kokoro, Chatterbox and many more, and has such a server too (`pip install -U mlx-audio`).

For a timing draft you need no model at all: `--provider system` uses the voice that is built into macOS, Windows or Linux (`espeak-ng`). It costs nothing and is good enough to build the slides against. Before you publish it, read the licence of your system: it may allow these voices for private use only.

**Only one model at a time on a small graphics card.** Two programs that each loaded a voice model on a card with 4 GB did not end with an error message: the driver hung, and the computer had to be restarted, because the same card drives the screen. Let the programs wait for each other, and do not render on the card at the same time. If the driver reports an error, stop and do not try again.

## Clone with VoxCPM2 (Python)

```python
from voxcpm import VoxCPM
import soundfile as sf

model = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False)
wav = model.generate(
    text="(cheerful, clear, like a friendly teacher)Hello everyone, and welcome back!",
    reference_wav_path="sample.wav",
    cfg_value=2.0, inference_timesteps=10,
)
sf.write("line.wav", wav, model.tts_model.sample_rate)
```

For the closest copy, give the same clip as `prompt_wav_path` with its transcript in `prompt_text`. The style text then has less effect.

A finished file from any program becomes the narration of a lesson with `voice.py use script.md recording.wav`. It finds the steps and the word times by listening.

## What we learned from 44 lessons with a local model

- **A short sentence alone sounds rushed.** Group it with its neighbours until the passage has at least 8 or 9 words.
- **Long passages drift.** Stay under about 165 to 230 letters per passage, then join the parts.
- **Local models drop or change words more often** than the paid ones. `voice.py speak` compares every take with the script and tries up to three times.
- **The style text can be spoken aloud.** The same check finds it.
- Do not render video at the same time on a computer with shared memory. The voice model gets stopped.
- The voice of a sample recorded with a cold stays ill in every lesson.

## Sources

[VoxCPM2](https://huggingface.co/openbmb/VoxCPM2), [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS), [MOSS-TTS](https://github.com/OpenMOSS/MOSS-TTS), [Chatterbox](https://github.com/resemble-ai/chatterbox), [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), [Kokoro-FastAPI](https://github.com/remsky/Kokoro-FastAPI), [Piper](https://github.com/OHF-Voice/piper1-gpl), [CosyVoice](https://github.com/FunAudioLLM/CosyVoice), [OmniVoice](https://huggingface.co/k2-fsa/OmniVoice), [F5-TTS](https://github.com/SWivid/F5-TTS), [VibeVoice](https://huggingface.co/microsoft/VibeVoice-1.5B), [mlx-audio](https://github.com/Blaizzy/mlx-audio)
