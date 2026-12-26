# Commands and their real output

Viewers type along, letter by letter. Output that was written from memory is wrong sooner or later, and then they look for the mistake on their side. So every command in a lesson runs once for real.

## Keep one

```bash
python3 scripts/record.py run "docker volume ls" -o lesson/run/volumes.txt
```

- The command runs in your shell, in the current folder, and what it prints stands in the file.
- `lesson/run/commands.json` remembers the command, the folder and the date.
- The program shows the output and prints the lines for the slide, ready to copy.

| Option | Meaning |
|---|---|
| `--width 80` | how wide the terminal pretends to be. Many programs break their tables to this width. 80 is readable on a slide |
| `--limit 60` | seconds until it gives up |
| `--replace "real=shown"` | replaces a text in the output. Several are possible |

For a program that asks questions or fills the whole screen (`vim`, `top`, `htop`) this is not the right way. Show a picture of it, or record it.

## On the slide

```html
<div class="win"><div class="bar">Terminal</div><div class="body">
  <p class="cmd" data-step="1">docker volume ls</p>
  <p class="out" data-file="run/volumes.txt" data-lines="1-4" data-step="2"></p>
</div></div>
```

`data-lines` takes a part of the file. If you leave something out in the middle, use two `p` and a line `<p class="out">…</p>` between them (one sign, not three dots), so that nobody wonders.

## Private things

When the output contains something that looks like a key, a token, a password, an e-mail address, a public IP address, a hardware address or a word from `private.txt`, the program names the kind and the line, and ends with an error. It does not repeat the secret. The file is written nevertheless, so do one of these before you go on:

- better: run the command in a clean test environment with invented names;
- or `--replace "company-server=web-1"`;
- or, if it may be shown (an example address), leave it, and write it with a plus sign into `private.txt`: `+ 104.20.23.154`. Then nobody asks again.

A command that contains a secret itself (`curl -H "Authorization: Bearer ..."`) is refused, and does not run. Put the secret into a variable of the environment and use that in the command. It is also the better habit to teach.

Words that only you know to be private go into `private.txt`, one per line: name of the company, host names, your user name. This file stays out of git.

## Half a year later

```bash
python3 scripts/record.py again lesson/run/ --yes
```

runs every kept command again, and shows what changed. Numbers alone (times, sizes, counters) do not count as a change. Without `--yes` it only lists the commands. Read them, then run it again with `--yes`. `--keep` stores the new output.

This is the fastest way to keep a course correct: run it for all lessons after every new version of the tool that you teach. Two warnings:

- Some commands must not run twice (create, delete, send). Keep those lessons in a list and test them by hand.
- Never run it in a folder that you got from somebody else without reading `commands.json` first. It runs what stands there.
