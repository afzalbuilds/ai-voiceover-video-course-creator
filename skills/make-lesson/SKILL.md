---
name: make-lesson
description: Makes a complete technical video or a whole course from an idea, an article, a repository or notes, for YouTube, Udemy, other course platforms or the user's own site. Runs the whole way from script, voice (AI voice, cloned voice or the user's own recording), animated slides, screen demos, editing and captions to thumbnail, texts and final checks, and stops where a change is still cheap. Also keeps a course of many lessons in order, shows which lessons are missing or out of date, builds them all with one command and packs the files for upload. Use it whenever somebody says "make a video about", "create a tutorial", "turn this into a course", "make lessons from this repo", "I want to start a YouTube channel about", wants an explainer, product walkthrough or training video, wants to update or continue a course, or when a request needs more than one of script, voice, slides, recording and editing. For only one of these parts, use the skill for that part.
---

# From an idea to a finished video

This is the way through the other skills. Each step names the skill with the details: read it when you get there, not before.

Commands start in the folder of this skill, and `lesson/` stands for the path of the lesson folder. On Windows, write `python` in place of `python3`. Speaking, rendering and searching a video take minutes, on a slow computer longer, and say how far they are. Run them in the background or with a long time limit. If one was stopped, run the same command again: finished takes, checks and pictures are kept, and nothing is paid twice. Make that folder where the user works, in their project or in a new folder beside it, never inside the plugin: an update of the plugin would delete it.

## First: is everything here?

```bash
python3 scripts/course.py doctor
```

It lists what is missing, what that is needed for, and how to get it. Without a voice service you can still finish everything: with the user's own recording, or with the free voice of the computer as a draft (`--provider system` for `voice.py`, or `provider: system` at the top of `script.md`). Install nothing without asking.

## Then: four questions at most

Ask only what you cannot see from the request or the material, and suggest an answer to each:

1. **Who watches it, and what can they do afterwards?**
2. **Where will it be published, and how long may it be?** Nothing said: a 16:9 video of three to six minutes.
3. **Whose voice?** A service with a library voice, their cloned voice, or their own recording. If a voice is written in `course.txt`, or they told you before, do not ask.
4. **What look?** A brand colour, or one of the themes. Nothing said: `daylight`.

## The way

| Step | What you do | Skill | The user |
|---|---|---|---|
| 1. Facts | Run every command and all code, keep the real output in `run/`. Look up what you do not know | `screen-recording` | |
| 2. Script | `lesson/script.md`: scenes, words, directions, notes for the picture | `write-script` | **reads the script** |
| 3. Voice test | speak one scene | `voiceover`, `clone-voice` | **listens** |
| 4. Slides | `lesson/slides.html`, check, look at the sheet of all slides | `slides` | **looks at the sheet** |
| 5. Demos | written browser demos or their recordings, as clips on the slides | `screen-recording` | |
| 6. Whole voice | order everything, listen to the places that are named | `voiceover` | |
| 7. Video | render, look at pictures of it, repair | `edit-video` | **watches it** |
| 8. Publishing | thumbnail, texts, captions, last check | `publish-video` | **chooses and uploads** |

The bold ones are stops. Show the result there and wait for an answer, because a change costs minutes now, and hours or money later. If the user says "just make it", go through without stopping, take the defaults, and say at the end what you decided. Two things are never decided for them: spending more than a test costs, and publishing.

```bash
python3 ../voiceover/scripts/voice.py lint lesson/                        # 2: what a voice stumbles over
python3 ../voiceover/scripts/voice.py estimate lesson/                    # 3: length and price
python3 ../voiceover/scripts/voice.py speak lesson/ --only 1.1,1.2        # 3: only the first sentences
python3 ../slides/scripts/slides.py new lesson/                           # 4: a first version to work on
python3 ../slides/scripts/slides.py check lesson/                         # 4: overlaps, tiny text, contrast, times
python3 ../slides/scripts/slides.py stills lesson/                        # 4: build/slides.png. Open it
python3 ../voiceover/scripts/voice.py speak lesson/                       # 6
python3 ../edit-video/scripts/video.py render lesson/ --draft             # 7: quick
python3 ../edit-video/scripts/video.py render lesson/                     # 7: the real one
python3 ../edit-video/scripts/video.py scan lesson/build/lesson.mp4       # 8: private things in the picture?
python3 ../publish-video/scripts/publish.py thumbnail lesson/             # 8
python3 ../publish-video/scripts/publish.py text lesson/                  # 8
```

