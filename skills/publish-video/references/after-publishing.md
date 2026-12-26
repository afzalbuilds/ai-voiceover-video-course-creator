# After the upload

Contents: [the first days](#the-first-days) · [read the numbers](#read-the-numbers) · [the retention curve](#the-retention-curve) · [what to change](#what-to-change) · [when something was wrong](#when-something-was-wrong) · [one lesson, many places](#one-lesson-many-places) · [keep a log](#keep-a-log) · [sources](#sources)

## The first days

1. Watch it once where your viewers watch it: on a phone, with its sound.
2. Answer the comments. Questions show what was missing.
3. Put corrections and the most common answer into a pinned comment.
4. Tell the people who asked for it. One link in the right forum, with an answer to a real question, is worth more than ten advertisements.
5. Then leave the numbers alone for a week. YouTube needs one to two days until it shows them at all.

## Read the numbers

Look at them in the order in which a viewer meets you:

| Number | Says | If it is low |
|---|---|---|
| Impressions | how often the picture was shown | few people look for this subject, or YouTube does not know yet whom to show it to |
| Click rate | how many of them clicked | title and picture. Compare with your other videos, not with those of others |
| Still there after 30 seconds | whether the beginning keeps the promise | first sentence, first picture |
| Average time | how much they watched | length, pace, order |
| Returning viewers | whether they want more | next video, playlist, end screen |

A click rate always falls when a video is shown to more people outside your own circle. That is no reason to change anything.

For a course, other numbers count: how many finish the first section, in which lesson they stop, which quiz question most get wrong, how many ask for their money back.

**What people type:** in the numbers of a video, look for the search words from YouTube. When people come with words that are not in your title, you have found your next title.

## The retention curve

Studio shows, second by second, how many are still there. It needs a video of a minute or longer and about a hundred views.

| Shape | Usually means | Next time |
|---|---|---|
| Steep fall in the first 30 seconds | greeting, logo, promise not kept | begin with the result or the question |
| Even, slow decline | normal | nothing |
| Step down at one place | sounded like the end, or a detour | cut the detour, never say "to sum up" before the end |
| Hill | watched twice: too fast, too small, or very good | slower there, or a video of its own about it |
| Fall right at the end | "thanks for watching" | say the next step, then stop |

Look up the second in your script. Because every step has its time in `build/narration.json`, you find the exact sentence:

```bash
python3 - lesson/build/narration.json 83 <<'PY'
import json, sys
second = float(sys.argv[2])
for scene in json.load(open(sys.argv[1]))['scenes']:
    for step in scene['steps']:
        if step['start'] <= second <= step['end']: print(step['id'], scene['title'], '-', step['text'])
PY
```

## What to change

**One thing at a time,** or you do not learn what helped.

1. Title and thumbnail first. They can be changed at any time, and cost an hour.
2. The first lines of the description.
3. Chapters, when people jump to the same place again and again.
4. The video itself only when something is wrong. A new upload starts at zero.

Do not change what works.

## When something was wrong

| Where | Way |
|---|---|
| YouTube, small mistake | pinned comment and the first line of the description: "Correction for 3:20: ..." |
| YouTube, a part has to go | Studio, Editor: cut it out. Faces and areas can be blurred there too, but saved changes cannot be undone, so keep your file |
| YouTube, wrong in the main thing | upload anew, set the old one to "unlisted", and link to the new one in its description. A video cannot be exchanged, and the new one has another address |
| **A password or address was visible** | **make the video private at once, change the password, then repair.** Not the other way round. Taking it offline does not make it secret again |
| Udemy and most platforms | exchange the lesson, upload the captions again (on Udemy they go away with the old video), check picture, sound and captions a day later, and tell the students |

**A mistake in the content has copies.** Search for the same claim in the other lessons, the slides, the quizzes, the description and the goals, and correct all of them on the same day.

Repairing is quick here. Correct one sentence in `script.md`, then:

```bash
python3 ../voiceover/scripts/voice.py speak lesson/       # only what is new gets spoken and paid for
python3 ../edit-video/scripts/video.py render lesson/
python3 ../edit-video/scripts/video.py check lesson/build/lesson.mp4 --captions lesson/build/lesson.srt --for youtube
```

**Once a year** go through your list: is the version still right, does the link work, does the button still look like this? Say at the beginning of a video which version you use, so that people know.

## One lesson, many places

You have already written everything. In rising order of work:

| From | You get | How |
|---|---|---|
| `build/lesson.mp4` | the video | upload |
| slides | PDF handout | `slides.py pdf lesson/ --notes` |
| transcript | an article on your site | `publish.py page`, then cut it: spoken text is too long for reading. Add code and headings |
| one scene | a short upright video | `video.py short lesson/ --scenes 3`, see [short videos](../../edit-video/references/short-videos.md) |
| one good picture | a post | `slides.py stills lesson/` |
| questions from the comments | the next video | |
| the script | another language | see [translate and dub](../../voiceover/references/translate-and-dub.md) |
| ten lessons | a course | see [course platforms](course-platforms.md) |

Do not put the same thing everywhere on the same day. Give each place a beginning that fits it.

## Keep a log

One line for each video, a month after the upload. It is worth more than every general rule, because these are your viewers:

```text
date        title                      length  clicks  still there at 0:30  average  what I tried
2027-01-12  How DNS finds a website    1:55    4.1 %   71 %                 64 %     question as the first sentence
```

After ten lines you see what works for you.

## Sources

YouTube Help, read on 2026-12-25: [retention](https://support.google.com/youtube/answer/9314415), [search and discovery tips](https://support.google.com/youtube/answer/11914225), [performance FAQ](https://support.google.com/youtube/answer/141805), [replace a video](https://support.google.com/youtube/answer/55770), [blur](https://support.google.com/youtube/answer/9057652). The table of shapes and the order of changes are our own practice, together with these pages.
