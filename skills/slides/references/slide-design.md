# Slides that teach

Contents: [the order of work](#the-order-of-work) · [one idea, said as a sentence](#one-idea-said-as-a-sentence) · [a picture that explains](#a-picture-that-explains) · [little text](#little-text) · [change with the voice](#change-with-the-voice) · [code and commands](#code-and-commands) · [data](#data) · [size, contrast, edges](#size-contrast-edges) · [look](#look) · [a slide, before and after](#a-slide-before-and-after) · [checklist](#checklist) · [sources](#sources)

People cannot read one thing and listen to another. So a slide is not the text of the talk. It is the picture that the words need.

## The order of work

1. The words first (`script.md`). A slide without words to it is decoration.
2. For each scene ask: **what does the viewer have to see to believe or understand this?** A thing, a place, an order, a difference, a size, a movement, the real screen.
3. Draw that. Then add as few words as it needs.
4. Run `slides.py check`, look at `build/slides.png`, and watch it once with the sound.

## One idea, said as a sentence

Write the heading as the sentence that people should remember.

| Topic | Sentence |
|---|---|
| Volumes | Files in a volume survive the container |
| Performance results | The new index answers eight times faster |
| DNS overview | Names are for people, numbers are for computers |

Below it stands the proof, as a picture and not as a list. This form is known as assertion and evidence. In a study with 110 students those who saw it understood and remembered more than those with ordinary slides of topic and bullet points. A later study did not find a clear difference, so take it as a good habit and not as a law.

If you cannot find the sentence, the slide has no idea yet, or it has two. Two ideas are two slides. Slides cost nothing.

## A picture that explains

| You want to show | Draw | Layout |
|---|---|---|
| what talks to what | boxes and arrows, something travels | `.map`, `.link`, `data-packet` |
| an order | numbered steps, or a chain | `steps`, `.flow` |
| a difference | two cards, or the same thing twice | `compare` |
| a part of something | a frame around it, the rest pale | `.zone`, `data-dim` |
| how much | one large number, or bars | `number`, `.bars` |
| what it looks like | the real screen, zoomed in | `screen` |
| how it is written | code with the marked part | `pre.code data-mark` |
| what comes out | a terminal with real output | `.win`, `data-file` |

- **A diagram grows.** Begin with one box and add the next one when it is named. A finished diagram with nine boxes frightens people, the same nine one after another are easy.
- **Things keep their place.** The server is on the right on slide 3 and also on slide 9. Same icon, same colour, same word.
- **Decoration goes out.** Stock photos of keyboards, clip art, a logo on every slide, 3D effects. In reviews of teaching material, taking out what does not belong to the subject is among the changes that help the most.
- **Icons are a help to find things again,** not an explanation. One icon for one thing, and a word below it.

## Little text

- Up to about 20 words, better ten. `check` complains above 65, which is far too late.
- Lists: four points at most, one line each, parallel ("Write", "Speak", "Show", "Check"). Three lists in a row are a document.
- **Not what the voice says.** Key words, names, numbers, commands: things that people want to write down or that are hard to hear.
- What has to be complete (a table with 30 rows, a long config file) goes into the handout. On the slide stands the row that matters.
- Reveal things step by step, then nobody reads ahead.

## Change with the voice

- Something should happen every 5 to 15 seconds: a new box, a marked line, a word. Not because movement is nice, but because it says "look here now". `check` names every stretch above 25 seconds.
- Things appear with the word that names them, not before. `data-word="server"` does that to the tenth of a second.
- **Movement has a reason:** something arrives, travels, grows, is replaced. Nothing spins, bounces or flies in from three sides. All motions here are short and end by themselves.
- Leave time. After a new picture the voice pauses for a moment. After a question it pauses for three seconds.
- Never more than three flashes in one second. It can cause seizures.

## Code and commands

- Five to twelve lines. More is a scroll, and nobody reads scrolls in a video.
- Mark the lines that you talk about, the others turn pale. Same order as in the voice.
- Cut what is not the subject: imports, error handling, comments. Say that you did, and give the whole file as a download.
- At least 30 px, better 36 to 44. Think of a phone held across the room.
- Real output only, also when it is ugly. If you shorten it, the shortened part should be visible as `...`.
- Break long commands with `\` at a sensible place, so that people can type them.
- Replace private things before you record, not on the slide. See [privacy](../../edit-video/references/privacy.md).

## Data

- One message for each chart, and the message is the heading.
- Bars begin at zero. Sort them by size, not by alphabet.
- One colour for what you talk about, grey for the rest. No legend if you can write at the bar.
- Units, date and source at the bottom (`.cite`). Your own measurement needs the method: "median of 20 runs".
- Round. "Eight times faster" stays in the head, "8.38" does not.

## Size, contrast, edges

| Rule | Value | Where from |
|---|---|---|
| Text | 40 px and more on a picture of 1920 x 1080, never below 28 | our own, tested on phones |
| Sources and labels | 24 px | our own |
| Contrast of text | at least 4.5 to 1, large text 3 to 1 | WCAG 2.2, level AA |
| Colour alone | never the only sign. "Good" and "bad" also get a word or an icon | WCAG |
| Safe area | text at least 5% away from every edge | EBU R 95, for television |
| Bottom of the picture | the lowest tenth stays free, players and captions lie there | our own |
| Upright video | the lower fifth and the right edge stay free for the buttons of the apps | from looking at the apps. They publish no exact numbers |

`check` measures all of these, except whether colour is the only sign.

**For a room,** the W3C gives the same advice in other words: large enough for the last row, fonts with even thickness, strong contrast, and the speaker says aloud what is on the picture.

## Look

- Two fonts, one accent colour, one kind of corner, one kind of shadow. The themes have decided that already.
- **Empty space is not wasted.** It is what makes the one thing important.
- Align left. Centre only single sentences and boxes.
- The same margins on every slide. The eye notices when a heading jumps by ten pixels.
- Dark or light? Light for explanations, dark fits videos with a lot of code. Do not switch inside a lesson.
- No gradients, glows, emojis or "NEW" badges. They look like advertising and age quickly.

## A slide, before and after

Before: the heading "Docker volumes", five bullet points with twelve words each, a whale in the corner. The voice reads the points.

After, three slides:

1. `say`: "Stop the container, and the files stay. Delete it, and they are **gone**."
2. A `map`: a container, a file inside it. Step 2: the container disappears, and the file with it. Step 3: a volume beside it, and an arrow to it. The container disappears again. The file stays.
3. A terminal: the one command, with `-v` marked, and the file that is still there afterwards.

The same content, and nobody had to read while listening.

## Checklist

- [ ] The heading is a sentence with a verb.
- [ ] Without the sound, one can see what it is about. Without the picture, one can follow the words.
- [ ] Nothing stands there that the voice does not need.
- [ ] Everything appears when it is named.
- [ ] Code and output are real, and nothing private is in them.
- [ ] It is readable on a phone at arm's length.
- [ ] `slides.py check` finds nothing to fix.

## Sources

Read on 2026-12-25.

- Garner, Alley 2013: [assertion and evidence slides and understanding](https://www.ijee.ie/articles/Vol29-6/23_ijee2791ns.pdf), and a [later study without a clear effect](https://pure.psu.edu/en/publications/high-quality-visual-evidence-on-presentation-slides-may-offset-th-2/)
- Mayer's principles, [summary with effect sizes](https://www.unh.edu/teaching-learning-resource-hub/sites/default/files/media/2023-06/itow-research-based-principles-for-designing-multimedia-instruction-mayer.pdf): leave out what does not belong (0.86), show where to look (0.70), do not repeat the voice as text
- Brame 2016: [effective educational videos](https://pmc.ncbi.nlm.nih.gov/articles/PMC5132380/)
- W3C: [contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html), [flashes](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html), [accessible presentations](https://www.w3.org/WAI/teach-advocate/accessible-presentations/)
- EBU: [R 95, safe areas](https://tech.ebu.ch/publications/r095)
