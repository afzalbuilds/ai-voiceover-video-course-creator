# For everybody

About one person in six lives with a disability, says the World Health Organization. Many more sit in a train, learn in their second language, or have a small phone. What helps the first group helps all of them, and it is often what the law asks for.

The rules of the W3C (WCAG 2.2) have three levels. Laws and customers usually ask for A and AA.

## What a video needs

| Rule | Level | How it is done here |
|---|---|---|
| Captions, correct and in step | A | `render` writes them from the script. For other videos: [captions](../../edit-video/references/captions.md) |
| What can only be seen is also said (audio description) | AA | not needed when the narration already says it. Write the script like that |
| Text on the picture with contrast of 4.5 to 1, large text 3 to 1 | AA | `slides.py check` measures it on the finished picture |
| Colour is never the only sign | A | a word or an icon beside it. No program can check this for you |
| Nothing flashes more than three times in a second | A | the slides never do. Check recordings |
| No sound that starts by itself for more than three seconds, or a button to stop it | A | the page from here never starts by itself |
| Player works with the keyboard and with screen readers | A | so does the page from `publish.py page` |
| Background sound at least 20 dB below the voice, or none | AAA | `--music` keeps that distance while somebody speaks |
| A complete text, with what can be seen | AAA for video with sound | `transcript.md`, plus a few words about pictures |

## Writing so that nobody needs to see it

| Not | But |
|---|---|
| Click here, then there. | Click "Save" in the upper right corner. |
| As you can see, that is much faster. | The new query takes 40 milliseconds. The old one took over a second. |
| This red one is the problem. | The second line is the problem, the one with "refused". |
| You get this. | The terminal answers with the address, 104.20.23.154. |

It is a better script for everybody. A blind person can follow, somebody who cooks beside it can too, and the transcript makes sense.

## Writing so that everybody can follow

- Short sentences, common words, every abbreviation explained when it comes first.
- One thing after the other. Pauses after something difficult.
- No jokes that need the culture of one country.
- Let people choose the speed. Good pauses make faster playing possible too.

## The material

- **PDF:** the handout from `slides.py pdf --notes` has real text that can be searched and read aloud, but no tags for structure. If a customer needs a tagged PDF (PDF/UA), make it in a word processor, or give the web page and the transcript as well.
- **Code** as text files, never only as a picture.
- **Pictures** with a description. `check` names those without one.
- **Quizzes** with enough time, and with a reason for every answer.

## Check in ten minutes

1. Watch one minute without sound. Can you follow by the captions?
2. Listen to one minute without looking. Can you follow by the words?
3. Look at one minute in grey. Is anything lost?
4. Use the page with the Tab key only. Can you start, stop, and jump to a chapter?
5. Enlarge the page to 200 percent. Is everything still there?

## Law, in short

In the EU, the European Accessibility Act applies to many products and services for consumers since 28 June 2025, online shops among them. Very small companies that offer services are exempt, and so are videos that were published before that day. In the USA, public bodies and many companies have to be accessible (ADA, Section 508). Schools and companies often write WCAG 2.1 or 2.2 AA into contracts. This is not legal advice.

## Sources

Read on 2026-12-25: World Health Organization, [disability](https://www.who.int/news-room/fact-sheets/detail/disability-and-health). European Accessibility Act, [text of the directive](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32019L0882) (articles 2 and 4). W3C, [captions](https://www.w3.org/WAI/media/av/captions/), [description of what is seen](https://www.w3.org/WAI/media/av/description/), [transcripts](https://www.w3.org/WAI/media/av/transcripts/), [contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html), [flashes](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html), [sound that starts by itself](https://www.w3.org/WAI/WCAG22/Understanding/audio-control.html), [background sound](https://www.w3.org/WAI/WCAG22/Understanding/low-or-no-background-audio.html).
