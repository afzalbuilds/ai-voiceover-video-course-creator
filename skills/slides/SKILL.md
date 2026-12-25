---
name: slides
description: Creates professional presentations and slide decks for technical content from one simple HTML file, with diagrams whose arrows and packets move, terminals that type, code that is explained line by line, 99 icons, quiz slides and readable themes in the user's brand colour. The same deck becomes a live talk with speaker notes, a page that plays with the narration, a video, a PDF handout and a PowerPoint file, and a check finds overlaps, tiny text, weak contrast and slides that stand still too long. Use it whenever somebody wants slides, a presentation, a pitch or talk, an animated explainer, a diagram that builds up step by step, or slides for a tutorial, course or YouTube video, and also when they want an existing deck to look better, need a handout, or ask how much text belongs on a slide.
---

# Slides

One file, `slides.html`, with one section for each scene. `scripts/slides.py` turns it into a talk, a page, pictures, PDF and PowerPoint. The skill `edit-video` turns the same file into a video.

Needs Python 3.9 or newer, ffmpeg 5.1 or newer, and Chrome, Edge or Chromium. No packages. Commands start in the folder of this skill, and `lesson/` stands for the user's lesson folder, which lies in their project and never inside the plugin. On Windows, write `python` in place of `python3`.

## How to work

1. **Words first.** If there is a `script.md`, the slides follow it: one `##` scene, one slide. If there is none and the user wants a video, write it with the skill `write-script`. For a talk without a script, write the notes into the slides.
2. **Read** [slide-design.md](references/slide-design.md) once. It explains what to draw for which idea. Then keep [deck-format.md](references/deck-format.md) open while you write.
3. **Start:** `python3 scripts/slides.py new lesson/` writes a first file with a section for every scene, and the spoken words as comments above it. Then replace what it made: it does not know what you want to show.
4. **For each slide ask** what the viewer has to see, choose the layout for that, and write the heading as a sentence. Text that repeats the voice goes out.
5. **Let things appear with the words:** `data-step="2"` for the second paragraph of the scene, `data-word="server"` for the moment when the word is spoken.
6. **Check:** `python3 scripts/slides.py check lesson/`. Repair every `FIX`. Look at every `LOOK`.
7. **Look at it yourself:** `python3 scripts/slides.py stills lesson/` puts all slides on one sheet, `build/slides.png`. Open that picture. A check finds overlaps, but only eyes find a slide that is boring, empty or confusing. `--steps` shows each step.
8. Show the sheet to the user before a video is made of it.

```html
<section class="slide split">
  <div class="text">
    <h2>Names for people, numbers for computers</h2>
    <p data-step="2" data-word="number">The network only knows addresses.</p>
  </div>
  <div class="picture"><div class="flow" style="--gap:260px">
    <div class="node" data-id="name" data-icon="user" data-step="1">example.com</div>
    <div class="node" data-id="number" data-icon="server" data-step="2">104.20.23.154</div>
    <i class="link accent" data-from="name" data-to="number" data-step="3" data-label="DNS"></i>
  </div></div>
</section>
```

## Choose the layout by the idea

| The idea | Layout |
|---|---|
| What talks to what, what travels | a normal slide with `.map` or `.flow`, `.link` and `data-packet` |
| One sentence that matters | `say` |
| This or that | `compare` |
| An order | `steps` |
| How much | `number`, or `.bars` |
| How it is written | `pre.code` with `data-mark` |
| What the computer answers | `.win` with real output from a file |
| The real program | `screen` |
| Let them think | `quiz` |
| The end | `recap` |

Two slides of the same kind in a row are fine, five are not. All layouts stand in `examples/all-layouts/slides.html`, and a complete lesson in `examples/how-dns-works/`.

## Rules that save work

- **Never invent** commands, output, numbers or screens. Run it, keep the output with `record.py run`, and show it with `data-file`.
- **Too much for one slide?** Make two. Never make the letters smaller.
- **Same thing, same place, same icon, same colour** through the whole course.
- **Do not add your own CSS** where a layout exists. If you need something special, draw an `<svg>` inside `.picture`.
- **A brand colour:** `slides.py theme --accent '#0A7D5A' -o brand.css`, then `theme = brand.css` in `course.txt`. Logos belong on the first slide and nowhere else.
- After every change of `script.md`: speak again, then `check` again, because the times have changed.

## Results

| Command | Result |
|---|---|
| `slides.py build lesson/` | `build/slides.html`: arrow keys for a talk, `P` plays the narration, `N` opens the notes. `--portable`: one file with the sound inside |
| `slides.py pdf lesson/ --notes` | a handout with the spoken text below every slide |
| `slides.py pptx lesson/` | PowerPoint with a picture of each slide and the words as notes. Looks the same everywhere, but its texts cannot be edited |
| `slides.py stills lesson/` | pictures |
| `video.py render lesson/` (skill `edit-video`) | the video |

If the user needs a deck that colleagues edit in PowerPoint or Google Slides, say that this skill does not make one, build it with a tool for that format, and use the design rules from here.

For a talk on a stage or in a meeting, read [present-live.md](references/present-live.md).
