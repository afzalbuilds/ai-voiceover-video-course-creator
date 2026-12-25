# Hard words, names, numbers and code

A voice that says "sequel" in one lesson and "S Q L" in the next sounds careless. Decide once, write it down, and let `voice.py` do it everywhere.

## Three ways, from general to exact

1. **`pronunciation.txt`** next to your lessons, or in the folder above them. One word per line, for the whole course:

   ```text
   nginx = engine x
   kubectl = cube control
   PostgreSQL = postgres
   GIF = gif
   ```

   Captions keep the left side, the voice gets the right side. A [starter list](../assets/pronunciation.txt) with common technical words is part of this skill: copy it and delete what you say differently.
2. **`{shown|spoken}`** for one place in the script: `Open port {8883|eighty-eight eighty-three}`.
3. **The dictionary or IPA of the service,** when respelling is not enough. ElevenLabs v4 and Inworld take IPA between slashes, Fish takes CMU phonemes, MiniMax a dictionary. See the page of the service. Such text works with that service only.

## How to write it

| Kind | Do | Why |
|---|---|---|
| Abbreviations said as letters | `M Q T T`, `A P I` | with spaces between them they stay letters |
| Abbreviations said as a word | `jason` for JSON, `yammel` for YAML | plain English spelling beats phonetic signs for most voices |
| Version numbers | `three point twelve` | "3.12" can become "three twelve" or a date |
| Ports and codes | `eighteen eighty-three`, `four oh four` | digits one by one are hard to follow |
| Addresses, keys, long paths | say what they are: "the address of your server" | nobody can type from hearing. Show it on the screen |
| Command options | "the debug option" for `-d` | single letters get swallowed |
| File names | "the file docker compose dot yaml" | say the dot only when the viewer needs it |
| Symbols | "the plus sign", "a hash" | `#` and `+` are often skipped |
| Foreign names | respell, then listen | ask a speaker of the language when it is a person's name |

## Find them before you pay

```bash
python3 scripts/voice.py lint lesson/
```

It lists what usually goes wrong: web addresses, long numbers, symbols, single letters. Then speak only the hard sentences:

```bash
python3 scripts/voice.py say "Open port {8883|eighty-eight eighty-three} for MQTT." --provider gemini -o try.wav
```

After `speak`, the word check compares what a recogniser hears with the script. It finds missing and changed words, but it cannot judge an accent on the wrong syllable. Listen to every new name once yourself.
