# Writing a demo for the browser

A demo is a text file with one action per line. `record.py browser demos/x.txt` plays it in a fresh browser, moves a pointer like a calm hand, and takes 30 pictures a second. The result is a sharp video, 1920 pixels wide, without sound.

```text
size 1280x720
open https://example.com/shop
remove .cookie-banner
step 1
click "Search"
type "Search" "blue lamp"
press Enter
wait "results"
step 2
ring "Sort by"
click "Sort by"
zoom .results
wait 1.5
zoom out
```

## Actions

| Action | Does |
|---|---|
| `open ADDRESS` | opens a page. A file works too, seen from the demo file: `open ../site/index.html`. Every demo has at least one |
| `size 1280x720` | size of the window, at the top of the file. Smaller means larger letters in the video |
| `phone` | an upright window like a phone, with touch. The pointer becomes a round dot |
| `dark` | tells the page that the user prefers dark colours |
| `click TARGET` | moves the pointer there and clicks. `double TARGET` twice |
| `point TARGET` | only moves the pointer there |
| `type TARGET "text"` | clicks into the field and types, letter by letter |
| `type TARGET env:NAME` | the same with a secret from the environment |
| `press Enter` | a key: `Tab`, `Escape`, `ArrowDown`, `Control+K`, `Shift+Tab` |
| `wait "Welcome"` | until these words can be read. `wait .chart` until this element is there |
| `wait 1.5` | seconds of calm, so that people can look |
| `scroll "Prices"` | scrolls until this is in the middle. Also `scroll 600`, `scroll top`, `scroll bottom` |
| `zoom TARGET` | closer to this element. `zoom out` goes back |
| `ring TARGET` | a frame around something for a moment |
| `hide "Ada Lovelace"` | covers these words with a grey block, on every page of the demo and from the first picture on. `hide .account` covers an element. People see that there is something, but not what |
| `remove .banner` | takes an element out of every page. For cookie banners and chat bubbles. It needs a CSS selector |
| `step 2` | what follows belongs to step 2 of the slide |

Lines that start with `# ` are comments.

## Targets

- **Words in quotes** are what a person reads: the text of a button or link, the label of a field, the placeholder, the `aria-label`. This is the best way, because it survives a new design.
- `"Edit#2"` is the second place where "Edit" stands.
- **Everything else is a CSS selector:** `#name`, `.price`, `[data-test=save]`, `table tr:nth-child(3)`.
- `hide` with words takes every place where they stand, also in capitals, in a field, in a list or in a page inside the page.

If something is not found after 20 seconds, the program stops, names the line and lists what can be clicked on the page. If a click hits the wrong thing, use a selector, or `#2`.

## Time

- Waiting for the page is cut. When `wait "Welcome"` takes four seconds, the video shows one.
- `--pace 1.3` makes everything faster, `--pace 0.8` calmer.
- Do not try to match the voice. Mark the steps, and the recording is fitted to the spoken words when the lesson is rendered.
- Give people time to look at a result: `wait 1.5` after something new.

## Good demos

- **Prepare the state.** The account, the data and the page exist before the demo begins. Nobody wants to watch a registration.
- **Invented data that looks real:** "Ada Lovelace" and "Blue lamp, 39.00", not "test test" and "asdf". No real customers.
- **Short text to type.** Long text is typed faster automatically, but better is less.
- **One zoom for each step.** More makes people seasick.
- `remove` for cookie banners and chat bubbles, `hide` for names and addresses. Do not take out warnings that users will see, that would be misleading.

## Private things on the page

Write `hide` for everything that the test account shows and nobody should see. `hide "words"` cannot find words inside a picture, a film or a drawing (`canvas`), so take the element for those: `hide .avatar`.

At the end the program tells you when a `hide` was useless: `FIX line 4: hide .acount: there was nothing like this on any page`. Then either the name is wrong or the page has changed. The recording is there, but do not use it before you know which one it is.

After that, look for yourself: `python3 ../edit-video/scripts/video.py scan footage/login.mp4`, and open the sheet of pictures.

## Limits

- The browser starts empty. For pages behind a login, sign in within the demo, with a test account.
- Animations of the page run on a clock that the recorder controls, so they are smooth also on a slow computer. Videos, GIFs and pages inside the page (`iframe`) run in real time and can jump. Record those by hand.
- Pages that keep robots out (captchas, some shops and banks) will not work. Do not try to get around that.
- Only what is inside the page can be seen: no address bar, no tabs, no windows of the system. If the address matters, show it on the slide.

## In a lesson

If the demo lies in `lesson/demos/`, the recording goes to `lesson/footage/` and `footage.json` gets an entry. What you changed there yourself (`about`, `view`) stays when you record again. Outside of a lesson, the video lies next to the demo or where `-o` says.

A new recording replaces the old one of the same demo. If a file with this name came from somewhere else, for example from your camera, it is kept as `login.old.mp4`.
