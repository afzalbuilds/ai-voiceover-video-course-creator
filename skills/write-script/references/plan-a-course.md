# Planning a course

Contents: [is there a need](#1-is-there-a-need) · [the promise](#2-the-promise) · [from the end to the start](#3-from-the-end-to-the-start) · [sections and lessons](#4-sections-and-lessons) · [one lesson first](#5-one-lesson-first) · [folders](#6-folders) · [keep it alive](#7-keep-it-alive) · [a form to fill in](#a-form-to-fill-in) · [sources](#sources)

A course is not a pile of videos. It takes somebody from one place to another, and every lesson is a step that needs the one before.

## 1. Is there a need?

An hour of looking saves months of recording.

- **Read the bad reviews** of courses and books about the subject, those with one to three stars. "Outdated", "too much theory", "no project" and "skips the hard part" are a plan for a better one.
- **Read questions:** comments under tutorials, Stack Overflow, Reddit, forums of the tool. Copy the words that people use. They are your titles.
- **Look at the search suggestions** of YouTube and Google. Type "docker how to" and read what is offered.
- **Udemy** shows instructors the demand for a topic, the number of courses and the monthly income in a tool called Marketplace Insights, in the dashboard under Tools. It is open to instructors who already have a course with at least 4.2 stars from 25 ratings (10 for languages other than English).
- **Ask five people** who would be students. Not "would you buy this?", but "when did you last need this, and what did you do?"

Somebody else already has a course about it? Good, then there is a need. The question is what yours does better: newer, shorter, with a real project, for another job, in another language.

## 2. The promise

Three lines, before anything else:

- **Before:** "You can write small Python scripts, but they only run on your laptop."
- **After:** "You put your own program on a server, with a database, backups and updates, and you know what to do when it breaks."
- **Not in here:** "No Kubernetes, no cloud exam."

The third line is what people thank you for.

## 3. From the end to the start

Good courses are planned backwards. Universities call it alignment: what students should be able to do, how you see that they can, and what you teach have to fit together.

1. **The final project.** What do they build at the end, alone? It should be something they would show at work.
2. **The skills in it.** Write down every single thing that somebody needs for the project. Big skills hide small ones: "deploy it" is ten skills.
3. **The order.** What does each skill need? Put the ones without needs first, and stop at what you may expect (that goes into the requirements of the course).
4. **The proof.** For each skill, one small task that shows that it is there. That becomes the exercise or the quiz.
5. **The lessons.** One skill, one lesson. What does not lead to the project goes out, or into a bonus section.

Write each goal as **"After this lesson you can ..."** with a verb that can be seen: install, write, find, measure, explain, choose, repair. Not: know, understand, learn about.

## 4. Sections and lessons

| Part | Contents |
|---|---|
| **Start** | the finished project running, who it is for, how the course works. Two or three minutes, and free to watch |
| **Set up** | one lesson for each system. It is where most people give up, so test it on a clean machine |
| **First success** | something that works within the first 15 minutes. It can be tiny |
| **Sections** | four to eight lessons, each section ends with something finished, an exercise and a short quiz |
| **When it breaks** | the most common errors with their exact text, collected from your own mistakes |
| **Final project** | the task first, your solution afterwards |
| **Where to go from here** | three real next steps |

- Lessons up to about six minutes, one goal each. See [lesson-structure.md](lesson-structure.md).
- **Change the kind of lesson.** After two explanations comes something to do.
- **Name lessons by what they do, not by number.** "Add a password to the database", not "Lecture 14". Numbers change when you add a lesson, and search engines read names.
- **Come back to earlier things.** Start a lesson with a question about the last section. Pulling something out of memory teaches more than hearing it again.
- **Free lessons** should be the best ones: the start, and one lesson from the middle that solves a real problem.

## 5. One lesson first

Make one lesson completely, from the middle of the course and not the introduction: script, voice, slides, video. Watch it on a phone and on a large screen, and let two students watch it. Then decide voice, pace, look, length and format, write them into `course.txt`, and only then make the others. Everything that you change after lesson 30, you change 30 times.

Then work in stations, not lesson by lesson: all scripts of a section, then all voices, then all slides. The style stays the same, and a mistake is found once. `course.py build my-course/` makes everything that is missing or has changed.

## 6. Folders

Fill in the form below as `outline.md`, and let the program make the folders:

```bash
python3 ../make-lesson/scripts/course.py new my-course/       # outline.md and settings. Again later: a folder for every new lesson
python3 ../make-lesson/scripts/course.py status my-course/    # what every lesson still needs
```

```text
my-course/
  course.txt               voice, theme, loudness: one place for all lessons
  pronunciation.txt        how words are spoken
  private.txt              own names and addresses, never in a video, never in git. + in front: may be shown
  brand.css                your colours, made with slides.py theme
  outline.md               sections, lessons, goals, state of the work
  what-you-will-build/
    script.md  slides.html  footage/  run/  takes/  build/
  put-a-script-into-a-container/
  rescue-the-notes/
  materials/               code for each lesson, cheat sheet, handouts
```

Folder names say the subject, and `outline.md` holds the order. To move a lesson, move its line. Put everything except `build/` and `private.txt` into a private git repository. Keep `takes/` and `footage/` in a backup too, because they cannot be made again without money or time.

## 7. Keep it alive

- **Write down what will change** for each lesson: versions, websites with screenshots, prices. Put it at the top of `outline.md`.
- **Twice a year, run everything again.** `record.py again run/` repeats the kept commands of a lesson and shows what looks different today.
- **Questions of students are the best to-do list.** The same question twice means that the lesson is not clear. Change the lesson, not only the answer.
- **Before you replace a lesson, save the old one:** video, captions and description. Then replace it, and watch the new one on the platform.
- **Tell students** what is new, with a date.

## A form to fill in

```markdown
# <Name of the course>
Before:            <what the student can do now>
After:             <what they can do at the end>
Not in here:       <what they should not expect>
Final project:     <what they build alone>
Needs:             <knowledge, hardware, accounts, costs>

## <Section>: <what is finished at its end>
| Lesson | After it you can ... | Kind | Minutes | Free | Changes with |
|---|---|---|---|---|---|
| Put a script into a container | build and start your own image | do | 5 | yes | version of Docker |
| Why the data is gone | explain where a container keeps files | explain | 3 | | |
| Exercise: rescue the notes | keep files with a volume | exercise | 4 | | |

Quiz: <four questions, one for each goal>
```

## Sources

Read on 2026-12-25.

- Carnegie Mellon University, Eberly Center: [learning objectives and alignment](https://www.cmu.edu/teaching/designteach/design/learningobjectives.html)
- [Why retrieval practice works](https://www.retrievalpractice.org/why-it-works), a site by cognitive scientists
- Udemy: [choose your course topic](https://teach.udemy.com/course-creation/choose-your-course-topic/), [Marketplace Insights](https://community.udemy.com/en/discussion/87576/using-the-marketplace-insights-tool)
- Sizes of sections, the order of work and the folders are our own practice
