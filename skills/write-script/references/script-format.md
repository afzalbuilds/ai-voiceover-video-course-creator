# The script file

A lesson is a folder, and `script.md` in it holds everything that is said. It is Markdown, so it can be read on GitHub, changed in any editor and compared with older versions.

```markdown
---
title: Put a script into a container
voice: Charon
---

## It works on my machine
> Left a laptop with a green check, right a server with a red cross.

[amused, casual] It works on my machine. *Every* developer has said that, and usually right before something broke.

[friendly, clear] A container solves this. It packs your program together with everything it needs.

[pause 1]

## The Dockerfile
> Code window. Lines 1 to 3 are marked, one after another.

[patient, clear] The first line names the system we start from. Here it is {nginx|engine x}, on a small Linux.
```

## What each line means

| Line | Meaning |
|---|---|
| `## Heading` | A new scene. With slides it is the next slide. The heading becomes a chapter, it is not spoken |
| A paragraph | A step. The voice speaks it in one piece, and on the slide something may appear with it (`data-step="2"`) |
| `> text` | A note for the picture: what is shown, where a fact comes from. Not spoken, not in the captions |
| `# Heading` | The title, if there is no `title:` at the top |
| `###` and deeper | Ignored, for your own order |
| ` ``` ` blocks and `<!-- comments -->` | Ignored |

Scenes and steps are counted from 1. Step `2.3` is the third paragraph of the second scene. All tools name places like that: `voice.py redo lesson/ 2.3`.

## Inside a paragraph

| You write | Meaning |
|---|---|
| `[calm, clear]` | How it is said, until the next bracket or the end of the paragraph. `[plain]` ends it earlier |
| `[pause 1.5]` | 1.5 seconds of silence. Alone in a paragraph it stands before the next step |
| `[short pause]` `[long pause]` | A pause that the voice makes itself, where the service can |
| `[laugh]` `[chuckle]` `[giggle]` `[sigh]` `[breath]` `[exhale]` `[gasp]` `[clear throat]` `[cough]` | One sound at this place, where the service can |
| `*word*` | Stress on this word |
| `{shown\|spoken}` | The left side stands in the captions, the right side is spoken: `{nginx\|engine x}` |
| `` `word` `` | Only a sign for you, it is spoken like any word |

A direction can change in the middle of a paragraph, and often should: `[puzzled] Nothing happens? [relieved, warm] Good. That is right.` How to write good ones is in [direct-the-voice.md](../../voiceover/references/direct-the-voice.md).

## Settings at the top

Everything is optional. The same names work in `course.txt` for a whole course, and the script wins over the course.

| Name | Example | Meaning |
|---|---|---|
| `title` | `How DNS finds a website` | name of the video |
| `language` | `en`, `ur`, `zh-CN` | language of voice, captions and slides |
| `provider` `model` `voice` | `gemini`, `gemini-3.8-flash-tts`, `Charon` | who speaks |
| `style` | `friendly, clear` | direction for all sentences without an own one |
| `speed` | `1.05` | pace, where the service has such a setting |
| `lead` `tail` | `0.5`, `1.2` | seconds of silence at the start and at the end |
| `step_gap` `scene_gap` | `0.45`, `0.9` | silence between steps and between scenes |
| `lufs` | `-16` | loudness |
| `theme` | `daylight`, `night`, `chalk`, `print`, `brand.css` | look of the slides |
| `format` | `wide`, `tall`, `square` | shape of the picture |
| `music` | `music/quiet.mp3` | music under the voice |
| `fit` | `../lesson` | this is a translation, and it has to fit the pictures of that lesson |

## Files beside it

| File | For |
|---|---|
| `course.txt` | settings for all lessons, one per line: `voice = Charon`. In the lesson folder or up to three folders above |
| `pronunciation.txt` | `Kubernetes = koo-ber-net-eez`, one per line, for all lessons below it |
| `private.txt` | own names, addresses and numbers that must never be seen in a video. Keep it out of git |
| `slides.html` | the slides, one `<section>` for each scene |
| `footage.json`, `footage/` | screen recordings and camera |
| `run/` | real commands and their output |
| `takes/` | everything the voice service has delivered. Paid, so never delete it |
| `build/` | results. Can be made again at any time |

## Sizes that work

- A step: one to three sentences, 5 to 20 seconds. Below five words a voice sounds rushed, above 25 seconds the picture stands still for too long.
- A scene: 20 to 60 seconds, two to five steps.
- A sentence: up to about 20 words. `lint` warns above 28.
- 150 words are one minute at a calm pace.

## Languages without spaces, and from right to left

Chinese, Japanese and Thai are written as usual, without spaces. In Chinese and Japanese every sign counts as a word, so pictures can wait for a single one. Arabic, Persian, Urdu and Hebrew need nothing special: with `language: ur` the slides run from right to left, while code and commands stay as they are.