Steps 3 and 4 can be done in any order. Slides made before the voice cannot be checked against its times yet, so run `check` again when the voice is there.

A complete example with everything in it is `examples/how-dns-works/` in the folder of this plugin. Look at it before your first lesson: it shows how script and slides belong together.

## What makes the difference

- **True.** You ran it, or you have a source. An invented output or menu name is the worst mistake in a tutorial, because people type along.
- **One idea.** If the promise needs an "and", make two videos.
- **The picture shows what the voice says, when it says it.** Not the same words again.
- **The first 15 seconds** show the result, the problem or the question. No greeting, no logo.
- **Look at your own work.** Open the pictures that the programs make. The checks find overlaps and silence, but not boredom, not confusion, and not a picture that shows the wrong thing.
- **Fresh eyes.** Let the agent `lesson-reviewer` read the script before the voice is ordered, and `video-reviewer` look at the finished video, if agents are available.

## A whole course

1. **Plan** with [plan-a-course.md](../write-script/references/plan-a-course.md): the promise, the final project, sections, lessons. The user agrees to the outline before any script is written.
2. **Folders:** `python3 scripts/course.py new my-course/` writes `outline.md`, `course.txt` (voice, look and language for all lessons) and `pronunciation.txt`. When the outline is filled in, the same command makes a folder with a first script for every lesson.
3. **One lesson completely,** from the middle of the course. The user watches it. Voice, pace, look and length are decided there, and not in lesson 30.
4. **The others in stations:** the scripts of a section, then the slides, then:

```bash
python3 scripts/course.py status my-course/              # what every lesson still needs, and which are out of date
python3 scripts/course.py build my-course/ --dry-run     # what would be made, and the price of all voices together
python3 scripts/course.py build my-course/ --batch       # voices at half price (Gemini), then checks and videos
python3 scripts/course.py build my-course/ --only 2.3    # one lesson, or a section: --only 2
python3 scripts/course.py pack my-course/ -o upload/ --for udemy
```

`build` makes only what is missing or has changed, stops before the voices cost more than `--max-dollars`, and goes on with the next lesson when one has a mistake. `pack` leaves out drafts and lessons that are out of date, searches every video for keys and addresses, and numbers the files in the order of `outline.md`. Code, exercises and cheat sheets for the students lie in `my-course/materials/`: `pack` searches them and copies them too.

"Out of date" is decided by the content: words, slides, pictures, recordings, theme, music. Opening or copying a file changes nothing.

5. **The rest:** quizzes and exercises ([quizzes-and-materials.md](../write-script/references/quizzes-and-materials.md)), handouts (`slides.py pdf lesson/ --notes`), the course page and trailer ([course-platforms.md](../publish-video/references/course-platforms.md)).

**From recordings that already exist,** an old course or a workshop: read [old-recordings.md](../edit-video/references/old-recordings.md) before the outline. It says which recordings are worth it, how to choose the clips, and what went wrong when we did it.

## Something has to be changed

Find the sentence in `script.md` or the slide in `slides.html`, change it, then `course.py build lesson/` (a single lesson folder works too). Only the changed sentences are ordered again, and only the changed scenes are drawn again, so a corrected word costs cents and a minute. Never repair text in the finished video.

## The programs

| Program | In | Does |
|---|---|---|
| `course.py` | `make-lesson/scripts` | doctor, new, status, build, pack |
| `voice.py` | `voiceover/scripts` | voices, prices, speaking, checking, retakes, cloning, own recordings |
| `slides.py` | `slides/scripts` | deck, check, pictures, PDF, PowerPoint, themes |
| `record.py` | `screen-recording/scripts` | real command output, written browser demos |
| `video.py` | `edit-video/scripts` | render, shorts, cut, sound, captions, privacy, check |
| `publish.py` | `publish-video/scripts` | thumbnails, texts, web page, SCORM, streaming |

Each one explains itself with `--help`. They never change an original file. They replace only files that they made themselves. When something else stands in the way, or somebody corrected a file by hand, it is kept as `NAME.old` and the program says so: tell the user, and take their corrections over into the script or the slides.

## At the end, tell the user

Where the video is, how long it is, and what it cost. What you checked and how, what you could not check (you did not hear it, for example), and the times of the places they should look at. What is left for them: watch it once from the beginning to the end, then publish.
