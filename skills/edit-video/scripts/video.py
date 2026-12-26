#!/usr/bin/env python3
"""Turns slides, narration and recordings into a finished video, and repairs or checks any video you already have.

    video.py render lesson/              build/lesson.mp4 with captions, chapters and transcript, checked at the end
    video.py short lesson/ --scenes 5    an upright video of one or more scenes, with captions in the picture
    video.py sheet recording.mov         one picture with all moments and their times, for choosing the cuts
    video.py scan recording.mov          e-mail, IP and hardware addresses, keys and your own words in the picture
    video.py tighten recording.mov       shorter pauses, in picture and sound
    video.py sound talk.mp4 --clean      less noise, even loudness. --music puts a song under the voice
    video.py captions talk.mp4           captions from the speech. Also converts, shifts and checks .srt and .vtt
    video.py check talk.mp4              format, loudness, silence, black pictures, captions
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent; NEED = HERE.parents[1]
for other in ('slides', 'voiceover'):
    if not (NEED / other / 'scripts').is_dir(): raise SystemExit(f'The skill "{other}" must be installed next to this one: {NEED / other} is missing')
sys.path[:0] = [str(HERE), str(NEED / 'slides' / 'scripts'), str(NEED / 'voiceover' / 'scripts')]
import captions
import files
import footage
import script as scripts
import talk
import wav

talk.set_up()

SCREEN = {'720': 720, '1080': 1080, '1440': 1440, '2160': 2160}


def beside(src, ending, out=None) -> Path:
    src = Path(src); f = Path(out) if out else src.with_name(src.stem + ending)
    if f.resolve() == src.resolve(): raise SystemExit('The result would replace the original. Give another name with -o')
    f.parent.mkdir(parents=True, exist_ok=True); return f


def exists(f, movie=False) -> Path:
    f = Path(f)
    if movie and f.is_dir():                                    # the folder of a lesson stands for its video
        f = f / 'build' / 'lesson.mp4'
        if not f.is_file(): raise SystemExit(f'{f} does not exist yet. Give the file, or run "video.py render" first')
    if not f.exists(): raise SystemExit(f'{f} does not exist')
    return f


def report(rows) -> int:
    for level, what in rows: print(f'  {level.upper():4}  {what}')
    return 1 if any(level == 'fix' for level, _ in rows) else 0


def extras(lesson, out: Path):
    """Captions, transcript and chapters come from the script, so they are free and without spelling mistakes."""
    rows = [(c['from'], c['to'], captions.text(c)) for c in captions.cues(lesson.scenes, lesson.duration)]
    for end in ('.srt', '.vtt'): captions.write(out.with_suffix(end), rows, lesson.book)
    made = [out.with_suffix('.srt').name, out.with_suffix('.vtt').name]
    if not lesson.pieces:
        files.save(lesson.out / 'transcript.md', captions.transcript(lesson.title, lesson.scenes), lesson.book); made.append('transcript.md'); marks = captions.chapters(lesson.scenes, lesson.duration)
        if marks: files.save(lesson.out / 'chapters.txt', ''.join(f'{captions.clock(t)} {n}\n' for t, n in marks), lesson.book); made.append('chapters.txt')
        else: (lesson.out / 'chapters.txt').unlink(missing_ok=True)
    print('  with ' + ', '.join(made)); return rows


def cmd_render(args, short=False):
    import qa, render
    from deck import Lesson
    lesson = Lesson(args.lesson).need()
    for w in lesson.warnings: print('LOOK', w)
    scenes = [int(n) for part in (args.scenes or '').split(',') if part for n in (range(int(part.split('-')[0]), int(part.split('-')[-1]) + 1))]; lesson.part(scenes, 'square' if getattr(args, 'square', False) else 'tall' if short else '')
    name = ('short' if short else 'lesson') + ('-' + args.scenes.replace(',', '+') if scenes else ''); out = Path(args.out) if args.out else lesson.out / f'{name}.mp4'; out = out if out.suffix.lower() in ('.mp4', '.m4v', '.mov') else out.with_name(out.name + '.mp4'); music = args.music or lesson.meta.get('music')
    if out.exists() and out.resolve().parent == (lesson.folder / 'footage').resolve(): raise SystemExit(f'{out} is one of your recordings. Give the video another name')
    if music and not Path(music).is_file(): music = lesson.folder / music
    render.render(lesson, out, SCREEN[args.size], args.fps, burn=short or args.burn, draft=args.draft, music=music); extras(lesson, out)
    return report(qa.check(out, out.with_suffix('.srt'), 'shorts' if short else 'any', scripts.number(lesson.meta, 'lufs', -16), draft='look'))


def cmd_footage(args):
    import sheet
    from deck import Lesson
    lesson = Lesson(args.lesson).need(); clips = footage.prepare(lesson)
    if not clips: raise SystemExit('No slide uses a recording. Write <div class="shot" data-clip="name"></div> and describe "name" in footage.json')
    for name, c in clips.items():
        rows = c['frames']; pick = [rows[round(i * (len(rows) - 1) / 15)] for i in range(16)] if len(rows) > 16 else rows
        f = sheet.draw([(captions.clock(t) + f'.{int(t * 10) % 10}', (lesson.out / c['folder'] / n).read_bytes()) for t, n in pick], lesson.out / f'clip-{name}.png'); print(f'{f}: {len(rows)} pictures, times counted from the start of the slide')


def cmd_sheet(args):
    import sheet
    f = exists(args.file, True); end = footage.probe(f)['duration']; a, b = footage.seconds(args.start), min(end, footage.seconds(args.end) if args.end else end); rows = sheet.moments(f, a, b, args.count, .25 if b - a < 20 else .5 if b - a < 600 else 2)
    out = sheet.draw([(captions.clock(t) + (f'.{int(t * 100) % 100:02d}' if b - a < 60 else ''), j) for t, j in rows], beside(f, '-sheet.png', args.out)); print(f'{out}: {len(rows)} moments between {captions.clock(a)} and {captions.clock(b)}')


def cmd_scan(args):
    import privacy
    f = exists(args.file); near = exists(args.private) if args.private else f; own = privacy.words_in(near) if args.private and near.is_file() else privacy.own_words(near); count = sum(w[0] != '+' for w in own); own_note = f' and {count} words from private.txt' if count else '. Put your name, address and server names into private.txt to look for them too'; hits = []
    unread = []
    if f.is_dir() or f.suffix.lower() not in privacy.MOVIES | privacy.PICTURES:
        found, unread = privacy.files(f, own); seen = [g for g in privacy.things(f)] if f.is_dir() else []; pictures, movies = ([g for g in seen if g.suffix.lower() in kinds] for kinds in (privacy.PICTURES, privacy.MOVIES))
        for kind, g, line in found: print(f'  FIX   {g}' + (f':{line}' if line else '') + f': {kind}'); hits.append(kind)
        if (pictures or movies) and not privacy.reader(): unread += pictures + movies; pictures = movies = []; print('  LOOK  there is no text recognition on this computer, so pictures and videos are not searched. "course.py doctor" says how to get one')
        read = privacy.ocr([str(p) for p in pictures]) if pictures else {}; unread += [g for g in pictures if str(g) not in read]
        for g, rows in read.items():
            for kind, _ in privacy.in_rows(rows, own): print(f'  FIX   {g}: {kind}'); hits.append(kind)
        for i, g in enumerate(movies, 1):
            print(f'  video {i} of {len(movies)}: {g}', flush=True)
            try: finds = privacy.movie(g, args.every, own)
            except SystemExit as e: print(f'  LOOK  {e}'); unread.append(g); continue
            for kind, a, b, _ in finds: print(f'  FIX   {g} from {captions.clock(a)} to {captions.clock(b)}: {kind}'); hits.append(kind)
        if unread: kinds = [g.suffix.lower() or g.name for g in unread]; print(f'  LOOK  not searched: {len(unread)} file(s), ' + ', '.join(f'{kinds.count(k)} x {k}' for k in dict.fromkeys(kinds)) + '. Look at them yourself: ' + ', '.join(str(g) for g in unread[:6]) + (' ...' if len(unread) > 6 else ''))
    elif f.suffix.lower() in privacy.PICTURES:
        read = privacy.ocr([str(f)])
        if str(f) not in read: raise SystemExit(f'The text recognition cannot read {f}')
        for kind, box in privacy.in_rows(read[str(f)], own): print(f'  FIX   {kind} at {box[0]:.0%} from the left, {box[1]:.0%} from the top'); hits.append(kind)
    else:
        end = footage.probe(f)['duration']; hits = privacy.movie(f, args.every, own, lambda t: print('  ' + t))
        for kind, a, b, box in hits: print(f'  FIX   {captions.clock(a)} to {captions.clock(b)}: {kind} at {box[0]:.0%} from the left, {box[1]:.0%} from the top')
        if hits: print('\nTo cover them, add this to the recording in footage.json, or run this again with --cover:\n"hide": ' + json.dumps(privacy.masks(hits, end, args.every)))
        if hits and args.cover: out = beside(f, '-covered.mp4', args.out); cover(f, privacy.masks(hits, end, args.every), out); print(f'\n{out}: covered. Scan it again, and look at it yourself')
    print(f'{f}: ' + (f'{len(hits)} finds' if hits else 'nothing found' + (' in the files that I can read' if unread else '')) + f'. Looked for keys, passwords, e-mail, IP and hardware addresses, phone and card numbers{own_note}'); return 1 if hits else 0


def cover(src, hide, out):
    import subprocess
    p = subprocess.run([wav.ffmpeg(), '-v', 'error', '-y', '-i', str(src), '-vf', footage.covers(hide) + ',' + footage.PLAIN, '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-c:a', 'copy', '-movflags', '+faststart', str(out)], capture_output=True, encoding='utf-8', errors='replace')
    if p.returncode: raise SystemExit('ffmpeg: ' + p.stderr.strip()[-300:])


def cmd_cover(args):
    f = exists(args.file, True); text = args.hide if args.hide.lstrip()[:1] in ('[', '{') else files.read(exists(args.hide))
    try: hide = json.loads(text)
    except ValueError as e: raise SystemExit(f'--hide is not a list like the one that "scan" prints: {e}') from None
    out = beside(f, '-covered.mp4', args.out); cover(f, hide['hide'] if isinstance(hide, dict) else hide, out); print(f'{out}: {len(hide)} places covered')


def cmd_tighten(args):
    import sound
    f = exists(args.file, True); out = beside(f, '-tight' + ('.mp4' if footage.probe(f)['video'] else '.wav'), args.out)
    if args.script:
        r = sound.by_script(f, out, args.script, args.pause); rows = [(c['from'], c['to'], captions.text(c)) for c in captions.cues([{'steps': r['steps']}], r['after'])]
        for e in ('.srt', '.vtt'): captions.write(out.with_suffix(e), rows)
        print(f'{out}: {captions.clock(r["before"])} became {captions.clock(r["after"])}, {r["cuts"]} cuts, with captions ({out.with_suffix(".srt").name} and .vtt)'); return report(captions.problems(rows, r['after']))
    r = sound.tighten(f, out, args.pause, args.keep)
    print(f'{out}: {captions.clock(r["before"])} became {captions.clock(r["after"])}, {r["cuts"]} pauses shortened' if r['cuts'] else f'{f} has no pause longer than {args.pause:g} s, nothing was written')


def cmd_sound(args):
    import sound
    f = exists(args.file, True); info = footage.probe(f); out = beside(f, '-sound' + ('.mp4' if info['video'] else f.suffix if f.suffix in ('.wav', '.mp3', '.m4a') else '.wav'), args.out); before = wav.loudness(f)
    if args.music:
        with tempfile.TemporaryDirectory() as tmp:
            raw, voice, mix = (Path(tmp) / n for n in ('raw.wav', 'voice.wav', 'mix.wav')); sound.run('-i', f, '-map', '0:a:0', '-ar', '48000', raw); sound.master(raw, voice, args.lufs, args.clean or ''); sound.bed(voice, args.music, mix, info['duration'])
            sound.run('-i', f, '-i', mix, *(['-map', '0:v', '-c:v', 'copy'] if info['video'] else []), '-map', '1:a', *(['-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart'] if info['video'] else []), out)
    else: sound.master(f, out, args.lufs, args.clean or '')
    after = wav.loudness(out); a, b = wav.two_levels(sound.frames(f)), wav.two_levels(sound.frames(out)); print(f'{out}: {before["lufs"]:.1f} to {after["lufs"]:.1f} LUFS, peak {after["peak"]:.1f} dB. Voice above background: {a[1] - a[0]:.0f} dB before, {b[1] - b[0]:.0f} dB now')


def cmd_captions(args):
    src = exists(args.file); shift = lambda rows: [(max(0, a + args.shift), max(0, b + args.shift), l) for a, b, l in rows]
    if src.suffix.lower() in ('.srt', '.vtt'):
        rows = shift(captions.read(src))
        if args.out: rows = captions.wrap(rows); captions.write(args.out, rows); print(f'{args.out}: {len(rows)} captions')
        elif args.shift: raise SystemExit('Give the new file a name with -o')
        end = footage.probe(exists(args.video))['duration'] if args.video else None; bad = captions.problems(rows, end); code = report(bad or [('ok', f'{len(rows)} captions, nothing to fix')])
        if args.listen and args.video: import qa; code |= report(qa.in_step(Path(args.video), src, args.language))
        return code
    if src.is_dir():
        from deck import Lesson
        lesson = Lesson(src)
        if not lesson.timed: raise SystemExit('There is no narration that fits the script yet. Run "voice.py speak" first')
        extras(lesson, Path(args.out) if args.out else lesson.out / 'lesson.srt'); return 0
    import listen, sound
    names = [l.split('=')[0].strip() for l in files.read(args.names).splitlines() if l.strip() and not l.startswith('#')] if args.names else []
    end = footage.probe(src)['duration']
    if end > 120: print(f'  Listening to {captions.clock(end)} min of sound. This can take some minutes')
    heard = listen.hear([src], args.language, names)[0]['words']; still = wav.pauses(sound.frames(src), .4); steps, now = [], []
    heard = [w for w in heard if not any(a < w[1] + .06 and w[2] - .06 < b for a, b in still)]      # recognizers like to hear "Thank you" in silence
    for i, w in enumerate(heard):                                 # sentences and longer pauses are the units that captions are cut from
        now.append(w)
        if captions.ENDS.search(w[0]) or i + 1 < len(heard) and heard[i + 1][1] - w[2] > 1.2: steps.append({'words': now}); now = []
    if now: steps.append({'words': now})
    rows = shift([(c['from'], c['to'], captions.text(c)) for c in captions.cues([{'steps': steps}], end)]); outs = [Path(args.out)] if args.out else [src.with_suffix('.srt'), src.with_suffix('.vtt')]
    for o in outs: captions.write(o, rows)
    print(f'{" and ".join(map(str, outs))}: {len(rows)} captions. Read them once: names and technical words are where a recognizer goes wrong'); return report(captions.problems(rows, end))


def cmd_check(args):
    import qa
    f = exists(args.file, True); c = args.captions or next((f.with_suffix(e) for e in ('.srt', '.vtt') if f.with_suffix(e).is_file()), None); rows = qa.check(f, c, args.platform, args.lufs)
    if args.listen and c: rows += qa.in_step(f, c, args.language)
    print(f); return report(rows)


def main():
    ap = argparse.ArgumentParser(prog='video.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest='cmd', required=True, metavar='command')

    def add(name, run, text, *parts):
        c = sub.add_parser(name, help=text, description=text); c.set_defaults(run=run)
        for flags, more in parts: c.add_argument(*flags.split(), **more)
        return c
    lesson, file = ('lesson', dict(help='the folder with script.md and slides.html')), ('file', dict(help='a video, sound or picture. A lesson folder stands for its finished video')); out = ('-o --out', dict(help='name of the result'))
    making = [('--size', dict(choices=list(SCREEN), default='1080', help='lines of the picture. 1440 and 2160 give sharper text on YouTube')), ('--fps', dict(type=int, default=30)), ('--draft', dict(action='store_true', help='quicker and smaller, for looking at it')), ('--music', dict(help='a song that you may use, played softly under the voice')), out]
    add('render', cmd_render, 'make the video of a lesson', lesson, ('--scenes', dict(help='only these, for example 2-4,6')), ('--burn', dict(action='store_true', help='captions inside the picture as well')), *making)
    add('short', lambda a: cmd_render(a, True), 'make an upright video of some scenes', lesson, ('--scenes', dict(required=True, help='for example 5 or 2-3')), ('--square', dict(action='store_true', help='1080 x 1080 instead of upright')), *making)
    add('footage', cmd_footage, 'prepare the recordings of a lesson and show them on a sheet', lesson)
    add('sheet', cmd_sheet, 'one picture with all moments of a recording', file, ('--from', dict(dest='start', default='0')), ('--to', dict(dest='end')), ('--count', dict(type=int, default=24)), out)
    add('scan', cmd_scan, 'find private text in a video, a picture, a text or a whole folder', ('file', dict(help='a video, picture, text file or folder')), ('--every', dict(type=float, default=1.0, help='seconds between two looks. 0.25 finds what is seen only for a moment')), ('--cover', dict(action='store_true', help='write a copy with the finds covered')), ('--private', dict(help='a file with your own private words, one per line. Without this, private.txt in the folder or above it is used')), out)
    add('cover', cmd_cover, 'cover places in a video', file, ('--hide', dict(required=True, help='the list that "scan" prints, or a file with it')), out)
    add('tighten', cmd_tighten, 'shorten long pauses, or cut out everything that was said twice', file, ('--script', dict(help='script.md or its folder: of every sentence only the last complete try stays')), ('--pause', dict(type=float, default=.7, help='shorten pauses longer than this')), ('--keep', dict(type=float, default=.35, help='to this many seconds')), out)
    add('sound', cmd_sound, 'loudness, cleaning, music', file, ('--clean', dict(nargs='?', const='normal', choices=['light', 'normal', 'strong'], help='reduce noise and even out a microphone recording')), ('--music', dict(help='a song that you may use')), ('--lufs', dict(type=float, default=-16, help='-16 for lessons and podcasts, -14 if a platform asks for it')), out)
    add('captions', cmd_captions, 'make, convert, shift or check captions', ('file', dict(help='a video, a lesson folder, or an .srt or .vtt file')), ('--video', dict(help='the video that belongs to a caption file')), ('--listen', dict(action='store_true', help='compare with what is said')), ('--shift', dict(type=float, default=0.0, help='seconds later, or earlier with a minus')), ('--names', dict(help='a file with names and technical words, one per line, so that they are spelled right. pronunciation.txt works too')), ('--language', dict(default='en')), out)
    add('check', cmd_check, 'the last look at a finished video', file, ('--captions', dict()), ('--for', dict(dest='platform', choices=['any', 'youtube', 'shorts', 'udemy', 'web'], default='any')), ('--lufs', dict(type=float, default=-16)), ('--listen', dict(action='store_true', help='compare the captions with the voice')), ('--language', dict(default='en')))
    args = ap.parse_args(); return args.run(args) or 0


if __name__ == '__main__': sys.exit(main())
