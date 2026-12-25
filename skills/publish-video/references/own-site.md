# Video on your own website

Contents: [three ways](#three-ways) · [a page that works](#a-page-that-works) · [hosting the video](#hosting-the-video) · [found by search engines](#found-by-search-engines) · [found by AI assistants](#found-by-ai-assistants) · [paid content](#paid-content) · [law](#law) · [sources](#sources)

## Three ways

| Way | Good | Not so good |
|---|---|---|
| **Embed YouTube** | free, plays everywhere, fast | advertising and other people's videos, viewers leave to YouTube, needs consent in the EU |
| **A video host** (Bunny Stream, Cloudflare Stream, Mux, Vimeo) | plays well on slow lines, no advertising, protection for paid content | costs per minute or per amount of data |
| **Your own server** | no third party, full control | you pay for data. Without streaming, people with slow lines wait |

A lesson of five minutes from here has about 10 to 40 MB, because slides are easy to compress. So a simple file on your server is enough for a small site. For thousands of viewers, or for camera pictures, use streaming or a host.

## A page that works

```bash
python3 scripts/publish.py page lesson/ --url https://example.com/dns/
```

`build/web/` then has a complete page without any framework: player with captions, chapters to click, the transcript, a preview picture, and the data for search engines. It works with the keyboard, in dark mode and on a phone. Copy it to your site, or take the parts you need into your own design. `--video` and `--image` are for files that lie somewhere else.

`-o` takes another folder. It has to be empty, or hold an older page of this program. A page of somebody else is never replaced. If you changed the words of your page by hand, your version is kept as `index.old.html` when you make it again.

Good things to add below the video: the code, the handout, the commands to copy, and a link to the next lesson.

## Hosting the video

**As one file:** `lesson.mp4` on any web server that can answer requests for parts (range requests), as nearly all do. The index stands at the front, so it starts at once.

**As a stream:**

```bash
python3 scripts/publish.py stream lesson/
```

`build/stream/` has the same video in several sizes, cut into pieces of four seconds (HLS), with a list, `master.m3u8`. The player takes the size that fits the line. Like the page, a stream only replaces an older stream.

- Safari and current versions of Chrome play it directly. For Firefox and older browsers the page needs [hls.js](https://github.com/video-dev/hls.js).
- Give the captions as a normal `<track>` as well. In our test, Chrome did not show the ones inside the stream.
- The server has to send `.m3u8` as `application/vnd.apple.mpegurl` and `.m4s` as `video/mp4`. If the files lie on another domain, it has to allow that (CORS).
- Put a CDN in front of it. It keeps the pieces near the viewers.

## Found by search engines

What Google asks for, in short:

1. **A page for each video,** with the video as its main content, where it can be seen without a click on something else.
2. The page can be found and is not blocked. The video lies in a `<video>` or `<iframe>` in the page.
3. **A preview picture at an address that stays the same.** The video file too, if you want key moments.
4. **Data for machines** (`VideoObject`): name, preview picture and date are required. Description, length, address of the file and chapters help. `publish.py page --url` writes all of them.
5. A title and text of its own on every page. The transcript is good text.
6. After a few days: Search Console, report "Video pages". It says which videos are indexed and why others are not.

If the video is on YouTube and on your page, Google often shows the one on YouTube. That is fine if you want viewers. If you want visitors, put more on your page: code, text, corrections.

## Found by AI assistants

They read text, not pictures. What helps: the transcript on the page and not only in the player, one clear answer near the top, headings as questions, commands and numbers as text, a date, and your name. Nobody can promise a mention.

## Paid content

A link to an MP4 can be passed on. In rising order of work:

1. A page behind a login, and addresses that expire (signed URLs). Every video host has them. Enough for most courses.
2. The name of the buyer in small letters on the PDF.
3. Real copy protection (DRM). Expensive, causes trouble for honest customers, and a screen recording defeats it.

Most teachers do better with good support and updates than with locks.

## Law

- **Embedded videos send data** about your visitors to somebody else. In the EU you usually need consent before the player loads. The address `youtube-nocookie.com` is the "privacy-enhanced mode" of YouTube: views there do not change recommendations or personal advertising. Whether that is enough without consent is disputed, so ask somebody who knows your country.
- **Imprint, privacy policy, right of withdrawal** for paid courses, VAT for digital services: rules of your country.
- **Accessibility:** in the EU many shops and services have to be accessible since June 2025 (European Accessibility Act). See [accessibility](accessibility.md).
- This is not legal advice.

## Sources

Read on 2026-12-25. Google, [video SEO](https://developers.google.com/search/docs/appearance/video), [VideoObject](https://developers.google.com/search/docs/appearance/structured-data/video). YouTube, [embedding and privacy-enhanced mode](https://support.google.com/youtube/answer/171780). The notes on browsers come from our own test with Chrome on 2026-12-25.
