#!/usr/bin/env python3
"""Make a finished video easy to check: pictures of every moment, plus the measurements.

  video_check.py VIDEO [--captions FILE.srt] [--script FILE.txt] [--cuts 12.4,31.0]
                 [--safe TOP,RIGHT,BOTTOM,LEFT] [--out FOLDER] [--ffmpeg PATH]

Needs Python 3.9+ and ffmpeg. It never changes the video.
--safe   how much of each edge the app covers, in percent, like 12,15,25,5. Look up today's numbers first.
--cuts   seconds where two pieces were joined. You get close-up pictures and a sound clip of each one.
FAIL = fix it. LOOK = check it with your own eyes or ears.
"""
import argparse
import difflib
import html
import re
import shutil
import subprocess
import sys
from pathlib import Path


def read(path):
    try:
        return Path(path).expanduser().read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        sys.exit(f"STOPPED: I can't open {path}. Check the name and the folder.")


def ffmpeg(*args):
    r = subprocess.run([FFMPEG, "-hide_banner", "-nostdin", *map(str, args)], capture_output=True, text=True, errors="replace")
    return r.returncode, r.stderr


def clock(s):
    return f"{int(s // 60)}:{s % 60:04.1f}"


def seconds(t):
    out = 0.0
    for part in t.replace(",", ".").split(":"):
        out = out * 60 + float(part)
    return out


def words(text):
    return re.findall(r"[^\W_]+(?:'[^\W_]+)?", text.lower().replace("’", "'"))


def captions(path):
    """[(start, end, text)] from .srt or .vtt"""
    out = []
    for block in re.split(r"\n\s*\n", read(path).replace("\r", "")):
        lines = block.strip().split("\n")
        at = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if at is not None:
            a, b = lines[at].split("-->")
            text = html.unescape(re.sub(r"<[^>]+>", "", " ".join(lines[at + 1:]))).strip()
            try:
                out.append((seconds(a.strip()), seconds(b.split()[0]), text))
            except (ValueError, IndexError):
                sys.exit(f'STOPPED: I can\'t read this caption time: {lines[at]}')
    return out


