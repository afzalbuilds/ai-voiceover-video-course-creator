# Whose voice, and who has to know

Cloned voices are normal in courses and videos, and there are two duties that come with them: **ask the person**, and **do not mislead the audience**. This page says what to do in practice, then what platforms and laws ask for. It is a summary of public sources and no legal advice. If money or a well-known person is involved, ask a lawyer in your country.

- [What to do](#what-to-do)
- [A consent note](#a-consent-note)
- [What to tell the audience](#what-to-tell-the-audience)
- [What the platforms ask for](#what-the-platforms-ask-for)
- [What the laws ask for](#what-the-laws-ask-for)
- [Keeping a cloned voice safe](#keeping-a-cloned-voice-safe)

## What to do

| Voice | Allowed? |
|---|---|
| Your own | Yes. Read the terms of the service for the commercial use of your plan |
| A colleague, a hired speaker, a guest | Only with a written yes to this use. A recording session is no permission to clone |
| Somebody who left the company, or a deceased person | Not without the person or the heirs in writing |
| A celebrity, a politician, another YouTuber, a film voice | No. Also not "as a joke", and not with a similar voice made from a description |
| A child | No |
| A library voice of the service | Yes, within the terms of the service. Read them again before you use it in advertising |

`voice.py clone` asks for `--i-have-consent`. It is a reminder, not a check. If somebody asks an assistant to clone a voice that is not theirs, the right answer is to ask for the consent first and to stop without it.

## A consent note

Keep it with the sample, signed or as a recorded sentence, and make it **specific**: what the voice may say, where, and until when. Vague notes are the ones that fail.

```
I, [name], allow [company or person] to make an AI copy of my voice from the
recordings of [date], and to use it for: [the course "...", its updates and its
translations into ...] on [platforms].

Not allowed: advertising, political or medical statements, anything outside
these lessons, passing the voice on to others.

I can listen to every lesson before it is published. I can take this permission
back at any time. Then no new lessons are made, and the voice is deleted from
[service] within [14] days. Lessons that are already published [stay / are removed].

Payment: [...]        Date, name, signature: [...]
```

Some services want the speaker to read a sentence of their own: Google does for Gemini (`voice.py consent` prints it), Speechify, Murf and ElevenLabs professional clones have similar steps.

## What to tell the audience

Say it once, simply, where people decide whether to watch or buy. It costs nothing, and it is much worse when a student finds out alone.

| Where | Text you can take |
|---|---|
| Course description | "The narration is an AI copy of my own voice. I wrote and checked every lesson myself." |
| Video description | "Narrated with an AI copy of my voice." |
| Translated track | "This translation and its voice were made with AI. Please report mistakes to ..." |
| Library voice | "Narrated with an AI voice." |

Only write what is true. If AI also wrote the script or drew the pictures, say so.

## What the platforms ask for

**YouTube.** A clone of your own voice for a voice-over or a dub, and AI help with scripts, titles, thumbnails or captions, need no label. You have to answer "AI use" under Attributes with Yes when realistic content shows a real person saying or doing something they did not, changes a real event or place, or shows a realistic scene that never happened. AI music as the main content counts too. YouTube may add a label by itself. A label does not reduce the reach ([YouTube](https://support.google.com/youtube/answer/14328491)). Something else is the rule for earning money: mass-produced or repetitive videos are "inauthentic content" and are not paid, with or without a real voice ([YouTube](https://support.google.com/youtube/answer/1311392)).

**Udemy.** AI narration is accepted when it is clear, but the course description has to say that AI was used, and a course made entirely by AI is not accepted ([announcement](https://community.udemy.com/en/discussion/161910/ai-policy-clarification-course-quality-standards-and-new-disclosure-requirements), [narration](https://community.udemy.com/en/discussion/164454/ai-generated-voiceovers-in-udemy-courses-for-narration)).

**Your own site or learning platform.** Nobody checks, the laws below still count.

## What the laws ask for

Read on 2026-12-25 from official pages and law firms. Laws change, and most of these are young.

| Where | What | Source |
|---|---|---|
| European Union | AI Act, Article 50, in force since 2 August 2026: whoever publishes a deepfake has to say that it was made or changed by AI. Providers have to mark the output of their models in a machine-readable way | [text](https://artificialintelligenceact.eu/article/50/) |
| European Union | GDPR: the recording of a person who can be recognised is personal data. If it is processed to identify the person, the stricter rules for biometric data count | [Article 4](https://gdpr-info.eu/art-4-gdpr/), [Article 9](https://gdpr-info.eu/art-9-gdpr/) |
| California | AB 2602: a contract that allows a digital copy of a voice without describing the uses reasonably specifically cannot be enforced. AB 1836: copies of deceased personalities need consent. Both since 1 January 2025 | [Governor](https://www.gov.ca.gov/2024/09/17/governor-newsom-signs-bills-to-protect-digital-likeness-of-performers/), [Skadden](https://skadden.com/insights/publications/2024/09/california-enacts-host-of-ai-related-bills) |
| Tennessee | ELVIS Act, since 1 July 2024: a person's voice is protected, imitations included | [Holland & Knight](https://www.hklaw.com/en/insights/publications/2024/04/first-of-its-kind-ai-law-addresses-deep-fakes-and-voice-clones) |
| New York | Since 9 June 2026, advertising with a "synthetic performer" needs a clear notice. Audio-only advertising is excluded | [Cooley](https://www.cooley.com/news/insight/2026/2026-01-29-new-york-enacts-synthetic-performer-disclosure-law-for-advertisements-including-those-using-generative-ai) |
| USA, telephone | An AI voice counts as an artificial voice. Calls with it need the consent of the person who is called | [FCC](https://docs.fcc.gov/public/attachments/FCC-24-17A4.pdf) |
| USA, all states | The NO FAKES Act passed a Senate committee in June 2026. It is not a law yet | [Senate](https://www.blackburn.senate.gov/2026/6/blackburn-coons-bipartisan-bill-to-protect-individuals-and-creators-from-deepfakes-passes-senate-judiciary-committee) |

Is your own cloned voice a deepfake under the AI Act? The definition covers AI-made sound that resembles an existing person and would falsely appear to be authentic ([Article 3, number 60](https://artificialintelligenceact.eu/article/3/)). A good clone of your voice can fit those words, although you agreed to it. So do not argue about it: one sentence in the description settles the question.

## Keeping a cloned voice safe

- The voice ID together with your key can say anything in your voice. Do not put either into a public repository, a screenshot or a video. `video.py scan` looks for keys in the picture.
- Give a colleague an own key with a spending limit, not yours.
- Keep the original sample at home: with it you can make the voice again elsewhere.
- Delete voices that you do not use any more, and those of people who left.
- Agree on a code word with your family and your bookkeeper. Scammers call with cloned voices, and a course is a perfect sample.
