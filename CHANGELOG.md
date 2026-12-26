# Changelog

## 1.1.1 (2026-12-26)

- `scan` puts a line together again when tesseract reads it in pieces. In a real recording it missed one of four hardware addresses, because "5c:" and the rest came as two lines.

## 1.1.0 (2026-12-26)

What we learned while making and uploading a course with 70 lessons.

- `scan` finds hardware addresses (MAC) and public IPv6 addresses. Addresses for examples and times of day stay out of the list. The same search watches the output that `record.py` saves and the files that `course.py pack` packs.
- New guide: a course from old recordings. Which ones are worth it, how to choose clips, and how to cover things so that the demo can still be read.
- Privacy: what a home network shows, the bookmarks bar, transparent terminals, the first second of a clip.
- Checks: does the picture prove the sentence, do the marks sit right, has a wrong claim copies in other places. The agent `video-reviewer` looks for these too.
- Udemy: what happens at the upload of a whole course, and when a lesson is exchanged.
- Voice: "cannot" instead of "can't" where it matters, cutting long takes, the daily limit of Gemini, small graphics cards.

## 1.0.0 (2026-12-26)

The first public version.

- Eight skills: make-lesson, write-script, voiceover, clone-voice, slides, screen-recording, edit-video, publish-video.
- Two reviewers: lesson-reviewer and video-reviewer.
- Eleven voice services behind one script format, with a listening test for every take.
- Slides with moving diagrams, terminals, code, charts and quizzes, as a talk, PDF, PowerPoint or video.
- Two examples: a lesson about DNS, and a deck with every slide layout.