def pairs(log, start, end):
    """[(start, end)] from ffmpeg's silence, black and freeze reports. An open one gets end=None."""
    a = [float(x) for x in re.findall(start + r"[:=]\s*(-?[\d.]+)", log)]
    b = [float(x) for x in re.findall(end + r"[:=]\s*(-?[\d.]+)", log)]
    return [(max(x, 0), b[i] if i < len(b) else None) for i, x in enumerate(a)]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("video")
    p.add_argument("--captions")
    p.add_argument("--script")
    p.add_argument("--cuts", default="")
    p.add_argument("--safe", default="")
    p.add_argument("--out", default="video-check")
    p.add_argument("--ffmpeg", default="ffmpeg")
    a = p.parse_args()
    global FFMPEG
    FFMPEG = shutil.which(a.ffmpeg)
    if not FFMPEG:
        sys.exit("STOPPED: I can't find ffmpeg. If it's on this computer, add --ffmpeg /path/to/ffmpeg. "
                 "If not, it's free. Ask before installing it, or use the one-page version.")
    video = Path(a.video).expanduser()
    if not video.is_file():
        sys.exit(f"STOPPED: I can't find {video}.")
    try:
        cuts = [float(x) for x in a.cuts.split(",") if x.strip()]
        safe = [float(x) / 100 for x in a.safe.split(",")] if a.safe else []
        if safe and len(safe) != 4:
            raise ValueError
    except ValueError:
        sys.exit("STOPPED: --cuts needs seconds, like 12.4,31.0. --safe needs four numbers, like 12,15,25,5.")
    if a.script and not a.captions:
        sys.exit("STOPPED: --script is compared with the captions, so add --captions too.")
    out = Path(a.out).expanduser() / video.stem                  # a new folder every time, so nothing gets replaced
    n = 2
    while out.exists():
        out = out.with_name(f"{video.stem}-{n}")
        n += 1
    try:
        out.mkdir(parents=True)
    except OSError:
        sys.exit(f"STOPPED: I can't make a folder in {a.out}.")
    rows = []
    _, info = ffmpeg("-i", video)
    size = re.search(r"Video:.*?\b(\d{2,5})x(\d{2,5})\b", info)
    long = re.search(r"Duration: (\d+:\d+:[\d.]+)", info)
    if not size or not long:
        sys.exit("STOPPED: this file has no picture I can read.")
    w, h, length = int(size[1]), int(size[2]), seconds(long[1])
    if re.search(r"rotat\w*\D+-?(90|270)", info):
        w, h = h, w
    sound = "Audio:" in info

    # measurements
    filters = ["-vf", "blackdetect=d=0.08:pix_th=0.08,freezedetect=n=0.001:d=2"]
    if sound:
        # "quiet" is measured against this video's own volume, so soft talking isn't called silence
        loud = re.search(r"mean_volume: (-?[\d.]+) dB", ffmpeg("-i", video, "-vn", "-af", "volumedetect", "-f", "null", "-")[1])
        floor = max(min(float(loud[1]) - 20, -35), -60) if loud else -45
        # a sound track that starts late counts as quiet too
        filters += ["-af", f"aresample=async=1:first_pts=0,silencedetect=n={floor}dB:d=0.7,volumedetect"]
    code, log = ffmpeg("-i", video, *filters, "-f", "null", "-")
    if code:
        rows.append(("FAIL", "the file has an error in it. Export it again."))
    if not sound:
        rows.append(("LOOK", "there is no sound in this file. Is that on purpose?"))
    else:
        peak, mean = (re.search(k + r": (-?[\d.]+) dB", log) for k in ("max_volume", "mean_volume"))
        if mean and float(mean[1]) < -30:
            rows.append(("LOOK", f"very quiet ({mean[1]} dB on average). Listen on a phone."))
        if peak and float(peak[1]) >= 0:
            rows.append(("LOOK", "the loudest parts hit the limit. Listen for crackle."))
        for s, e in pairs(log, "silence_start", "silence_end"):
            e = length if e is None else e
            where = "at the start" if s < 0.1 else "at the end" if e > length - 0.15 else "in the middle"
            rows.append(("LOOK", f"{e - s:.1f} s of quiet {where} ({clock(s)} to {clock(e)})"))
    for s, e in pairs(log, "black_start", "black_end"):
        rows.append(("LOOK" if s < 0.1 or (e or length) > length - 0.1 else "FAIL",
                     f"black screen from {clock(s)} to {clock(e if e is not None else length)}"))
    for s, e in pairs(log, "freeze_start", "freeze_end"):
        rows.append(("LOOK", f"the picture doesn't move from {clock(s)} to {clock(e if e is not None else length)}"))

    # words
    text = ""
    if a.captions:
        caps = captions(a.captions)
        text = " ".join(c[2] for c in caps)
        if not caps:
            rows.append(("FAIL", "I found no captions in that file."))
        for n, (s, e, t) in enumerate(caps):
            if not t:
                rows.append(("FAIL", f"empty caption at {clock(s)}"))
            if e <= s or e > length + 0.5:
                rows.append(("FAIL", f'caption time is off at {clock(s)}: "{t[:50]}"'))
            if n and s < caps[n - 1][1] - 0.05:
                rows.append(("LOOK", f'two captions at once at {clock(s)}: "{t[:50]}"'))
            if e > s and len(t) / (e - s) > 25:
                rows.append(("LOOK", f'too fast to read at {clock(s)}: "{t[:50]}"'))
        (out / "captions.txt").write_text("\n".join(f"{clock(s)}  {t}" for s, _, t in caps), encoding="utf-8")
    if a.script and text:
        want, got = words(read(a.script)), words(text)
        for op, i, j, k, m in difflib.SequenceMatcher(None, want, got, autojunk=False).get_opcodes():
            if op != "equal":
                rows.append(("LOOK", f'said: "{" ".join(want[max(i - 2, 0):j + 1])}" / captions: "{" ".join(got[max(k - 2, 0):m + 1])}"'))

    # pictures
    tall = h > w
    cell = 270 if tall else 480
    guide = ""
    if safe:
        top, right, bottom, left = safe
        paint = "color=red@0.35:t=fill"
        guide = (f",drawbox=0:0:iw:ih*{top}:{paint},drawbox=0:ih*(1-{bottom}):iw:ih*{bottom}:{paint}"
                 f",drawbox=0:0:iw*{left}:ih:{paint},drawbox=iw*(1-{right}):0:iw*{right}:ih:{paint}")
    cols, down = (6, 3) if tall else (4, 4)
    step = 1.0 if length <= 180 else length / 180
    ffmpeg("-i", video, "-vf", f"fps=1/{step},scale={cell}:-2,tile={cols}x{down}:padding=4", "-q:v", 3, out / "sheet-%02d.jpg")
    for name, at in (("first", 0), ("middle", length / 2), ("last", max(length - 0.2, 0))):
        ffmpeg("-ss", f"{at:.2f}", "-i", video, "-frames:v", 1, "-vf", f"scale=iw:ih{guide}", "-q:v", 2, out / f"{name}.jpg")
    for n, cut in enumerate(cuts, 1):
        if not 0 <= cut <= length:
            rows.append(("LOOK", f"there is no cut at {cut:g} seconds. The video is {length:.1f} seconds long."))
            continue
        s = max(cut - 0.5, 0)
        ffmpeg("-ss", f"{s:.2f}", "-t", 1, "-i", video, "-vf", f"fps=8,scale={cell}:-2,tile=8x1:padding=4", "-frames:v", 1,
               "-q:v", 3, out / f"cut-{n:02d}.jpg")
        if sound:
            ffmpeg("-ss", f"{max(cut - 2, 0):.2f}", "-t", 4, "-i", video, "-vn", "-ac", 1, out / f"cut-{n:02d}.wav")
        rows.append(("LOOK", f"the cut at {clock(cut)}: open cut-{n:02d}.jpg and listen for a clipped word"))

    rows.sort(key=lambda r: r[0] != "FAIL")
    lines = [f"{video.name}: {w}x{h}, {clock(length)}, {'sound' if sound else 'no sound'}",
             f"One picture every {step:.1f} s, left to right, top to bottom. Open every sheet.", ""]
    lines += [f"{k}  {t}" for k, t in rows] or ["Nothing measured looks wrong. Now watch it."]
    (out / "report.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines) + f"\n\nPictures: {out}")
    sys.exit(1 if any(r[0] == "FAIL" for r in rows) else 0)


if __name__ == "__main__":
    main()
