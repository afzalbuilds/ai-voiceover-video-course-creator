---
title: How DNS finds a website
style: friendly, clear
---

## How DNS finds a website
> Title slide. A browser window with an empty address bar.

[intrigued, sharing a secret] You type a name, you press enter, and a page appears. But your computer has *no* idea where that name lives.

[upbeat, building anticipation] In the next minute you will see who it asks, and why it takes only a few milliseconds.

## Names for people, numbers for computers
> Left: a person and a name. Right: a server and a number.

[friendly, clear] People remember names, like {example.com|example dot com}.

[patient, clear] Computers need a number, called an IP address. Every message on the internet travels to a number, *never* to a name.

[delighted] So something has to translate one into the other. That is {DNS|D N S}, the phone book of the internet.

## Four questions, one answer
> A resolver in the middle. Root, dot com and example.com appear one after another.

[calm, clear] Your browser asks a helper called the resolver. It usually belongs to your internet provider.

[building anticipation] The resolver asks the root servers: who knows about {.com|dot com}?

The {.com|dot com} servers do not know the number either. But they know which servers are responsible for {example.com|example dot com}.

[relieved, warm] And those servers finally know the number. The resolver hands it to your browser, and remembers it for next time.

## Try it yourself
> Terminal: dig +short example.com

[casual, friendly] Open a terminal and type dig, then plus short, then the name.

[impressed] There they are. More than one number, because a busy site runs on many servers.

## Quick question
> Quiz. Right answer: the resolver remembered it.

[playful, teasing] You visit the same page again, and this time the lookup takes no time at all. Why?

[pause 3]

[cheerful, warm] The resolver *remembered* the answer. That memory is called the cache, and every answer carries a time limit for it.

## What to remember
> Three short points, then the next lesson.

[friendly, assured] Names are for people, numbers are for computers, and {DNS|D N S} translates between them.

[encouraging, warm] In the next lesson, we change such an entry ourselves, and watch how long the world needs to notice.
