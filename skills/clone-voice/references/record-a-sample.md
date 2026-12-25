# A sample that makes a good clone

A clone copies everything it hears: your voice, and also the room, the hum, the breath, the pace and the mood. So the sample decides more than the service does.

## How long

| Service | Instant clone | Better clone |
|---|---|---|
| Gemini | 10 to 30 seconds, and a consent sentence | |
| Inworld | 10 to 30 seconds | professional, from more recordings |
| Fish Audio | about 30 seconds | professional from 10 minutes, web app only |
| Cartesia | 10 to 60 seconds | from 30 minutes |
| HeyGen | about 1 minute | from 20 minutes |
| ElevenLabs | 1 to 2 minutes | 30 minutes to 3 hours |
| MiniMax | 10 seconds to 5 minutes | |
| Local models | 3 to 30 seconds, most want the exact words too | |

More than that does not make an instant clone better, it makes it average. Take the best 30 seconds instead of the first 30.

## The rules

1. **Speak as you want the lessons to sound.** Stand up, smile, talk to one person. A tired sample gives a tired course, and no `[excited]` in the script repairs that.
2. **Same place and microphone as always,** a quiet room with soft things in it. See [recording yourself](../../voiceover/references/record-yourself.md) for the room.
3. **Only you.** No music, no second voice, no echo, no typing.
4. **No noise removal, no effects.** The clone learns their traces and has them in every sentence. Record in a better room instead.
5. **Speak naturally, not read out.** Read the text twice, then say it. Small pauses are good, "uhm" is not: it comes back.
6. **WAV, 44,100 or 48,000 Hz, one channel.** The loudest words between -12 and -6 dB.
7. **The language of your lessons.** Most clones sound most like you in the language of the sample.

## Text to read

Written so that a half minute holds a greeting, a question, a number and a smile. Use your own words if they feel better.

**About 30 seconds**

> Hi, and welcome back! Today I want to show you something small that saves me an hour every week. Have you ever searched for a file, and you knew it was there, but you could not find it? Me too. So let's fix that, step by step. It takes three commands, maybe two minutes, and when it works for the first time, you will smile. Ready? Good. Open your terminal, and we begin.

**45 seconds more, for services that want a minute or two**

> Slowly now, because this part matters. The first command lists all files. The second one sorts them, and the third one keeps only the ten largest. Nothing is deleted and nothing is changed, so you cannot break anything. But please, read the warning before you press enter. I did not, once, and I lost a whole weekend. And look at that! Forty-two gigabytes, and most of it is one old video that nobody has opened for years. So, what did we learn? Big problems are often small problems that nobody looked at. Try it on your own computer, tell me what you found, and I will see you in the next lesson.

For a professional clone, record real lessons in this mood, 30 minutes or more on one day. Different days sound like different people.

## Check it

```bash
python3 ../voiceover/scripts/voice.py sample recording.wav -o sample.wav --seconds 30
```

It measures length, noise, distortion, level and pauses, says what to repeat, cuts the sample in a pause and brings it to a good level. With a recogniser installed it prints the words, which several services want as a transcript.

From an old video, name the place where you speak alone and well: `sample lesson.mp4 --from 2:10 --seconds 30 -o sample.wav`. Finished videos often have music or compression, so a fresh recording is better.

## If the clone does not sound like you

| You hear | Reason | Do |
|---|---|---|
| Flat, bored | the sample was read, not told | record it again, with a person in the room to talk to |
| Echo, hum, hiss in every sentence | it was in the sample | another room, no noise removal |
| Somebody similar, but not you | too short, or an unusual accent | a longer sample, a professional clone, or another service |
| Too fast, breathless | the sample was hurried | leave pauses between the sentences |
| Good in one lesson, strange in the next | directions like "old man" or an accent | say how it is spoken, never who speaks |
| Fine for a sentence, tiring for ten minutes | one mood in the sample | the longer text with several moods, or a second clone for lively parts |
