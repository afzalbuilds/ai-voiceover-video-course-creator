# The slide file

Contents: [the idea](#the-idea) · [when things appear](#when-things-appear) · [layouts](#layouts) · [diagrams](#diagrams-boxes-arrows-packets) · [terminal and code](#terminal-and-code) · [numbers, bars, tables](#numbers-bars-tables) · [pictures and recordings](#pictures-screen-recordings-camera) · [other shapes and languages](#other-shapes-and-languages) · [your own look](#your-own-look) · [live keys](#live-keys) · [when the check complains](#when-the-check-complains)

## The idea

`slides.html` holds one `<section class="slide">` for every scene of `script.md`, in the same order. Nothing else: no head, no scripts, no styles. `slides.py build` adds those and makes one page that works as a live talk, as a page that plays with the narration, as a PDF, as PowerPoint, and picture by picture as a video. One animation engine does all of it, so what you see in the browser is what stands in the video.

```html
<section class="slide split">
  <div class="text">
    <h2>Names for people, numbers for computers</h2>
    <p data-step="2">The network only knows addresses.</p>
  </div>
  <div class="picture">
    <div class="node" data-icon="server" data-step="2" data-word="number">104.20.23.154</div>
  </div>
</section>
```

The picture is 1920 x 1080. All sizes are pixels of that picture. Letters grow by themselves when a slide has few words and enough room: lists, cards, answers and tables up to 1.3 times, windows with code up to 56 px. They never get smaller than the normal size of 40 px: if something does not fit, there is too much of it.

A deck without `script.md` works too. Then the words for the speaker stand in `<aside class="notes">` in each section, one paragraph for each step.

## When things appear

| Attribute | Meaning |
|---|---|
| `data-step="2"` | appears with step 2 of the scene (the second paragraph in the script) |
| `data-word="number"` | appears when this word is spoken. `"number#2"` is the second time. A few words are possible: `"root servers"` |
| `data-after="0.6"` | that many seconds later |
| `data-out="3"` | disappears at step 3 |
| `data-dim="3"` | turns pale at step 3, when something else becomes important |
| nothing | is there from the beginning |

How things move is chosen by what they are. If you want something else, add one class: `rise` (default for text), `fade`, `pop`, `grow` (from the side), `up` (from below), `wipe`, `draw` (a line that draws itself), `still` (no movement). Every movement ends within a second. There are no endless ones, because the video is made picture by picture.

Live, each step is one key press. With a narration, the spoken words are the clock.

## Layouts

`<section class="slide LAYOUT">`. Without a layout, a slide is a heading and one large thing below it.

| Layout | Inside | For |
|---|---|---|
| `title` | `.text` with `h1` and `p.lead`, and `.picture`. `title alone`: only text | the first slide |
| `split` | `.text` and `.picture`. `split wide-picture`: more room for the picture | most explanations |
| `say` | one `h1` or `h2`, with `<mark data-step="2">` on what counts | one sentence that matters |
| `compare` | `h2` and two `.card`, with `good` or `bad` if one is better. `style="--columns:3"` for three | this or that |
| `steps` | `h2` and `.row` with a `div` for each step, numbered by themselves | an order |
| `number` | `.big` and a block of text | one number |
| `photo` | one `img` over everything and `.caption` | a real photo |
| `quiz` | `h2`, `.options` with `button.option`, `.why` | a question |
| `recap` | `h2` and `ul.points` | the end |
| `screen` | `.shot`, a recording. `screen split`: with text beside it | showing software |

Lists are `<ul class="points">` or `<ol class="points">`. With `data-icon="lock"` on an `li`, an icon replaces the dot. A source goes into `<p class="cite">` at the bottom.

**A question with an answer.** The answers are there from the start, the right one lights up at the step in `data-answer`:

```html
<section class="slide quiz" data-answer="2">
  <h2>We stop the container and start it again. Where is our file?</h2>
  <div class="options">
    <button class="option"><b>Gone</b>Every start is a fresh one</button>
    <button class="option" data-right><b>Still there</b>Stopping keeps the files</button>
    <button class="option"><b>In the image</b>It was written back</button>
  </div>
  <div><i class="timer" data-step="2"></i><p class="why" data-step="2">Only deleting the container removes them.</p></div>
</section>
```

`.timer` is a bar that fills during the pause for thinking (`[pause 3]` in the script). Live, people can click an answer.

## Diagrams: boxes, arrows, packets

Boxes are `.node` with an icon and a `data-id`. They stand in a `.flow` (a row, `flow down` for a column) or in a `.map` (a grid). Arrows are drawn from box to box after the layout is finished, so you never write coordinates.

```html
<section class="slide">
  <h2>What travels, and what comes back</h2>
  <div class="map" style="--columns:2;--gap:0px 420px">
    <div class="node" data-id="phone" data-icon="phone">Phone</div>
    <div class="node strong" data-id="api" data-icon="cloud">API<small>on our server</small></div>
    <i class="link" data-from="phone" data-to="api" data-shift="28" data-label="request" data-step="1"></i>
    <i class="link good" data-from="api" data-to="phone" data-shift="28" data-label="answer" data-step="2" data-packet="200 OK"></i>
  </div>
</section>
```

| Part | Meaning |
|---|---|
| `.node` | a box. `strong` in the accent colour, `side` with the icon beside the text, `bare` without a frame, `at` for a free place with `style="left:..;top:.."` |
| `small` inside | a second line |
| `.zone` with `<span class="name">` | a dashed frame around boxes: a network, a server |
| `--columns` `--gap` `--gap-down` `--icon` | columns of a map, distance, size of the icons, as `style` on the parent |
| `<i class="link" data-from data-to>` | an arrow. `good`, `bad`, `accent` or `quiet` for the colour, `dashed`, `plain` without a tip, `both` with two tips |
| `data-label="request"` | text at the arrow, `\|` starts a new line |
| `data-shift="28"` | moves the arrow aside, so that there and back do not lie on each other |
| `data-bend="80"` | a curve |
| `data-packet="200 OK"` | something travels along the arrow. Empty: a dot |
| `<i class="packet lost" ...>` | a packet that does not arrive |

`slides.py icons` lists 99 icons, `slides.py icons mail` finds one. `data-icon="lock"` works on boxes, list items, answers and an empty `<svg>`. With `data-act="2"` an icon moves once at step 2: a bell rings, a lock closes.

For everything else, write your own `<svg>`. `class="draw"` on a path lets it draw itself.

## Terminal and code

```html
<section class="slide">
  <h2>Ask for the address yourself</h2>
  <div class="win"><div class="bar">Terminal</div><div class="body">
    <p class="cmd" data-step="1" data-word="dig">dig +short example.com</p>
    <p class="out" data-step="2">104.20.23.154</p>
  </div></div>
</section>
```

- `p.cmd` types itself, `p.out` follows line by line. The next command waits until the output is there.
- `windows`, `powershell`, `python` or `root` on `.win` change the prompt. `style="--prompt:''"` removes it.
- **Real output:** `<p class="out" data-file="run/dig.txt"></p>` takes the lines from a file, `data-lines="2-6"` only some of them. `record.py run` of the skill `screen-recording` makes such files from commands that really ran.
- The letters in a window are as large as its longest line and its height allow, between 30 and 56 px. `style="--code:40px"` on `.win` fixes the size, for example to keep it the same on two slides in a row.
- Output that is longer than the window goes on in the next line, as in a real terminal. Commands and code do not: `check` tells you, and you break them at a good place.

```html
<section class="slide">
  <h2>Three parts of one function</h2>
  <div class="win"><div class="bar">hello.py</div>
    <pre class="code" data-lang="python" data-numbers data-mark="1:1 2:3-4 3:all">import sys

def greet(name):
    return f"Hello, {name}!"</pre></div>
</section>
```

- `data-lang` gives colours: python, js, ts, go, rust, java, c, bash, yaml, sql, html and most others. `text` for none.
- `data-mark="1:1 2:3-4 3:all"` means: at step 1 line 1 is bright, at step 2 lines 3 and 4, at step 3 everything. The rest turns pale. This is the best way to talk about code.
- `data-file="code/hello.py" data-lines="10-24"` on an empty `pre` shows a real file. The slide is then never older than the code.
- `<` and `&` in code are written `&lt;` and `&amp;`. In files they stay as they are.
- `p.add` and `p.del` mark new and removed lines.

## Numbers, bars, tables

```html
<section class="slide number">
  <div class="big"><span class="count" data-to="42" data-step="1">42</span><small>ms</small></div>
  <div><h2>One question to the server</h2><p class="lead" data-step="2">Before the cache: 1,240</p></div>
  <p class="cite">Own measurement, median of 20 runs</p>
</section>
<section class="slide">
  <h2>The new index answers eight times faster</h2>
  <div class="bars">
    <p style="--v:100" data-step="1"><b>No index</b><i></i><span>1,240 ms</span></p>
    <p class="now" style="--v:12" data-step="2"><b>Two columns</b><i></i><span>148 ms</span></p>
  </div>
</section>
```

- `.count` counts up. `data-from="10"` starts there, `data-plain` writes no commas (for years), `data-long="2"` takes two seconds.
- `--v` is the length in percent of the longest bar. Always start at zero.
- Tables are ordinary tables, `class="num"` for columns with numbers, `data-step` on a `tr`.

## Pictures, screen recordings, camera

- `<img src="img/board.jpg" alt="A blue circuit board">`, with a path from the lesson folder. It is packed into the page.
- A recording is named in `footage.json`, and the slide says only where it stands:

```html
<section class="slide screen">
  <h2>The settings page</h2>
  <div class="shot" data-clip="settings">
    <i class="ring" style="left:12%;top:30%;width:24%;height:9%" data-step="2"></i>
    <b class="tag" style="left:40%;top:30%" data-step="2">This one</b>
  </div>
</section>
```

`.ring` and `.tag` are placed in percent of the recording and move with its zoom. `<div class="cam" data-clip="me"></div>` puts your camera into a round window at the lower right, `left`, `top` and `square` change that. Everything about `footage.json` is in the skill `edit-video`.

## Other shapes and languages

- `<!-- format: tall -->` (1080 x 1920) or `square`, or `format: tall` in the script. Rows turn into columns, sizes grow, and the areas where apps draw their buttons stay free. A slide for a wide picture usually works, but look at it.
- `<!-- language: ur -->` or `language: ur` in the script. Arabic, Persian, Urdu and Hebrew run from right to left, with fonts of the computer that fit the script. Code, commands and arrows between boxes follow correctly.

## Your own look

Four themes: `daylight` (light and calm), `night` (dark), `chalk` (dark green, with a serif for headings), `print` (black on white, hard edges). Name one with `theme: night` in the script or in `course.txt`.

```bash
python3 scripts/slides.py theme --accent '#0A7D5A' -o brand.css
```

makes a theme from your colour, light or with `--dark`, and changes the colour as little as needed to stay readable. Write `theme = brand.css` into `course.txt`. The file is short, so edit it: colours, fonts, corners, shadows. A font of your own is added with `@font-face` and a path beside the file, or by its name if it is installed on this computer. Small changes for one deck go into a `<style>` at the top of `slides.html`.

## Live keys

`slides.py build talk/` makes `build/slides.html`. Open it in a browser:

| Key | Does |
|---|---|
| `→`, space, Enter, a click, a swipe to the left | next step |
| `←`, a click on the left edge, a swipe to the right | back |
| Page down, Page up, `↓`, `↑` | next or previous slide |
| `3` Enter | go to slide 3 |
| `N` | notes, clock and next slide in a second window |
| `P` | play with the narration |
| `F` `B` `M` | full screen, black, list of all slides |

`--portable` puts the narration into the page too, so that you can send one file.

Two things for readers and for live talks only, they are never in a video: `data-more="One extra fact."` on any element puts a small plus sign beside it, and a click opens the fact. An element with `class="live-only"` is seen only in the browser, for example a link.

## When the check complains

`slides.py check` looks at every slide the way a strict colleague would: texts outside the picture or on top of each other, letters below 28 px, weak contrast (measured on the picture), lines that are cut off, too many words, sentences that the voice reads out word for word, things that can be seen before their step, words that are never spoken, and long stretches where nothing changes.

`FIX` has to be repaired. `LOOK` is a question: look at the slide and decide. The usual repair is less text, or two slides. Smaller letters are never the repair.
