# Thumbnails

People see it for less than a second, on a phone, as large as two stamps, between ten others. So: **one picture, three or four words, strong contrast.**

## Make one

```bash
python3 scripts/publish.py thumbnail lesson/      # the first time: writes thumbnail.html with three versions to fill in
python3 scripts/publish.py thumbnail lesson/      # then: makes the pictures, and checks them
```

You get `build/thumbnail-1.png` (3840 x 2160) and `.jpg` (1280 x 720) for each version, and **`build/thumbnails.png`: how they look on a phone, in the search and beside a video, on white and on black, with the title.** Open that one. The large picture always looks good.

```html
<section class="slide thumb side">
  <h1>Who <em>knows</em> .com?</h1>
  <svg data-icon="search"></svg>
</section>
```

| Layout | For |
|---|---|
| `thumb side` | words and one large icon or picture. With `left` the picture stands on the left |
| `thumb versus` | two things against each other, with `<b class="vs">vs</b>` between them |
| `thumb full` | a photo or screenshot over the whole picture, `<div class="words">` on it |
| `thumb face` | a person, cut out as a PNG, with words beside it. `left` works here too |
| add `dark` or `strong` | dark ground, or the accent colour |
| `<h1 class="long">` | smaller letters for longer words |

A window with one line of code or a command (`.win`) works too, if it is short. Its letters become as large as the line allows: `<div class="win"><div class="body"><p class="cmd">git reflog</p></div></div>`.

## What works

- **Words that add something to the title.** Title: "How DNS finds a website". Thumbnail: "4 questions". The same sentence twice is a wasted place.
- **At most four or five words.** The check complains above that.
- **One thing to look at.** The result, the error message, the two things that are compared, a face with a real expression.
- **Real things:** the board on your table, the graph from your program. An error message in large letters is a good picture for everybody who has it on the screen at that moment.
- **Contrast,** also in grey. Look at it from the other side of the room.
- **The lower right corner stays empty,** there stands the length of the video. The program checks that.
- **One look for a series:** same place for the words, same colours, a number for the lesson. People should recognise the next part.
- **It has to be true.** What is in the picture has to come in the video.

## What does not

A screenshot of the whole screen, five logos, small text, arrows and red circles around nothing, an open mouth that has nothing to do with the subject, a picture made by AI with a tool that does not exist like this. And clickbait: YouTube counts how long people stay, not only the clicks.

## A photo of yourself

Light from the front, plain background, look at the camera or at the words. Cut it out with the preview of macOS (Remove Background), the Photos app of Windows, or a free tool, save it as a PNG, and use `thumb face`.

## Facts

16:9, 3840 x 2160 recommended, at least 640 pixels wide, JPG or PNG, up to 50 MB. According to YouTube, 90 percent of the videos that perform best have a picture of their own. Nudity, violence and misleading pictures are against its rules.

For a course platform, the picture of the course usually has no words, because the title stands right below it. Look at the rules of the platform: Udemy does not want text in the course image.

## Sources

YouTube Help, read on 2026-12-25: [thumbnails](https://support.google.com/youtube/answer/72431), [tips](https://support.google.com/youtube/answer/12340300), [tests](https://support.google.com/youtube/answer/13861714). What works and what does not is our own practice, together with these tips. Test it with your viewers.
