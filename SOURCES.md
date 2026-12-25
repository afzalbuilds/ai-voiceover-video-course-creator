# Sources

Every guide in `skills/*/references` ends with its own links. This page lists the most important ones by subject, and says how the facts were checked.

## How the facts were checked

- **Voice services:** the official API pages, price pages and limits, read on 25 December 2026. What could be tried was tried, the README says [what was tested](README.md#what-was-tested). Where the documentation and the real answer were different, the guide has the real answer.
- **YouTube, Google, W3C, EBU, BBC, Netflix:** the official pages, read on the same day.
- **Udemy, Skillshare and Thinkific:** their help pages do not open for programs. The rules were read through a search engine that quotes these pages. Look at the page itself before you rely on a number.
- **Law:** the text of the law where it was available, otherwise the pages of law firms and authorities. A summary for creators, not legal advice.
- **Studies:** the paper itself. Where only a summary could be read, the guide says so.
- **Own practice:** some numbers come from making lessons and courses. The guides mark them as own practice.

Prices, limits and rules change. If you find something old, please open an issue with a link to the official page.

## Voices

| Subject | Pages |
|---|---|
| ElevenLabs | [models](https://elevenlabs.io/docs/overview/models), [Eleven v4](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/eleven-v4), [best practices](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices), [API prices](https://elevenlabs.io/pricing/api) |
| Google Gemini | [speech generation](https://aistudio.google.com/docs/speech-generation), [voice replication](https://aistudio.google.com/docs/voice-replication), [batch](https://aistudio.google.com/docs/batch-api), [prices](https://aistudio.google.com/docs/pricing) |
| OpenRouter | [text to speech](https://openrouter.ai/docs/guides/overview/multimodal/tts), [speech models with prices](https://openrouter.ai/models?output_modalities=speech) |
| Fish Audio | [S3 Pro](https://docs.fish.audio/developer-guide/models-pricing/models/s3-pro), [emotions](https://docs.fish.audio/developer-guide/core-features/emotions), [prices and limits](https://docs.fish.audio/developer-guide/models-pricing/pricing-and-rate-limits) |
| MiniMax | [text to speech](https://platform.minimax.io/docs/api-reference/speech-t2a-http), [cloning](https://platform.minimax.io/docs/guides/speech-voice-clone), [prices](https://platform.minimax.io/docs/guides/pricing) |
| Cartesia | [Sonic 3.6](https://docs.cartesia.ai/build-with-cartesia/tts-models/latest), [volume, speed and emotion](https://docs.cartesia.ai/build-with-cartesia/capability-guides/volume-speed-emotion), [plans](https://cartesia.ai/pricing) |
| HeyGen | [HeyGen Voice](https://developers.heygen.com/docs/models/heygen-voice), [audio tags](https://developers.heygen.com/docs/voices/heygen-voice-audio-tags), [instant clone](https://developers.heygen.com/docs/voices/heygen-voice-instant-clone) |
| Inworld | [models](https://docs.inworld.ai/tts/tts-models), [steering](https://docs.inworld.ai/tts/capabilities/steering), [prices](https://inworld.ai/pricing) |
| Microsoft Azure | [HD voices](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/high-definition-voices) |
| OpenAI | [text to speech](https://developers.openai.com/api/docs/guides/text-to-speech), [models that close](https://developers.openai.com/api/docs/deprecations) |
| Local models | [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), [Chatterbox](https://github.com/resemble-ai/chatterbox), [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS), [VoxCPM2](https://huggingface.co/openbmb/VoxCPM2), and more in the [guide](skills/voiceover/references/local-models.md) |

## Teaching with video

- [Brame 2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC5132380/), effective educational videos: a review with practical advice.
- [Guo, Kim and Rubin 2014](https://up.csail.mit.edu/other-pubs/las2014-pguo-engagement.pdf), what people watch and where they stop, from 6.9 million sessions.
- [Mayer's principles with effect sizes](https://www.unh.edu/teaching-learning-resource-hub/sites/default/files/media/2023-06/itow-research-based-principles-for-designing-multimedia-instruction-mayer.pdf), a summary by the University of New Hampshire.
- Headings that are sentences: [one study in favour](https://www.ijee.ie/articles/Vol29-6/23_ijee2791ns.pdf), and [a later one without a clear effect](https://pure.psu.edu/en/publications/high-quality-visual-evidence-on-presentation-slides-may-offset-th-2/).
- [Learning objectives](https://www.cmu.edu/teaching/designteach/design/learningobjectives.html), Carnegie Mellon University.
- [Why questions help people remember](https://www.retrievalpractice.org/why-it-works), and [rules for writing them](https://bookdown.org/stefanmosjos/manualesitems/_book/haladyna-2002.html).

## Pictures, sound, captions, accessibility

- W3C: [contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html), [flashes](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html), [background sound](https://www.w3.org/WAI/WCAG22/Understanding/low-or-no-background-audio.html), [captions](https://www.w3.org/WAI/media/av/captions/), [transcripts](https://www.w3.org/WAI/media/av/transcripts/), [description of what is seen](https://www.w3.org/WAI/media/av/description/), [presentations](https://www.w3.org/WAI/teach-advocate/accessible-presentations/).
- Captions: [Netflix](https://partnerhelp.netflixstudios.com/hc/en-us/articles/217350977-English-USA-Timed-Text-Style-Guide) and [BBC](https://www.bbc.co.uk/accessibility/forproducts/guides/subtitles/).
- Loudness: [EBU R 128](https://tech.ebu.ch/docs/r/r128v4_0.pdf), [AES TD1008, summary](https://productionadvice.co.uk/td1008/), [Apple Podcasts](https://podcasters.apple.com/support/893-audio-requirements).
- Safe areas: [EBU R 95](https://tech.ebu.ch/publications/r095).
- Why blur and pixels do not hide a password: [Bishop Fox](https://bishopfox.com/blog/unredacter-tool-never-pixelation).
- Music: [Creative Commons licences](https://creativecommons.org/share-your-work/cclicenses/), [YouTube Audio Library](https://support.google.com/youtube/answer/3376882).
- The [European Accessibility Act](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32019L0882).

## Publishing

- YouTube: [upload settings](https://support.google.com/youtube/answer/1722171), [titles and descriptions](https://support.google.com/youtube/answer/57404), [chapters](https://support.google.com/youtube/answer/9884579), [thumbnails](https://support.google.com/youtube/answer/72431), [AI label](https://support.google.com/youtube/answer/14328491), [rules for earning money](https://support.google.com/youtube/answer/1311392), [retention](https://support.google.com/youtube/answer/9314415), [Shorts](https://support.google.com/youtube/answer/15424877), [courses](https://support.google.com/youtube/answer/15128409).
- Udemy: [video standards](https://support.udemy.com/hc/articles/229232767-Video-Standards), [course page](https://support.udemy.com/hc/articles/229233007-Course-Landing-Page-Rules-and-Guidelines), [course image](https://support.udemy.com/hc/articles/229232347), [AI in courses](https://support.udemy.com/hc/en-us/articles/30999984483607-Course-Quality-Checklist-Use-of-AI).
- Google Search: [video SEO](https://developers.google.com/search/docs/appearance/video), [VideoObject](https://developers.google.com/search/docs/appearance/structured-data/video).
- SCORM: [Thinkific](https://www.thinkific.com/blog/what-is-scorm/), [iSpring](https://www.ispringsolutions.com/blog/scorm).

## Consent and disclosure

- European Union: [AI Act, Article 50](https://artificialintelligenceact.eu/article/50/), [GDPR, Article 4](https://gdpr-info.eu/art-4-gdpr/) and [Article 9](https://gdpr-info.eu/art-9-gdpr/).
- USA: [California](https://www.gov.ca.gov/2024/09/17/governor-newsom-signs-bills-to-protect-digital-likeness-of-performers/), [Tennessee](https://www.hklaw.com/en/insights/publications/2024/04/first-of-its-kind-ai-law-addresses-deep-fakes-and-voice-clones), [New York](https://www.cooley.com/news/insight/2026/2026-01-29-new-york-enacts-synthetic-performer-disclosure-law-for-advertisements-including-those-using-generative-ai), [calls with AI voices](https://docs.fcc.gov/public/attachments/FCC-24-17A4.pdf).

The details are in [consent and disclosure](skills/voiceover/references/consent-and-disclosure.md).

## Recording the screen

- [Recording a great coding screencast](https://dev.to/egghead/recording-a-great-coding-screencast-g35), egghead.
- [Technical screencasts, presentations and remote meetings](https://www.hanselman.com/blog/The2020GuideToCreatingQualityTechnicalScreencastsPresentationsAndRemoteMeetings.aspx), Scott Hanselman.
- [Hybrid MP4](https://obsproject.com/blog/obs-studio-hybrid-mp4), OBS Studio.

## Other open source tools you may like

This project contains no code from them. They solve parts of the same problem in another way.

| Tool | For |
|---|---|
| [Remotion](https://github.com/remotion-dev/remotion) | videos written in React. It has its own licence, larger companies pay |
| [Motion Canvas](https://github.com/motion-canvas/motion-canvas), [Manim](https://github.com/ManimCommunity/manim) | drawn explanations written in TypeScript or Python |
| [Slidev](https://github.com/slidevjs/slidev), [reveal.js](https://github.com/hakimel/reveal.js), [Marp](https://github.com/marp-team/marp) | slides from Markdown and HTML |
| [VHS](https://github.com/charmbracelet/vhs), [asciinema](https://github.com/asciinema/asciinema) | recordings of a terminal |
| [auto-editor](https://github.com/WyattBlue/auto-editor) | cutting silence |
| [whisper.cpp](https://github.com/ggml-org/whisper.cpp), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [WhisperX](https://github.com/m-bain/whisperX) | speech recognition and word times |
| [OBS Studio](https://github.com/obsproject/obs-studio) | recording the screen |
