# Course platforms

Contents: [which one](#which-one) · [Udemy](#udemy) · [YouTube Courses](#youtube-courses) · [your own shop or academy](#your-own-shop-or-academy) · [learning platforms (LMS)](#learning-platforms-lms) · [a package for every platform](#a-package-for-every-platform) · [launch](#launch) · [sources](#sources)

## Which one

| | Udemy, Skillshare | YouTube | Teachable, Thinkific, Kajabi, Podia and others | Your own site | Moodle, Canvas, company LMS |
|---|---|---|---|---|---|
| Who brings the viewers | the platform, partly | the platform, partly | you | you | the school or company |
| Who sets the price | mostly the platform, with many sales | free, or income from ads | you | you | contract |
| Who has the addresses of the students | the platform | the platform | you | you | the school |
| Work for you | texts, review by the platform | texts | pages, payment, support | everything | one package |

Many teachers use two: YouTube to be found, and a place where the complete course is sold. Read the contract of each platform first, whether the same course may be sold somewhere else.

**The same files fit everywhere:** 1080p, 16:9, H.264, AAC on both sides, captions as `.vtt`, one video for each lesson, names that begin with a number.

## Udemy

| Rule | Value |
|---|---|
| Smallest course | 30 minutes of video and 5 lectures |
| Picture | 720p at least, 1080p better, 16:9 |
| Sound | on both sides, in step with the picture, not distracting |
| Title, subtitle | 60 and 120 letters |
| Goals | at least 4. The form takes 160 letters each |
| Description | 200 words or more. No links, no pictures, no other courses, no coupons |
| Course image | at least 750 x 422 pixels, without text. The app cuts the edges |
| Promo video | one, two minutes or less |
| Captions | `.vtt` |

We know the limits of the form (160 letters, 200 words) from using it. The help pages of Udemy do not open for programs, the other values were read through a search engine. Look at the form itself before you publish.

**AI voice:** Udemy accepts narration made by AI when it is clear and natural and the pictures are relevant and change with it. It wants to be told about AI in the description of the course, and does not accept courses that were made entirely by AI. A sentence that fits: "This course contains the use of artificial intelligence. The narration is an AI copy of my own voice." More in [consent and disclosure](../../voiceover/references/consent-and-disclosure.md).

**Course page**

```bash
python3 scripts/publish.py text landing.md --for udemy     # the first time it writes a form, then it checks what you filled in
```

- **Goals** begin with a verb and say what people can do: "Set up a broker that only known devices can use". Not "Understand security".
- **Requirements** honestly, also cost: "A computer. A board for about 10 dollars, or the free simulator". Wrong expectations are the most common reason for bad reviews.
- **Audience:** who it is for, and who will be bored.
- **Description:** their problem, what they will have at the end, how the course works, what is in it, who you are. Short paragraphs.

**Before you send it in**

- [ ] The free "Test Video" of Udemy: send one lesson for feedback before you make 40. Look and sound are judged there.
- [ ] The first section can be used at once, and has a result.
- [ ] A quiz or an exercise in every section.
- [ ] Preview lessons are the best ones, not the hello.
- [ ] Every file and link works in a private window.

**When you change a course that is online:** keep a copy of all lessons and captions before. Exchange lesson by lesson, and check each one a day later, also its captions. Tell the students what is new.

**What we learned from an upload** (70 lessons, 16 quizzes and a practice test, December 2026, own practice):

- **A free course may hold two hours of video.** The lessons above that could not be published until the course had a price. After that each of them needed its own click on "Publish".
- **A new video deletes the captions of the old one.** Whoever exchanges a lesson uploads the `.vtt` again, then counts: as many captions as lessons?
- **"The instructor is updating content"** stands in the view of the students for some minutes after an exchange. Wait, then play the corrected place.
- **Load the page again** after the upload, and compare title, file and length of every lesson with your list. What the form shows before that is only what you typed.
- **Play some lessons in the view of the students:** the first, the last, and all with screen recordings. Set the quality to 1080p yourself, the player sometimes starts lower.
- **A practice test** can be uploaded as a CSV file. Read it and all quizzes again afterwards, on the platform.
- **Some points in the list on the left** are only ticked when you have opened them once.
- **If AI also wrote the quizzes,** the sentence about AI in the description names them too.
- **When an agent uploads for you** through a browser, a caption file needs the type `text/vtt`, or Udemy only says "An error occurred". The last button, "Submit for Review", belongs to you.

**What do people look for?** Udemy has "Marketplace Insights" for teachers whose course has enough good reviews. It shows demand, number of courses and typical income for a subject. Without access: look at the best courses of your subject, read their three-star reviews, and write down what people miss.

## YouTube Courses

A course on YouTube is a playlist with extras: a place in the course area, progress, and PDF files to work with.

- It needs a channel with the advanced features, at least three videos, only your own, none twice, and nothing with an age limit. It has to teach something.
- Studio on a computer: Create, New course. Or Content, Playlists, menu of the playlist, Set as course.
- Up to five PDF files for each video, from your Google Drive, shared with "anyone with the link". `slides.py pdf lesson/ --notes` makes a handout.
- Good headings, the right order, and one clear sentence: what can people do after it?

## Your own shop or academy

Teachable, Thinkific, Kajabi, Podia, LearnWorlds, Gumroad, or WordPress with LearnDash, Tutor or Sensei. Before you pay, ask:

1. Fees: per month, per sale, for payment?
2. Do I get all data out: students, progress, texts?
3. Captions as a file? Chapters? Speed? Download for the train?
4. Largest file? For Kajabi, for example, 4 GB, with 1080p and 5 to 10 Mbit/s as its advice. A lesson from here has much less.
5. Who does VAT and invoices?
6. Quizzes, certificates, comments?

Give them: videos, `.vtt`, thumbnail, PDF, code as a zip, and the texts from `landing.md`.

## Learning platforms (LMS)

```bash
python3 scripts/publish.py scorm 01-start/ 02-names/ 03-records/ --title "DNS in one hour" --id dns-course -o dns-course.zip
```

The zip is a SCORM 1.2 package. Moodle, Canvas, Blackboard, TalentLMS and most company platforms take it: "Add activity, SCORM package", or "Import". Inside is every lesson with video, captions, chapters and transcript. The platform learns who has finished: a lesson counts after 90 percent was watched, and people continue where they stopped.

- `--id` keeps the same name for a new version, so that it replaces the old one.
- Large videos make large packages. If the platform has a limit, make one package for each section.
- **Try it in a test course first,** with a student account. Every platform behaves a little differently. We tested the package against a stand-in for a platform, not inside every product.
- SCORM 1.2 is old and works nearly everywhere. If the customer asks for SCORM 2004, xAPI or cmi5, ask what they want to measure: often "finished" and "points" are enough, and 1.2 has them.

## A package for every platform

```text
my-course/
  01-section/
    0101-what-you-will-build.mp4
    0101-what-you-will-build.vtt
    0101-handout.pdf
  materials/     code, cheat sheet, exercises
  page/          landing.md, image without text, promo video
  licences/      proof for music, pictures, fonts, consent for voices
  sources/       scripts, slides, recordings, takes
```

Keep `sources/`. In a year you will want to change one sentence.

## Launch

- **First ten people:** give it to them for free, watch them work, repair what stops them. Then ask for an honest review. Never write or buy reviews, platforms delete courses for that, and it is against the law in many countries.
- **One free lesson that is complete,** on YouTube, with a link to the course.
- **Answer every question of the first weeks** within a day. The answers are your list for the next version.
- **Say what is new** when you change something, with a date.

## Sources

Read on 2026-12-25. YouTube, [create a course](https://support.google.com/youtube/answer/15128409). Read through a search engine, because the pages do not open for programs: Udemy, [video standards](https://support.udemy.com/hc/articles/229232767-Video-Standards), [course image](https://support.udemy.com/hc/articles/229232347), [rules for the course page](https://support.udemy.com/hc/articles/229233007-Course-Landing-Page-Rules-and-Guidelines), [goals](https://support.udemy.com/hc/articles/229604888-Adding-Course-Goals), [description](https://support.udemy.com/hc/articles/229232407-Course-Description-Quality-Standards), [promo video](https://teach.udemy.com/publishing/promo-video/), [Marketplace Insights](https://teach.udemy.com/course-creation/choose-your-course-topic/), [AI in courses](https://support.udemy.com/hc/en-us/articles/30999984483607-Course-Quality-Checklist-Use-of-AI), [announcement on AI](https://community.udemy.com/en/discussion/161910/ai-policy-clarification-course-quality-standards-and-new-disclosure-requirements). Kajabi, [file size](https://help.kajabi.com/articles/products/courses/what-is-the-maximum-video-file-size). Skillshare, [length of a class](https://help.skillshare.com/hc/articles/4416700661517). SCORM: [Thinkific](https://www.thinkific.com/blog/what-is-scorm/), [iSpring](https://www.ispringsolutions.com/blog/scorm).
