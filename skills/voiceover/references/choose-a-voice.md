# Which voice service?

Prices and limits from the official pages, read on 2026-12-25. They change: `voice.py estimate script.md --all` shows the price of your own script with every service.

## In one minute

| You want | Take |
|---|---|
| The best acting with the least work | [ElevenLabs](elevenlabs.md) `eleven_v4` |
| A whole course in your own voice for little money | [Google Gemini](gemini.md) `gemini-3.8-flash-tts`, ordered with `--batch` |
| One key and many voices to try | [OpenRouter](openrouter.md) |
| To direct single words, and free tests | [Fish Audio](fish-audio.md) `s3-pro` and `s3-pro-free` |
| A free instant clone from one minute of speech | [HeyGen](heygen.md) |
| Directions in your own words that stay until you change them | [Inworld](inworld.md) |
| Codes, numbers and names read correctly, no acting needed | [Cartesia](cartesia.md) |
| Exact pauses and mixed voices | [MiniMax](minimax.md) |
| A company account with Microsoft | [Azure](other-providers.md#microsoft-azure) |
| No cost, nothing leaves the computer | [Local models](local-models.md) |
| A timing draft in the next minute | `--provider system`, the voice of your computer |

Do not start on OpenAI: its speech models close on 6 January 2027 ([details](openai.md)).

## Side by side

| Service | 10 minutes of speech | Emotion | Your own voice from | Word times |
|---|---|---|---|---|
| ElevenLabs v4 | $0.69 | free `[tags]` in the text | 1 to 2 min (paid plan) | yes |
| ElevenLabs v4 Turbo | $0.34 | free `[tags]` in the text | the same | yes |
| Gemini 3.8 Flash TTS | $0.14, batch $0.07. From January 2027 $0.27 and $0.14 | free `style` for each passage | 10 to 30 s and a spoken consent | `voice.py` finds them |
| Fish S3 Pro | $0.13 | free `[tags]`, `<emphasis>` | 30 s | yes |
| Fish Drama 3 | $0.43 | the same, more acting | 30 s | yes |
| HeyGen Voice 1 | $0.13 through OpenRouter | fixed list of `[tags]` | 1 min | yes |
| Inworld TTS 2 | $0.17 | free `[directions]` | 10 to 30 s | yes |
| Azure HD | $0.19 | fixed style words | only after an application | `voice.py` finds them |
| Cartesia Sonic 3.6 | $0.43 on the $5 plan | one word for each request | 10 to 60 s | yes |
| MiniMax 2.8 HD | $0.86 | eight emotions | 10 s to 5 min | yes |
| Local | $0 | depends on the model | 3 to 30 s | `voice.py` finds them |

Ten minutes are about 8,600 letters at a calm teaching pace (14.3 letters a second). Languages with other scripts can cost more: Fish counts bytes, and an Arabic letter has two, a Chinese one three.

## Choose with your ears, not with this table

1. Take 60 to 90 seconds of your real script, with a joke, a command and a number in it.
2. Let two or three services speak it: `voice.py compare "text" --with gemini:Charon --with heygen:VOICE --with fish:VOICE`. The page hides the names, so that you judge the sound and not the brand.
3. Listen on a phone speaker and with headphones. The phone shows whether every word is clear, the headphones show the artefacts.
4. Ask one more person which one they would listen to for an hour.
5. Write the winner into `course.txt` and keep it for the whole course. A voice that changes between lessons is what students notice first.

## Before a big order

- Speak one complete lesson and have it approved before you order twenty.
- Set a limit: `--max-dollars` stops before it is passed (5 dollars when nothing is said).
- Finished pieces are kept in `takes/`. Only sentences that changed are paid again, so do not delete that folder.
- Free plans often forbid commercial use. A course you sell and a monetised video are commercial.
