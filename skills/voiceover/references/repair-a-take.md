# Repairing a take

`voice.py speak` listens to every piece, compares it with the script and tries again when words are missing, added or changed. What is left is listed at the end and in `build/narration.json` under `problems`.

## First, listen

```bash
python3 scripts/voice.py review lesson/
```

This makes a page with every step, all its takes, the text, and what the recogniser heard. Read along while you listen. Mark a step only when a viewer would notice it.

## Then repair the step, not the lesson

| Problem | Command |
|---|---|
| Good text, bad luck | `voice.py redo lesson/ 2.3` makes one more take of step 3 in scene 2 |
| An earlier take was better | `voice.py pick lesson/ 2.3 1` |
| The mood changes inside the step and one part is wrong | `voice.py pick lesson/ 2.3 1 --part 2` |
| The words are the problem | Change the sentence in `script.md` and run `speak` again. Only changed pieces are paid |
| A word is said wrong everywhere | Add it to `pronunciation.txt`, run `speak` again |
| Always wrong with this service | Record that one sentence yourself and put the lesson together with `voice.py use`, or rewrite it |

Two tries are normal. After the third one, change the text: the model has a reason to stumble.

## What the word check reports

| Message | Meaning |
|---|---|
| `missing "word"` | swallowed, often a single letter or the last word before a long pause |
| `added "word"` | a direction was read aloud, or the model repeated itself |
| `"word" became "other"` | wrong pronunciation, or the recogniser does not know the word. Listen before you repeat it |
| `slow (8 letters a second, usual is 15)`, or `fast` | far too long or too short for its text: silence, a stretched word, or a missing part |
| `distorted` | the sound is louder than the file can hold |
| `cut off at the end` | the last word is missing and the sound stops suddenly |
| `no recording` | the service refused this piece. Run the same command again: only what is missing is ordered |
| `not in the recording` | only after `voice.py use`: you skipped this sentence |

Words with a special pronunciation are no false alarms: when the script says `{nginx|engine x}`, both forms count as right.

The recogniser runs on your computer (whisper.cpp, faster-whisper or OpenAI's whisper, whatever is installed). `voice.py doctor` shows which one is used. Without one, `speak` still works, but nobody checks the words and the captions are timed by estimate.

## Sound problems

| You hear | Cause | Do |
|---|---|---|
| Half a word at the start or end of a piece, in files that you cut yourself | cut at the word times of a recogniser. They are not exact enough: in our first try 411 of 902 cuts went through a word | look for the quietest place between the two words, and cut there. Keep the whole take, then you can cut again without paying |
| Click between two pieces | a hard cut | `voice.py` fades each piece by 10 milliseconds. If you joined the files elsewhere, do the same |
| Absolute silence between sentences | digital zero sounds like a broken connection | a quiet room tone is laid under the pauses |
| Sharp S sounds | typical for some clones | record the sample a hand width off to the side of the microphone, not straight into it |
| Room, hiss or hum in every lesson | the clone copied it from the sample | a new sample from a quieter, softer room. Noise removal leaves marks that are cloned too |
| Burst of noise at the end of a Gemini file made by your own script | extra data after the sound in the wav file | read only the `data` chunk, or ask for raw audio |
| Louder and quieter steps | takes from different days | every piece is brought to the same speech level, the whole lesson to -16 LUFS |

## Costs

Takes are never deleted, and unchanged pieces are never ordered twice. To see what a run would cost before it starts, use `voice.py estimate`. To be sure, set `--max-dollars`.
