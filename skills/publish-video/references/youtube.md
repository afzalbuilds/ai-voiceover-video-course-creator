# YouTube

Contents: [before the upload](#before-the-upload) · [title](#title) · [description](#description) · [chapters](#chapters) · [tags and hashtags](#tags-and-hashtags) · [AI and other questions](#ai-and-other-questions) · [end screen, cards, playlist](#end-screen-cards-playlist) · [test titles and pictures](#test-titles-and-pictures) · [what YouTube says about its algorithm](#what-youtube-says-about-its-algorithm) · [order of an upload](#order-of-an-upload) · [sources](#sources)

## Before the upload

| | Value |
|---|---|
| File | MP4, H.264, 1080p or more, 16:9, AAC 48 kHz stereo. `render` writes it like this |
| Sharper text | render with `--size 1440`: YouTube gives larger pictures more data, also for people who watch in 1080p |
| Captions | `build/lesson.srt` |
| Thumbnail | `build/thumbnail-1.png`, 3840 x 2160, up to 50 MB |
| Texts | `build/youtube.md` |

## Title

- **At most 100 letters, and the first 50 or 60 count.** The rest is cut off in most lists.
- **The words that people type stand at the beginning.** Look into the search field of YouTube: what does it suggest when you begin to type your subject?
- Say what they will be able to do, or which question is answered. "How DNS finds a website: the four questions behind every link" is better than "DNS explained".
- True. A title that promises more than the video gives brings clicks and loses people after ten seconds, and YouTube measures both.
- No capitals for whole words, one emoji at most.

Kinds that work for technical subjects:

| Kind | Example |
|---|---|
| The question itself | What happens when you press Enter? |
| The result | Your own web server in 12 minutes |
| The mistake | Why your container forgets everything |
| The comparison | Postgres or SQLite: when each one is enough |
| The number | 5 git commands that save you after a mistake |

## Description

At most 5,000 letters, no `<` and `>`. **The first two lines** are seen before "more": what will people be able to do, in the words they search for? Then:

1. what they need (versions, prior knowledge, cost);
2. links: code, documentation, your course;
3. chapters (the program adds them);
4. what AI made, music with credit, advertising;
5. two or three hashtags.

Write for people. A list of 50 search words helps nobody, and is against the rules of YouTube.

## Chapters

The first one at `0:00`, at least three, in order, each at least ten seconds long. `render` writes them from the headings of your script, so good headings pay twice. Write them so that somebody finds the place again: "Read the answer of dig", not "Part 2".

## Tags and hashtags

- **Tags:** "Not important", says YouTube, they mainly help with spelling mistakes. Five to ten are enough, 500 letters are allowed in all.
- **Hashtags:** up to three stand above the title. With more than 60, YouTube ignores all of them.

## AI and other questions

- **AI use:** a copy of your own voice, help with the script, pictures for the thumbnail and captions do not have to be declared. You have to declare realistic people, places and events that were made or changed by AI, for example somebody saying what they never said. The label does not reduce your reach or your income, says YouTube.
- **Mass production does not earn money.** Videos made after one pattern with little change ("inauthentic content") are excluded from the partner programme. An AI voice is allowed. What you add has to be yours: your knowledge, your tests, your examples.
- **Made for kids:** only the owner of the channel can answer that, and has to answer truthfully. For such videos there are no comments, cards or end screens.
- **Paid advertising:** tick the box if somebody paid you or gave you something.

## End screen, cards, playlist

- **End screen:** the last 5 to 20 seconds, with up to four elements, in videos of 25 seconds or more. Leave a calm picture for it, and say with one sentence why the next video follows. One element is stronger than four.
- **Cards:** up to five. One at the place where you mention another video.
- **Playlist:** every lesson of a series in one, in order. Somebody who finishes lesson 3 gets lesson 4.
- **A course:** a playlist can become a YouTube Course, see [course platforms](course-platforms.md#youtube-courses).
- **Pinned comment:** your question to the viewers, or the correction when something has changed.
- **From a Short** a "related video" leads to the long one. It is the only link in Shorts that can be clicked by everybody.

## Test titles and pictures

Studio on a computer has "A/B testing": up to three titles, three thumbnails, or both together. The winner is the one with the most **watch time**, not the most clicks. It takes a few days, up to two weeks. Not for Shorts, private videos and videos for kids. If you change something in between, the test stops.

- Test large differences: another idea, not another shade of blue.
- Test older videos first. They have steady viewers, and nothing can go wrong with a launch.
- Small channels often get no clear winner. Then take the one you find more honest and clearer, and go on.

## What YouTube says about its algorithm

From its help pages, because so much is told about it:

| Question | Its answer |
|---|---|
| What counts? | Whether people choose the video when it is offered, how long they stay, and whether they were satisfied (likes, surveys) |
| Search? | How well title, description and content fit the question, and which videos people stayed with for that question |
| Do I have to upload every day or week? | No. They found no connection between growth and the time between uploads |
| Does a break hurt? | They looked at thousands of channels and found no connection |
| The best time to publish? | It is not known to matter in the long run |
| Long or short? | As long as the content needs |
| Does a new title or picture help? | It can, because people react differently. Do not change what works |
| Unlisted first, then public? | Does not hurt |
| One weak video? | Does not pull the channel down by itself |

## Order of an upload

1. Upload as **private** or **unlisted.** Let it finish, higher qualities take an hour or more.
2. Title, description, thumbnail, playlist, language of the video, captions.
3. AI, advertising, kids.
4. End screen and cards.
5. Watch it on the phone. Listen to the first and last minute, press two chapters, read the captions.
6. Publish. Answer the comments of the first days.

## Sources

YouTube Help, read on 2026-12-25: [upload settings](https://support.google.com/youtube/answer/1722171), [titles and descriptions](https://support.google.com/youtube/answer/57404), [tips for titles and thumbnails](https://support.google.com/youtube/answer/12340300), [chapters](https://support.google.com/youtube/answer/9884579), [hashtags](https://support.google.com/youtube/answer/6390658), [AI label](https://support.google.com/youtube/answer/14328491), [rules for earning money](https://support.google.com/youtube/answer/1311392), [end screens](https://support.google.com/youtube/answer/6388789), [cards](https://support.google.com/youtube/answer/6140493), [A/B tests](https://support.google.com/youtube/answer/13861714), [related video](https://support.google.com/youtube/answer/14075157), [search and discovery tips](https://support.google.com/youtube/answer/11914225), [performance FAQ](https://support.google.com/youtube/answer/141805). Limits for tags: [Data API](https://developers.google.com/youtube/v3/docs/videos). Kinds of titles are our own practice.
