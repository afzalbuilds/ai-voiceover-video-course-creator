# Words for the ear

Contents: [sentences](#sentences) · [numbers and names](#numbers-and-names) · [code and commands](#code-and-commands) · [what the eye gets and what the ear gets](#what-the-eye-gets-and-what-the-ear-gets) · [words that age](#words-that-age) · [before and after](#before-and-after)

A reader can stop, go back and skip. A listener cannot. Everything below follows from that.

## Sentences

- **One thought in each sentence.** If you need a comma and a "which", make two sentences.
- **Up to 20 words.** Mix them: a long one, then a short one. Three long ones in a row sound like a manual.
- **The important word at the end.** The voice falls there, and a pause follows. "The file is gone" works better than "Gone is what the file is".
- **"You" and "we".** Studies on teaching videos prefer a conversational tone to a formal one. Contractions are fine: "that's", "don't". One exception: where the sentence turns into its opposite without the "not", write "do not" and "cannot". In our course the AI voice blurred "can't" and "never" in some sentences, and the meaning was gone.
- **Do, not "it can be done".** "Open the file", not "The file can be opened".
- **Say the noun again.** "It" and "this" are clear on paper. By ear, after two sentences, nobody knows what "it" is.
- **Signals.** "There are two ways. The first ..." The listener now knows how much is coming.
- **No announcing.** "Now I want to show you how we can create a file" says less than "Let's create a file".
- **Leave out the words that only fill:** basically, actually, simply, just, obviously. "Simply" is also unkind. For somebody who is stuck it is not simple.
- **A term gets one plain sentence the first time:** "a broker, that is the post office for messages". Then always the same word for the same thing. Synonyms are for essays.

## Numbers and names

- Round where you can: "about four thousand". Put the exact number on the slide.
- Say numbers the way people say them: `{1883|eighteen eighty-three}`, `{3.1.1|three point one point one}`, `{10.0.0.5|ten dot zero dot zero dot five}`. `lint` finds them.
- One number for each sentence. Three numbers in a row belong into a table.
- Compare with something that people know: "that is one page of text", "that is a whole film". And check that it is true.
- Abbreviations: the full name once, then the short one. How it is spoken goes into `pronunciation.txt`: SQL is "sequel" for one half of the world and "S Q L" for the other. Decide once.

## Code and commands

Nobody can follow code by ear. The voice says **what it does and why**, the picture shows **how it is written**.

| Not this | But this |
|---|---|
| "d f space minus h" | "Type d f with the human option." The command is in the picture |
| "for i in range open bracket ten close bracket colon" | "We do this ten times." |
| "Go to H T T P S colon slash slash docs dot ..." | "The address is below the video." |
| "Then you get this output here" | "The last line says how much is free. Forty gigabytes." |
| "import os, import sys, import json" | "Three modules that Python already has." |
| "Open config dot yaml and change line fourteen" | "In the config file we change the port." The line is marked in the picture |

Single letters are easily swallowed by voices and by people. "The debug option" is heard, "minus d" often is not.

## What the eye gets and what the ear gets

- **Do not read the slide aloud.** People read faster than you speak, and then they wait. Key words on the slide, the sentence in the ear.
- **Say what is there.** "As you can see here" means nothing for somebody who listens while cooking, or who cannot see. "The green line is our server, and it stays flat" works for everybody. It also saves you a separate description for blind viewers.
- **Order counts.** Name a thing in the moment when it appears. With `data-word="server"` a slide can wait for the word.
- **Silence is allowed.** After a question, before a result, while people read a table.

## Words that age

A video lives for years, and a sentence in it is hard to change. So keep these out of the voice, and put them on the slide or below the video: prices, version numbers, dates, "new", "currently", "the latest", names of buttons in websites that change often, sizes of free plans, "this year".

If a version matters, say what depends on it: "from version five on, a password is required".

## Before and after

> In this section we are going to be taking a look at how one can basically utilize the built-in caching functionality, which, as you may know, can be configured in a number of different ways, in order to improve performance.

40 words in one sentence, and the viewer still does not know what happens. Better:

> Your page asks the database the same question a thousand times a day. Let's remember the answer. [short pause] That is a cache, and it needs two lines.

A second one:

> As can be seen, an error message is displayed here, because the permissions of the key file are not correct.

Better:

> [surprised] The server says no. [calm, clear] The reason is in the last line: other people can read our key. One command fixes that.

**Read it aloud once.** Where you run out of breath, the sentence is too long. Where you stumble, a voice will stumble too.
