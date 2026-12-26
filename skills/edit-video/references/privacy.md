# Hiding private things

A key that was visible for half a second in a video has been published. Somebody will find it. So look before the upload, in the finished video, not only in the raw recording.

## Search

```bash
python3 scripts/video.py scan recording.mov                 # looks once per second, and only where something has changed
python3 scripts/video.py scan recording.mov --every 0.25    # also finds what flashes up for a moment
python3 scripts/video.py scan lesson/                       # a whole folder, before you publish it
```

It reads the picture with the text recognition of macOS, or with tesseract elsewhere, and looks for:

- keys and tokens (AWS, GitHub, Google, OpenAI, Anthropic, Slack, Stripe and others), private keys, passwords after words like "password:", logins inside addresses;
- e-mail addresses, phone numbers, card numbers, account numbers;
- public IP addresses, also the long ones of IPv6, and the hardware addresses (MAC) of devices;
- the name in the path of a home folder (`/Users/name`);
- **your own words,** one per line in `private.txt`, in the lesson folder or in one above it: your full name, street, company, customers, server names, name of the Wi-Fi, names of colleagues. `--private words.txt` takes a list from another place.

The program says what kind it is, where and when. It never prints the secret itself, so its output can be shown to others. `private.txt` is a list of secrets, keep it out of git.

**In a folder** it reads every text file, whatever its name ends with, files such as `.env`, zip archives, Word, PowerPoint and Excel files, pictures, videos, and also the names of the files. A PDF is only read when `pdftotext` is installed. What it cannot read, for example sound, stands at the end after `not searched`. Look at those yourself: "nothing found" only speaks about the files that could be read.

**Something may be shown?** An example address or the public mail address of your channel: write it into `private.txt` with a plus sign in front, `+ 104.20.23.154`. It is then left out of the search.

## Cover

```bash
python3 scripts/video.py scan recording.mov --cover         # writes recording-covered.mp4
```

or, for a recording in a lesson, copy the `"hide"` lines that `scan` prints into `footage.json`. For something you found yourself:

```bash
python3 scripts/video.py cover talk.mp4 --hide '[{"from": "1:12", "to": "1:20", "box": [0.1, 0.4, 0.3, 0.05]}]'
```

The box is left, top, width and height in parts of the picture: `0.5` is the middle.

**Fill or blur?** For secrets always `fill`, a plain block. Blurred or pixelated text can sometimes be [turned back into readable text](https://bishopfox.com/blog/unredacter-tool-never-pixelation). `"how": "blur"` is right for faces, pictures and things that are only meant to be out of focus.

## A home network on the screen

Terminals, routers, network tools and dashboards of devices show more than people think. In our own course hardware addresses and the public address of the home were in most demos about the network:

| What | Where it stands | Why it matters |
|---|---|---|
| Hardware address (MAC) of computers, phones, boards | `ip addr`, `ifconfig`, `arp`, `nmap` run as administrator, details and byte view in Wireshark, settings of a virtual machine | it stays the same for years. For routers there are public maps |
| Public IPv6 address | the columns of Wireshark, `ip addr`, `ping` | its first half belongs to your home |
| A link address with `ff:fe` in the middle (`fe80::...`) | the same places | the hardware address is inside it |
| Name of the Wi-Fi | router page, menu of the system, **source code for a board**, serial monitor ("Connecting to ...") | leads to your address, with the password beside it |
| Names of devices | list of devices in the router, network map | "Anna's iPhone", or a name that ends with a piece of the hardware address |
| Address of your own cloud server or broker | address bar, the path above the page, the page "Overview", window titles of other programs | students will try it |

`scan` finds the addresses in their usual forms. It does **not** find them without separators (`5CCF7F...`, as VirtualBox writes them), in the byte view of Wireshark, when a narrow column cuts them off, or in tiny letters. Write your own ones into `private.txt`, once with and once without separators, and the name of the Wi-Fi and of the devices too.

Addresses that begin with `192.168.`, `10.` or `172.16.` to `172.31.` may stay. They exist in every home, and the lesson needs them.

## What a program does not see

`scan` is a net with holes. Look at the video yourself, with these questions:

- **The bookmarks bar of the browser.** In our course it was in most browser demos, with links that tell a lot about a person, and text recognition mostly missed it: the letters are too small. Cover the whole strip in every clip with a browser. When the window does not move, it is the same box in all of them. The address line can stay.
- **Tabs, history, suggestions** while you type an address, names of files on the desktop.
- **A window behind a transparent terminal.** Its text shines through, weak but readable for people.
- **The first and the last picture of every clip.** There the window from before is often still open, for less than a second.
- **Notifications,** the calendar, the name of the Wi-Fi, other people's messages.
- **QR codes, bar codes,** licence plates, a whiteboard behind you, reflections.
- **Text that is very small, in motion, half covered or in handwriting.**
- **The sound:** did somebody say a name, a number or an address?
- **Data of customers or students.** Even without names it can be clear who is meant.
- **The files that go with it:** slides, code, captions, transcript, thumbnail, and the details inside pictures from a phone (place!).

**"Nothing found" is not a proof,** and a find is not always one. The search program that we used then was silent on videos with a personal bookmarks bar, and named 59 places in another one that were all times of day. So: `scan` with `--every 0.25` for the parts with recordings, then look at a `sheet` of every clip at full size.

## If it is public already

1. **Make the secret useless first:** delete the key, change the password. Only this helps.
2. Then take the video down or replace it. On YouTube a video [cannot be exchanged](https://support.google.com/youtube/answer/55770) for another file, a new upload gets a new address. The editor in YouTube Studio can cut and [blur](https://support.google.com/youtube/answer/9057652), but remember what blurring is worth.
3. Look where else it stands: shorts, captions, blog, old versions in git.

## Better: never record it

A separate user account for recordings, a test account with invented data, addresses from the ranges for examples (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`, `example.com`), variables instead of keys in the terminal. The checklist is in [record your screen](../../screen-recording/references/record-your-screen.md).
