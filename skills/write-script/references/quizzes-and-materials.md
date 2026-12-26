# Quizzes, exercises and materials

Watching feels like learning. Doing shows whether it was. Every section needs something where the student has to find the answer alone.

## Questions inside the video

One question for each lesson is enough. Ask for a **prediction**, wait two or three seconds, then show what happens. In the script:

```markdown
## Quick question
> Quiz. Right answer: the second one.

[playful] We stop the container and start it again. Where is our file now?

[pause 3]

[warm] It is still there. *Stopping* keeps the files. Only deleting the container removes them.
```

The slide for it is the layout `quiz`: the answers stand there while the question is asked, and the right one lights up with the second step.

## Quiz questions

The rules below come from a well-known review of guidelines for test questions, and from the teaching centre of Carleton University.

1. **One question, one goal.** Take the goal of the lesson and ask for it.
2. **Ask for use, not for words.** "What does this command delete?" and not "What does rm stand for?"
3. **The question stands alone.** A good student can answer before reading the choices.
4. **Wrong answers are real mistakes** that people make, not jokes. Your comments and your own first tries are full of them.
5. **Three choices are enough,** when all three are believable. A fourth that nobody takes helps nobody.
6. **About the same length** for all choices. The long, careful one is otherwise always right.
7. **No "all of the above".** Whoever knows two of them knows the answer. "None of the above" only with care.
8. **No "not" in the question.** If you must, write it in capitals.
9. **No tricks.** A quiz in a course helps people learn, it does not sort them.
10. **Explain every answer,** also the wrong ones: "This would work on Linux, but on a Mac the path is different. See the lesson about volumes."

| Weak | Better |
|---|---|
| "Which of these is NOT a feature of volumes?" | "You delete a container that used a volume. What happens to the files in the volume?" |
| "What is the default port of PostgreSQL? 5432, 80, 443, banana" | "Your program says 'connection refused' on port 5432. What do you check first?" |
| "Docker is: a) a tool b) great c) all of the above" | (delete it) |

**Did an AI write the questions?** Then a person reads every one of them before students do: the question, the right answer and the reasons. Udemy asks for that too. After the upload compare them once more with your file, a wrong tick in a form is quickly made.

A form that works for every platform:

```markdown
### You delete a container that used a volume. What happens to the files in the volume?
- [ ] They are deleted with the container. | A volume lives on its own. Only files inside the container go with it.
- [x] They stay until you delete the volume. | Right. That is the reason why databases use volumes.
- [ ] They move to the next container. | Only when you connect the volume to it again.
Lesson: Why the data is gone
```

## Exercises

| Kind | Example | When |
|---|---|---|
| **Repeat with a change** | "Now do it with a second port" | right after a lesson |
| **Repair** | a program with one real error, and the message that it gives | after every section. It trains what the job needs |
| **Predict** | "What will this print? Write it down, then run it" | for explanations |
| **Extend** | "Add a button that deletes a note" | in the middle of a project |
| **Alone** | only the goal, no steps | at the end |

Every exercise says: what to build, how you know that it works ("the page shows your name after a restart"), how long it takes, and one hint that is hidden at first. The solution comes in its own lesson or file, with the reason and not only the code.

## Materials that students use

| Material | How to make it | Notes |
|---|---|---|
| **Code for each lesson** | a folder with the state before and after | run it once from a fresh copy. Fixed versions of all packages. A licence. No keys, see below |
| **Cheat sheet**, one page | the commands of the course, sorted by task | the most used thing of all. Make it a PDF and a text file |
| **Handout** | `slides.py pdf lesson/ --notes` | every slide with the spoken text below it |
| **Slides to click through** | `slides.py build lesson/ --portable` | one HTML file with all animations and the voice |
| **Transcript** | `build/transcript.md`, made with every video | for searching, and for people who cannot hear |
| **When it breaks** | error text, reason, fix | grows with every question |
| **List of words** | term, one sentence, lesson | short |
| **Links** | with the date on which you checked them | in one place, not in 40 videos |

**Before you upload code,** look for secrets: keys, passwords, `.env` files, addresses of your own servers, names of customers. `git log -p` shows what was once in it. Give students a repository that starts fresh, not your working copy with its history. A key that was public is burned: replace it, deleting is not enough.

Give files names that say what they are: `docker-volumes-cheat-sheet.pdf`, not `res_final2.pdf`.

## Sources

Read on 2026-12-25.

- Haladyna, Downing, Rodriguez 2002: a review of guidelines for multiple-choice questions, [list of the rules](https://bookdown.org/stefanmosjos/manualesitems/_book/haladyna-2002.html)
- Carleton University: [multiple-choice exams](https://carleton.ca/teachingresources/assessing-student-work/multiple-choice-exams/)
- Brame 2016: [effective educational videos](https://pmc.ncbi.nlm.nih.gov/articles/PMC5132380/), on questions inside videos
