# Recording the screen by hand

Contents: [prepare](#prepare) · [settings](#settings) · [which program](#which-program) · [while you record](#while-you-record) · [camera](#camera) · [a phone](#a-phone) · [afterwards](#afterwards) · [when it looks bad](#when-it-looks-bad)

## Prepare

Ten minutes that save an hour:

- [ ] **A separate user account or browser profile** for recordings: no bookmarks, no history, no signed-in accounts, a plain background. At least hide the bookmarks bar (`Ctrl Shift B`, on a Mac `Command Shift B`): it is in every picture of the browser, and text recognition often misses it.
- [ ] Notifications off (macOS: Focus. Windows: Do not disturb). Chat, mail and calendar closed.
- [ ] Desktop empty, dock or taskbar hidden, clock hidden if the date should not show.
- [ ] **Large letters.** Terminal and editor 20 to 24 points, browser 150 percent. 80 to 100 characters fit into one line, no more.
- [ ] The window of the program fills the recorded area. Side bars, mini map and tool bars that you do not need are closed.
- [ ] Editor: suggestions of assistants off, unless they are the subject. They distract and give away the answer.
- [ ] Terminal: short prompt without your name and computer (`PS1='$ '`), empty history on the screen, **background not transparent**. In our recordings with Kali Linux it was, and the window behind it shone through.
- [ ] Commands and texts ready in a file, for copying.
- [ ] Lessons about networks, routers or devices: a separate router or a guest network with an invented name and password. Hiding a home network afterwards is slow work, see [a home network on the screen](../../edit-video/references/privacy.md#a-home-network-on-the-screen).
- [ ] Test data, a test account. No real customers, no keys. If a key has to be seen, make one that you delete right after the recording.
- [ ] One test of ten seconds, and really watch it, with sound.

## Settings

| Setting | Value | Why |
|---|---|---|
| Size | 1920 x 1080. If the screen can, record double (3840 x 2160) and deliver 1080 | zooming in later stays sharp |
| Scaling of the display | large: looks like 1920 x 1080 or 1440 x 900 | letters are readable, the picture has more pixels |
| Pictures per second | 30. 60 only for games and fast motion | smaller files, and nobody sees a difference in a terminal |
| Quality | constant quality (CRF or CQ about 16 to 20) and not a fixed bitrate | text needs quality, still pictures need no space |
| Format | MKV, or "Hybrid MP4" in OBS | an ordinary MP4 is lost when the computer crashes during the recording |
| Colour | BT.709, 4:2:0 (NV12). SDR | HDR recordings look grey or too bright after the upload. Switch HDR off |
| Sound | 48,000 Hz, microphone on its own track | then it can be cleaned alone |
| Pointer | larger than normal (accessibility settings of the system) | it is what people follow |

## Which program

| Program | Good for |
|---|---|
| **OBS Studio** (free, Mac, Windows, Linux) | everything: windows, camera, several sound tracks |
| macOS: `Shift Command 5` | a quick recording with microphone |
| Windows 11: Snipping Tool | the same |
| Linux: `Ctrl Alt Shift R` in GNOME | the same, without microphone |

**OBS in five minutes:**

1. Settings, Video: canvas and output 1920 x 1080, 30 pictures per second.
2. Settings, Output, mode Advanced, Recording: format Hybrid MP4 (since version 30.2) or MKV, the hardware encoder of your computer (Apple VT, NVENC, QuickSync, AMF), rate control CRF, CQP or quality instead of CBR.
3. Settings, Audio: 48 kHz. In the advanced audio properties, put the microphone on track 2 and record tracks 1 and 2.
4. Sources: a window instead of the whole screen. Then nothing else can get into the picture.
5. A hotkey for start and stop, and one for a chapter mark, if you use Hybrid MP4. Press it when a try was good.

On a Mac, the program needs the permission for screen recording in the privacy settings, and a restart afterwards.

## While you record

- **Record picture and voice separately** if you can: first do it on the screen in silence, then speak to it. Both get better, and mistakes cost less.
- **Move the pointer slowly and in straight lines,** and leave it where people should look. Do not circle around things.
- **Wait a second** before and after each action. These seconds are the places for cuts.
- A mistake? Stop, breathe, do the whole step again from its beginning. Do not stop the recording.
- **Never click fast** through a menu. Say or show the way: File, Export, PDF.
- One recording for each scene is easier than one for the whole lesson.

## Camera

A face builds trust at the start and at the end, and in a course trailer. During code it takes away space. Many good courses have none.

- Light from the front, a window or a lamp behind the screen. Never a window behind you.
- The camera at the height of your eyes, and look into the lens.
- 1080p, 30 pictures per second, exposure and white balance fixed, otherwise the picture changes when you move.
- A calm background, a metre or more behind you.
- Clap once at the beginning if the sound comes from another device. The peak shows where they meet.
- In the lesson, `<div class="cam" data-clip="me">` puts it into a round window. With `"sync": true` in `footage.json` it runs with the voice.

## A phone

- **iPhone or iPad:** connect it to the Mac with a cable, open QuickTime Player, New Movie Recording, and choose the phone as the camera. The picture is exact.
- **Android:** `scrcpy` (free) shows and records the phone on the computer.
- Turn on Do not disturb and use a test account. Show touches (Android: developer options).
- Web pages on a phone: `phone` in a written demo is easier, see [browser-demo.md](browser-demo.md).

## Afterwards

```bash
python3 ../edit-video/scripts/video.py scan recording.mkv        # keys, addresses, names
python3 ../edit-video/scripts/video.py sheet recording.mkv       # what happens when
python3 ../edit-video/scripts/video.py tighten recording.mkv     # cuts long pauses
```

Then choose the parts, zoom in and hide private things with `footage.json`, see the skill `edit-video`. Keep the original.

## When it looks bad

| You see | Reason | Do |
|---|---|---|
| Blurry text | scaled twice, or bitrate too low | canvas, output and video in the same size, quality instead of bitrate |
| Text sharp, but tiny | the display shows too much | larger scaling, larger letters, record a window |
| Coloured edges at red and blue letters | 4:2:0 colour, normal for video | larger letters, less red on black |
| Jerky | the computer is too slow for the encoder | hardware encoder, 30 pictures, close other programs |
| Pale or too bright | HDR, or the wrong colour range | SDR, BT.709, range "partial" |
| Sound drifts away from the picture | variable frame rate of phones and some programs | the tools here convert to a fixed rate. Other editors often do not |
| Black picture | missing permission, or a protected video | give the permission. Protected videos cannot be recorded, and should not be |

## Sources

Read on 2026-12-25. OBS: [Hybrid MP4](https://obsproject.com/blog/obs-studio-hybrid-mp4). egghead: [recording a great coding screencast](https://dev.to/egghead/recording-a-great-coding-screencast-g35). Scott Hanselman: [technical screencasts](https://www.hanselman.com/blog/The2020GuideToCreatingQualityTechnicalScreencastsPresentationsAndRemoteMeetings.aspx). YouTube: [recommended upload settings](https://support.google.com/youtube/answer/1722171).
