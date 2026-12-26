# A course from old recordings

Contents: [sort first](#sort-first) · [choose the clips](#choose-the-clips) · [does the recording prove the sentence](#does-the-recording-prove-the-sentence) · [hide, but stay readable](#hide-but-stay-readable) · [boxes and marks](#boxes-and-marks) · [after every change](#after-every-change) · [the order](#the-order)

You have hours of screen recordings from a workshop, a customer or an older course, and want a new course from them: new slides, a new voice, the old demos. This page is our own practice from a course with 70 lessons, 19 of them with screen demos, made in December 2026. The mistakes below all happened there.

## Sort first

Look at every recording before you write a script for it (`sheet`, then `scan`). Then decide for each demo:

| What you see | Decision |
|---|---|
| Clean, readable, still true | use it |
| One or two private places that stand still | use it, and cover them |
| Private things everywhere, or they move and scroll | look for a calmer stretch, ten seconds are often enough. If not: a slide |
| The interesting thing itself is private, for example an address in a packet | a slide with invented values |
| Another window shines through, letters too small, wrong product version | record it again, or a slide |

**A slide is not a defeat.** A clean picture with invented values teaches more than a recording under grey blocks. Two of our planned demos became slides for this reason.

## Choose the clips

- **Choose times by looking, never by reading the transcript.** What was said at 5:10 is often shown at 5:25. We took some times from the transcript, and seven clips did not show what the voice said. `sheet recording.mkv --from 5:00 --to 5:40 --count 20` shows it.
- **Look at the first and the last second of every clip,** at full size. That is where the previous window is still open. In one lesson the first 0.7 seconds showed a terminal with hardware addresses and the public address of the home.
- **The recording program is in the recording.** At the beginning, at the end and at every break, OBS and the camera picture can be seen. Keep away from these places.
- **Short is enough.** Half of our 71 clips take 10 seconds or less, and only one is longer than 20.
- **Take a stretch in which the picture stands still** when something has to be covered. Then one box holds for the whole clip.

## Does the recording prove the sentence

Read what is in the picture, word by word, before you write what it shows. The person in the old recording can be wrong, and so can you.

In one demo the voice said that a rule now blocks the attack. The terminal in the same picture said that the program was only listening, and the answers kept coming. Nothing was blocked. The lesson had been written, spoken, rendered and uploaded before somebody read the terminal.

- For every sentence with "now it works", "blocked", "encrypted", "safe" or "faster": which line in the picture shows it? No line, no sentence.
- **An honest failure is a good lesson.** The corrected version shows why nothing was blocked and what would be needed. It is better than the first one.
- **A wrong claim has copies.** Ours also stood in the lesson before, in the course description and in the learning goals. Search for it in all scripts, slides, captions, quizzes and texts.

## Hide, but stay readable

What to look for is in [privacy.md](privacy.md), with a part about [recordings from a home network](privacy.md#a-home-network-on-the-screen). About the size of the boxes:

- **Small boxes, one for each column or line.** We covered one demo with a single box over the whole window, to be safe. It was safe, but for about 45 seconds nobody could see anything. With a box for each column the same demo was clean and readable.
- **Say it.** "The password is covered here" costs two seconds and takes away the question.
- **Windows move between clips.** A box that fits the first clip can miss the second. In one recording the window moved by 76 pixels. Check every box in every clip.

## Boxes and marks

A frame that says "look here" has to sit on the right thing for as long as it is there. We looked at all 64 marks of our demos one by one. Two lessons had wrong ones: they sat on the line of another device, or on an empty place.

Take a picture at the moment when the mark appears **and** at the moment when it goes. No marks on a table that sorts itself, or on a terminal that scrolls.

## After every change

A new time for a clip changes more than the clip: the boxes that hide something, the marks, and what the voice says at that moment.

1. Move the times of `hide` as well.
2. `footage lesson/`, and look at the picture of the clip.
3. Render, then `scan` the finished video, not only the recording.
4. Look at the first and last second of the clip in the finished video.

## The order

We would do it like this again:

1. `sheet` and `scan` for every recording, and a table: what it shows, from when to when, what is private, use it or not.
2. **One demo lesson completely,** the most difficult one. It decides how you cover, mark and cut.
3. The lessons that need no recording. They are quick.
4. The demos, section by section: choose clips, read the picture, write the script to it, cover, look. The voice comes last.
5. The search in all finished videos, and a look at every demo with your own eyes.
