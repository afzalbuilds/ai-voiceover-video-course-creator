# Video Course Creator

This extension makes technical videos, presentations and online courses. The instructions are in its skills. Activate the matching skill first, it names the commands and what the user decides:

- `make-lesson`: the whole way from an idea, an article or a repository to a finished video, and courses with many lessons.
- `write-script`: scripts for the ear, course outlines, quizzes, exercises.
- `voiceover`: narration with an AI voice, a cloned voice or the user's own recording, with emotion for each sentence.
- `clone-voice`: a voice from a short recording, with consent.
- `slides`: animated slides and presentations, PDF, PowerPoint.
- `screen-recording`: written browser demos and real output of commands.
- `edit-video`: render, cut, zoom, hide private data, sound, captions, Shorts, final check.
- `publish-video`: thumbnails, titles, descriptions, chapters, course pages, SCORM, streaming.

The programs are Python files in `skills/*/scripts`. They need Python 3.9 or newer, ffmpeg 5.1 or newer, and Chrome, Edge or Chromium, and no packages. `python3 skills/make-lesson/scripts/course.py doctor` shows what is missing.

Three rules: tell the user the price before you order more than a test from a paid voice service. Never ask for a key in the chat. Clone only the user's own voice, or one whose owner agreed in writing.
