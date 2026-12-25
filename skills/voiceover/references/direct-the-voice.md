# Directing an AI voice

A flat narration is rarely the fault of the voice. It is usually a script without directions, or with one direction for everything. This page is about what to write in the brackets of `script.md`, and what each service makes of it.

- [How it looks in the script](#how-it-looks-in-the-script)
- [The rules](#the-rules)
- [Directions by teaching moment](#directions-by-teaching-moment)
- [The curve of a lesson](#the-curve-of-a-lesson)
- [What each service receives](#what-each-service-receives)
- [Stress, pauses and sounds](#stress-pauses-and-sounds)
- [Pace](#pace)
- [When it still sounds wrong](#when-it-still-sounds-wrong)

## How it looks in the script

```markdown
## Your own server

[delighted, proud, high energy] And here it is: your *own* server, running on your own machine!

[patient, clear, encouraging] Type sudo apt update, and press enter. [short pause] Give it a moment.

[worried, tense, cautioning] But right now, *anybody* can read your messages. [softer, sharing a secret] And nobody would tell you.
```

One bracket holds until the next one, or until the paragraph ends. A direction may change in the middle of a paragraph. `voice.py` translates it for the chosen service, so the same script works with all of them.

## The rules

1. **Decide what the listener should feel, then write how that sounds.** "Interesting part" is no direction. "Intrigued, sharing a secret, softer" is.
2. **Be bolder than feels right.** Models tone directions down. "Friendly" changes almost nothing. "Very cheerful, big smile, high energy" arrives as friendly.
3. **Change it every one or two sentences,** wherever the content turns: question, answer, warning, joke, result. A voice that never changes is the clearest sign of a machine.
4. **Three parts are enough: feeling, energy, pace.** "Thrilled, big smile, fast." Keep it under about 60 letters. `voice.py lint` warns above 70.
5. **Say how it is spoken, never who speaks.** Age, gender, accent, names and "keep the same voice" make a cloned voice drift away from you.
6. **Commands, paths, port numbers and names are always calm.** Excitement makes them faster and less clear, and these are the words a viewer has to type.
7. **The words must fit the direction.** No model makes "Now we install the package" thrilling. Rewrite the sentence first: "One command, and the whole thing is yours."
8. **One stressed word in a sentence, at most two.** If everything is stressed, nothing is.

## Directions by teaching moment

Tried in real lessons. Copy them, then change them to your own taste.

| Moment | Direction |
|---|---|
| Greeting | `very cheerful, big smile, high energy` |
| Hook, a surprising fact | `intrigued, sharing a secret, softer` |
| What they will be able to do | `excited, building anticipation, lively pitch` |
| Explaining an idea | `friendly, clear, assured` |
| A picture or comparison from daily life | `playful, teasing, lively pitch` |
| Typing a command | `patient, clear, encouraging` |
| A click path through menus | `patient, clear, unhurried` |
| Asking a question | `curious, inviting` |
| Giving the answer | `delighted, bright` |
| The important sentence | `firm, assured, slower` |
| A number that matters | `impressed, emphatic, deliberate` |
| It works for the first time | `thrilled, triumphant, big smile` |
| Warning about a mistake | `worried, tense, cautioning` |
| Real danger: data loss, open door on the internet | `grave, urgent warning, slower` |
| Something went wrong on screen | `alarmed, then calm and practical` |
| Solution found | `relieved, reassuring, warm` |
| A dry fact that needs a wink | `unimpressed, dry, slower` |
| Suspense before a demo | `soft, almost whispering, mysterious` |
| Recap | `warm, proud, clear` |
| What comes next | `warm, building energy, inviting` |

## The curve of a lesson

| Part | Share of the time | Energy |
|---|---|---|
| Hook and promise | first 15 to 30 seconds | highest |
| Explanation | about a third | medium, with a comparison or a question every 30 to 40 seconds |
| Demonstration | about half | calm and clear, with a peak when it works |
| Recap and next step | last 20 to 30 seconds | warm, rising at the very end |

Research on 6.9 million viewing sessions of online courses found that people stay longer with teachers who speak fairly fast and with enthusiasm ([Guo and others, 2014](https://up.csail.mit.edu/other-pubs/las2014-pguo-engagement.pdf)). It measured watching and not learning, but nobody learns from a video they closed.

## What each service receives

From `[excited, building anticipation] This is *really* good. [sigh] [short pause]`:

| Service | Direction | Stress | Sounds and pauses |
|---|---|---|---|
| Gemini | field `style`, for each passage | `REALLY` | `<sigh>` `<short pause>` |
| ElevenLabs v3, v4 | `[excited, building anticipation]` | `REALLY` | `[sighs]` `[short pause]` |
| ElevenLabs v2, Flash | left out | as written | `<break time="0.4s" />` |
| Fish Audio | `[excited, building anticipation]` | `<emphasis>really</emphasis>` | `[sigh]` `[break]` |
| HeyGen | nearest tag of its list: `[excited]` | as written | `[sighs]` `[pause]` |
| Inworld TTS 2 | `[excited, building anticipation]`, then `[reset]` | `REALLY` | `[sigh]` `<break time="0.4s" />` |
| MiniMax | `emotion: "happy"`, one request for each mood | as written | `(sighs)` `<#0.4#>` |
| Cartesia | `emotion: "excited"`, one request for each mood | as written, capitals would be spelled out | `<break time="400ms"/>` |
| Azure HD | `<mstts:express-as style="excited">` | as written | `[sighing]` `<break/>` |
| Voxtral (OpenRouter) | `[emotion=excited]` | as written | `[pause]` |
| Grok (OpenRouter) | left out | `<emphasis>really</emphasis>` | `[sigh]` `[pause]` |
| Local servers, system voice | left out | as written | exact silence made by `voice.py` |

What a service cannot do is left out. It is never read aloud. `voice.py say "[excited] Hello" --provider X` lets you hear the difference in seconds.

## Stress, pauses and sounds

| Write | Effect | Use it for |
|---|---|---|
| `*word*` | stress | the one word that carries the sentence. Words with three letters or more work best |
| `[short pause]`, `[long pause]` | the voice pauses in its own way | after a question, before a result |
| `[pause 2]` | exactly two seconds of silence | time to look at the screen, to answer a quiz, to type |
| `[sigh]` `[laugh]` `[chuckle]` `[breath]` `[gasp]` `[clear throat]` | one sound | once in a lesson at most. More sounds acted |
| `...` | hesitation | "Let me think... no." |
| `?` and `!` | melody | real questions and real surprise |
| `{shown\|spoken}` | captions show the left side, the voice says the right side | `{nginx\|engine x}`, `{192.0.2.10\|the address of your server}`. See [pronunciation](pronunciation.md) |

## Pace

- A calm teaching pace is about 150 words a minute, which is 14 letters a second. `voice.py estimate` uses it.
- Do not speed up the whole voice to save time. Cut words instead. Viewers can choose 1.5x, but they cannot choose 0.8x without hearing it.
- Slow down for the sentence they should remember, and leave half a second of silence after it.
- Speak while the picture changes, not before it. `slides.py check` shows words that come long before their picture.

## When it still sounds wrong

| You hear | Try |
|---|---|
| The direction is spoken aloud | Shorter direction, or put it at the start of the passage. `voice.py speak` finds this and tries again |
| The same melody in every sentence | Different sentence lengths. Three sentences with ten words each always sound like a list |
| It ends as if something followed | A full stop and no colon at the end of a step. End a scene with a short sentence |
| Too much acting | Remove every second direction, and take "clear" into the others |
| No effect at all | The voice sample is flat. A clone repeats the energy of its recording: see [the sample](../../clone-voice/references/record-a-sample.md) |
| The voice changes between steps | Fewer words about the person, and keep model, voice and settings in `course.txt` |
| A word is swallowed | Single letters and very short words get lost. Write "the debug option" and not "minus d" |

More in [repairing a take](repair-a-take.md).

## Sources

[ElevenLabs: best practices](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices), [Google: speech generation](https://aistudio.google.com/docs/speech-generation), [Fish Audio: emotions](https://docs.fish.audio/developer-guide/core-features/emotions), [HeyGen: audio tags](https://developers.heygen.com/docs/voices/heygen-voice-audio-tags), [Inworld: steering](https://docs.inworld.ai/tts/capabilities/steering), and our own measurements while voicing more than 50 lessons.
