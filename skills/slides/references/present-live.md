# Giving the talk live

The same deck that makes a video works on a stage, in a meeting and in a webinar. What changes is that you cannot cut.

## Build it

```bash
python3 scripts/slides.py build talk/ --portable     # one HTML file, works without a network
python3 scripts/slides.py pdf talk/ --notes          # for the audience, and your paper copy
python3 scripts/slides.py pptx talk/                 # when the organiser wants PowerPoint
```

The PowerPoint file has a picture of each finished slide and your words as speaker notes. It looks right everywhere, but texts in it cannot be edited and nothing moves. If somebody has to edit the slides in PowerPoint or Google Slides, build them there and use [slide-design.md](slide-design.md) for the design.

## Plan

- **One message.** What should people say in the coffee break when somebody asks "what was it about?"
- **Time:** plan 80 percent of what you have. Practise aloud with a clock, at least twice. Everybody is longer on stage.
- **Slides do not cost time, ideas do.** Forty slides with one thought each can be faster than ten full ones. Count steps (key presses) and not slides.
- **Begin with something,** not with yourself: a question, a number, a failure, the finished thing.
- **Put the most important thing in the first third.** Talks before you run late.
- **Mark a place where you can jump.** Know the number of the slide that begins your last part. `3 2 Enter` goes to slide 32.

## Notes

In a deck without a script, `<aside class="notes">` holds the notes, one paragraph for each step. With `N` they open in a second window, with a clock and the title of the next slide. Put that window on the laptop and the slides on the projector.

Write notes as key words, not as sentences. Who reads aloud loses the room.

An answer that you may need, but that would fill the slide, goes behind a plus sign: `<p data-more="Measured with 200 users, March 2026.">148 ms</p>`. A click opens it.

## Live demos

- **Record the demo before,** with `record.py browser` or as a normal recording, and put it on the slide after the live one. If the network is gone, you go one slide further and nobody is sorry.
- Large letters: 24 points in the terminal, 200 percent in the browser. Light background in a bright room.
- Prepare the commands in a file, and copy them. Typing on stage costs time and nerves.
- Notifications off, chat closed, a clean browser profile, no private tabs, no keys in the history of the shell.
- Say what you do and what comes out. The last row sees only half of it.

## On the day

- [ ] The HTML file is on the laptop and on a USB stick, and the PDF beside it.
- [ ] Tested on the projector: sharp, whole picture visible, colours readable. A projector makes pale colours paler.
- [ ] The laptop does not sleep, and does not update.
- [ ] Sound tested, if there is any.
- [ ] Water.

## So that everybody can follow

Advice of the W3C for speakers, in short: say aloud what is on the picture and what happens in the room ("about half of you raised a hand"). Speak clearly and leave pauses. Always use the microphone, also in a small room. Repeat questions before you answer. Give out the material before the talk, in a form that can be made larger. Live captions help more people than you think.

## Afterwards

Record the talk with `P` later: speak the same words calmly at home, or let a voice read your notes, and the talk becomes a video with captions. See the skill `make-lesson`.

## Source

W3C, [How to make your presentations accessible to all](https://www.w3.org/WAI/teach-advocate/accessible-presentations/), read on 2026-12-25. The rest is our own practice.
