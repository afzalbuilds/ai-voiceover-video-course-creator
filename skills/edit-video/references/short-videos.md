# Short upright videos

Shorts, Reels and TikTok bring new people. They rarely teach something difficult, and they rarely sell a course directly. Their job: one surprising or useful thing, and a reason to look at the long video.

## Make one from a lesson

```bash
python3 scripts/video.py short lesson/ --scenes 3
python3 scripts/video.py short lesson/ --scenes 2-3 --square
```

The scene is laid out again for 1080 x 1920, it is not cropped. Boxes that stood side by side now stand below each other, letters get larger, and captions with the spoken word marked stand in the picture. The result is `build/short-3.mp4`. Then:

```bash
python3 scripts/video.py check lesson/build/short-3.mp4 --for shorts
```

If a slide does not fit upright, make a folder of its own for the short (`format = tall` in its `course.txt`), with a script written for it. That is usually better anyway.

## Which scene?

A scene that makes sense alone. Good: a mistake and its solution, a comparison, one command that few people know, a number that surprises, a question with its answer. Bad: "as we have seen", an introduction, a summary, anything with more than three steps.

## Build

| Time | What |
|---|---|
| first second | The most interesting picture and the most interesting sentence. No name, no hello, no logo |
| up to second 3 | What the viewer will get |
| the middle | One thing, shown. Something new in the picture every two to four seconds |
| the end | The result, then stop. If it leads back into the beginning, people watch it twice |

- 20 to 45 seconds are enough for one thing. Longer only if every second is needed.
- Speak a little faster than in a course, and leave no pauses.
- **Large:** 60 px and more for text, one line of code instead of ten. A recording of a whole screen cannot be read upright. Show a part of it, enlarged.
- **Free edges:** the apps lay names, buttons and descriptions over the lower fifth and the right edge, and something over the top. Nothing important goes there. The layouts here leave that space.
- Captions in the picture, always.
- One link to the long video. On YouTube a Short can point to a related video, which people can tap. Your channel needs the "advanced features" for that.

## Rules of the platforms

| | YouTube Shorts |
|---|---|
| Shape | upright or square. Such a video of up to three minutes becomes a Short by itself |
| Music | most songs of the Shorts library up to 90 seconds, some 60 or 30 |
| Claims | a Short longer than one minute with an active copyright claim is blocked worldwide |
| Thumbnail tests | not for Shorts |

Instagram and TikTok change their limits often, and we did not check them. Look at their help pages. Upload the file itself on every platform, not a download from another app with its watermark.

## One lesson, several shorts

Three shorts from one lesson are realistic: the surprise, the most common mistake, the one command. Publish them a few days apart, and look after two weeks at how many people went on to the long video, not only at the views.

## Sources

Read on 2026-12-25: YouTube, [three-minute Shorts](https://support.google.com/youtube/answer/15424877), [copyright claims](https://support.google.com/youtube/answer/6013276), [related video](https://support.google.com/youtube/answer/14075157), [title and thumbnail tests](https://support.google.com/youtube/answer/13861714). BBC, [subtitles on upright video](https://www.bbc.co.uk/accessibility/forproducts/guides/subtitles/). Lengths and rhythm are our own practice.
