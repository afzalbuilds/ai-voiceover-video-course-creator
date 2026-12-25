---
name: publish-video
description: Prepares a finished video or course for publishing on YouTube, Udemy, other course platforms, Moodle and the user's own website. Makes thumbnails in three versions with a preview at phone size, writes and checks titles, descriptions, chapters, tags and hashtags, checks a Udemy course page against its limits, builds a web page with player, captions, transcript and VideoObject data for search engines, packs SCORM courses for learning platforms, and makes HLS streams for self-hosted video. Also explains AI disclosure, A/B tests, accessibility, and how to read retention and click numbers. Use it whenever somebody wants to upload, publish or launch a video or course, needs a thumbnail, title, description, chapters or SEO for a video, asks how to host videos themselves, how to get a course into an LMS, or why a video gets few views.
---

# From a finished file to viewers

`scripts/publish.py` prepares the files and checks them. **It never uploads anything.** Uploading, publishing and answering the questions of a platform stay with the user, because they are responsible for it.

Needs Python 3.9 or newer and ffmpeg 5.1 or newer. Thumbnails also need Chrome, Edge or Chromium. Commands start in the folder of this skill, and `lesson/` stands for the user's lesson folder, which lies in their project and never inside the plugin. On Windows, write `python` in place of `python3`.

## What is asked for?

| Goal | Command | Read |
|---|---|---|
| A thumbnail | `python3 scripts/publish.py thumbnail lesson/` | [thumbnails.md](references/thumbnails.md) |
| Title, description, chapters, tags for YouTube | `python3 scripts/publish.py text lesson/` | [youtube.md](references/youtube.md) |
| A course page on Udemy | `python3 scripts/publish.py text landing.md --for udemy` | [course-platforms.md](references/course-platforms.md) |
| A course on another platform, or on YouTube | | [course-platforms.md](references/course-platforms.md) |
| A page on the user's own site | `python3 scripts/publish.py page lesson/ --url https://example.com/dns/` | [own-site.md](references/own-site.md) |
| A package for Moodle, Canvas, Blackboard, TalentLMS | `python3 scripts/publish.py scorm 01-start/ 02-names/ -o course.zip` | [course-platforms.md](references/course-platforms.md) |
| Streaming from the user's own server | `python3 scripts/publish.py stream lesson/` | [own-site.md](references/own-site.md) |
| Everybody can use it | | [accessibility.md](references/accessibility.md) |
| It is online. What now? | | [after-publishing.md](references/after-publishing.md) |

`lesson/` is a folder that `video.py render` has finished. A single video file works too, with captions of the same name beside it.

## How to work

1. **Check the video first:** `python3 ../edit-video/scripts/video.py check lesson/build/lesson.mp4 --captions lesson/build/lesson.srt --for youtube`, and scan it for private things. On YouTube a video cannot be exchanged after the upload.
2. **Title and thumbnail together,** before everything else. They decide whether somebody clicks, and together they make one promise. Write three titles and make three pictures. The video has to keep the promise in its first 30 seconds.
3. **Texts:** `publish.py text lesson/` makes a form, `publish.md`. Fill it in with what you know from the script. Never invent numbers, reviews, results or "as seen on".
4. **AI:** say truthfully what AI made. The line `ai:` in `publish.md` puts it into the description. Which platform and which law want what is in [consent and disclosure](../voiceover/references/consent-and-disclosure.md).
5. **Run the command again** and repair every `FIX`.
6. **Look at the preview** `build/thumbnails.png` yourself before you show it.
7. **Hand over:** `build/youtube.md` has every text ready to copy, and the list of what has to be clicked in YouTube Studio. Tell the user which decisions only they can take: "made for kids", visibility, date, price.

If the user asks you to upload with a tool that you have (a browser, an API), show them title, description, visibility and thumbnail before you publish, and wait for their yes. Upload as "unlisted" or "private" first, look at it, then make it public.

## What matters, in this order

1. Somebody wants this. A good video about something nobody looks for stays alone. See [plan a course](../write-script/references/plan-a-course.md).
2. Title and thumbnail tell who it is for and what they get.
3. The first 30 seconds keep the promise.
4. The rest is good enough that people stay, and look at the next one.
5. Description, chapters and captions help people and search engines.
6. Tags. YouTube itself says about them: not important.
