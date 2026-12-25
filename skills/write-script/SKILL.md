---
name: write-script
description: Writes and plans scripts for technical videos, from a 30 second short to a whole course. Covers the hook, the structure, words for the ear, directions for the voice, notes for the picture, quizzes, exercises, course outlines and learning goals. Use it whenever somebody wants a script or outline for a tutorial, YouTube video, course lesson, explainer, screencast, trailer or short, wants to turn an article, a README, notes or documentation into a video, asks how to start a video, why viewers leave after the first seconds, how long a lesson should be, or how to plan a course for Udemy or their own site. Use it also to review or shorten a script that already exists.
---

# Writing the script

The script decides whether a video is good. A bad picture can be changed in a minute, a lesson without a clear goal cannot be repaired by anything. The result here is one file, `script.md`, that the other skills turn into voice, slides and video.

## 1. Know five things first

Ask only for what you cannot see from the request or the material:

1. **Who watches**, and what do they already know? "Beginners" is too wide. "People who can write a Python script but never used Docker" is a viewer.
2. **What can they do afterwards** that they cannot do now? One sentence with a verb: "After this video you can put your script into a container". That is the promise, and everything that does not serve it goes out.
3. **Where is it published?** YouTube viewers decide in seconds whether they stay. Course students have paid and want to get done. A short has one idea.
4. **How long** may it be? Under six minutes for a lesson is a good rule, see [lesson-structure.md](references/lesson-structure.md).
5. **What is real?** Code, a repository, a product, an article. Read it before you write about it.

If the user wants a whole course, read [plan-a-course.md](references/plan-a-course.md) first and agree on the outline before you write one lesson. Then write a single lesson, make it completely, let the user watch it, and only then write the rest. Mistakes of style are cheap in one lesson and expensive in forty.

## 2. Do it before you describe it

Run every command and every piece of code that the lesson shows, on a clean system if you can, and keep the output. Never invent output, version numbers, menu names or error messages: viewers type along, and one wrong line costs their trust. `../screen-recording/scripts/record.py run "command" -o run/name.txt` runs a command, keeps the real output for the slide, and stops when a key or an address is in it.

Facts that you did not see yourself need a source. Look them up, and put the link into the notes (`> source: ...`). What you cannot confirm, leave out or call an opinion.

## 3. Build it

Choose the plan that fits from [lesson-structure.md](references/lesson-structure.md): how-to, explanation, comparison, bug hunt, course lesson, short, trailer. All of them have the same bones:

1. **Hook** (first 5 to 15 seconds): the result, the problem or the question. No greeting, no logo, no "in this video".
2. **Promise**: what the viewer gets, in one sentence.
3. **Steps**: one idea for each scene. First why, then how, then what you should see now.
4. **Question**: let them predict something before you show it.
5. **End**: what to remember, and one next step.

Write the scene headings first and show them to the user, if the video is longer than two minutes. Moving headings is easier than moving paragraphs.

## 4. Write for the ear

People cannot read a sentence twice when they hear it. So: short sentences, one thought in each. "You" and "we". The words that you would use at a desk with a friend. The noun again instead of "it" when two things could be meant. [write-for-the-ear.md](references/write-for-the-ear.md) has the rules with examples, also for reading code and commands aloud.

Keep things that change (prices, versions, dates, names of menus) on the slide and out of the voice. A slide is changed in a minute.

## 5. The file

```markdown
---
title: How DNS finds a website
---

## How DNS finds a website
> Title slide. A browser window with an empty address bar.

[intrigued, sharing a secret] You type a name, you press enter, and a page appears. But your computer has *no* idea where that name lives.

[upbeat] In the next minute you will see who it asks, and why it takes only a few milliseconds.
```

A `##` heading is a scene, and one slide. A paragraph is a step: here something may change on the screen. `[brackets]` say how a sentence is spoken, `> notes` say what is seen. All of it is in [script-format.md](references/script-format.md). A complete example is in `examples/how-dns-works/` of this plugin.

Write the notes for the picture while you write the words. A sentence for which you can think of no picture is often a sentence that nobody needs.

## 6. Check it

```bash
python3 ../voiceover/scripts/voice.py lint lesson/
```

(On Windows: `python`.) It counts the time and finds long sentences, long stretches without a change, numbers and signs that a voice reads wrongly, words that will be out of date, and filler words. Then read it once as the viewer from step 1:

- Is the first sentence worth staying for?
- Which word is used before it is explained?
- Where would they get lost if they type along? What do they see when it goes wrong?
- What can go out? Usually the second paragraph, and every sentence that announces another sentence.

The agent `lesson-reviewer` does this with fresh eyes, if agents are available. For a course it is worth it.

Show the script to the user before you order a voice. Name the length, the facts that you could not check, and the places where you need something from them.

## Other work with scripts

| Task | How |
|---|---|
| An article or README becomes a video | Do not read it out. Take the one thing that people come for, and write the rest as links below the video |
| Shorten a script | Cut whole scenes before you cut words. Then cut announcements, repeats and second examples |
| Shorts from a lesson | Choose a scene that stands alone, with a new first sentence. `video.py short` renders it upright, see the skill `edit-video` |
| Quizzes, exercises, handouts | [quizzes-and-materials.md](references/quizzes-and-materials.md) |
| Translation | [translate-and-dub.md](../voiceover/references/translate-and-dub.md) |
