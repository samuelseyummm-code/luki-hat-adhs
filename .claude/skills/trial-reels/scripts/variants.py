"""Make a finished reel look like a new video, for one more trial: its own speed (pitch kept), punch-in zoom, a light
tint and a very light filter, and optionally a new text hook. Instagram flags trial reels that repeat a video, and a
new hook alone isn't enough: every variant of one video takes a different look number.

    python3 variants.py <reel.mp4> <out.mp4> <look> [--hook "TEXT"] [--hook-secs 3] [--hook-y 0.12] [--hook-full]
                        [--no-zoom] [--draft]

look: 0, 1, 2 ... (0-7 are hand-tuned; past 7 each number makes its own). --hook draws a new text hook at the top for
the first seconds (4-6 words reads best); --hook-y moves it (0 = top edge, 0.5 = middle, as a share of the
height); --hook-full makes its box the full width of the frame, to cover a hook the reel already has there. --no-zoom for reels whose text runs to the edge of the frame. --draft: a
fast 480p file to check. Needs ffmpeg; the hook needs Pillow (in the skill's environment). Last line: DONE <out>.
"""
import argparse, os, pathlib, random, shutil, subprocess, sys, tempfile

HOME = pathlib.Path(os.environ.get("TRIAL_REELS_HOME", pathlib.Path.home() / ".trial-reels"))
PY = HOME / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")

# speed, zoom, tint, filter: neighbours differ in every column; speed stays at 2-5 % so nobody hears it
LOOKS = [
    (1.03, 1.04, "colorbalance=rs=0.04:bs=-0.03:rm=0.02", "vignette=PI/8"),
    (1.045, 1.07, "colorbalance=rs=-0.04:bs=0.05:bm=0.03", "noise=alls=3:allf=t"),
    (1.025, 1.03, "eq=saturation=1.10:gamma=0.98", "colorbalance=rh=-0.015:bh=0.02"),
    (1.05, 1.06, "hue=h=8:s=1.04", "eq=contrast=1.04"),
    (1.035, 1.05, "eq=saturation=0.92:gamma=1.03", "unsharp=5:5:0.4:5:5:0.0"),
    (1.02, 1.08, "hue=h=-8:s=1.06", "noise=alls=2:allf=t"),
    (1.04, 1.04, "colorbalance=gs=0.03:gm=0.02:bh=-0.02", "vignette=PI/7"),
    (1.03, 1.02, "colortemperature=temperature=5800", "eq=contrast=0.97:brightness=0.01"),
]
FONTS = ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
         "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf"]


def look(n):
    if n < len(LOOKS):
        return LOOKS[n]
    r = random.Random(n)
    return (round(r.uniform(1.02, 1.05), 3), round(r.uniform(1.02, 1.08), 3),
            f"colorbalance=rs={r.uniform(-.04, .04):.3f}:gs={r.uniform(-.03, .03):.3f}:bs={r.uniform(-.04, .04):.3f}",
            r.choice(["vignette=PI/8", "noise=alls=2:allf=t", "eq=contrast=1.03", "unsharp=5:5:0.3:5:5:0.0"]))


def size(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                          "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout.strip()
    w, h = out.split(",")[:2]
    return int(w), int(h)


def has_audio(path):
    return bool(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                                "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout.strip())


def hook_png(text, w, path, full=False):
    """The hook as a picture: bold white words on a red box, wrapped to fit, as wide as the text needs."""
    from PIL import Image, ImageDraw, ImageFont
    px = max(24, w // 16)
    font = next((ImageFont.truetype(f, px) for f in FONTS if os.path.exists(f)), None) or ImageFont.load_default(px)
    words, lines, line = text.split(), [], ""
    draw = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    for word in words:
        test = f"{line} {word}".strip()
        if draw.textlength(test, font=font) > w * 0.8 and line:
            lines.append(line)
            line = word
        else:
            line = test
    lines.append(line)
    pad, gap = px // 2, px // 4
    tw = int(max(draw.textlength(l, font=font) for l in lines))
    th = len(lines) * px + (len(lines) - 1) * gap
    img = Image.new("RGBA", (w if full else tw + 2 * pad, th + 2 * pad), (252, 0, 38, 255))
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        lw = d.textlength(l, font=font)
        d.text(((img.width - lw) / 2, pad + i * (px + gap) - px * 0.1), l, font=font, fill="white")
    img.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("reel")
    ap.add_argument("out")
    ap.add_argument("look", type=int)
    ap.add_argument("--hook")
    ap.add_argument("--hook-secs", type=float, default=3)
    ap.add_argument("--hook-y", type=float, default=0.12)
    ap.add_argument("--hook-full", action="store_true")
    ap.add_argument("--no-zoom", action="store_true")
    ap.add_argument("--draft", action="store_true")
    a = ap.parse_args()
    if not shutil.which("ffmpeg"):
        sys.exit("FAILED - ffmpeg isn't installed (Mac: brew install ffmpeg; Windows: winget install ffmpeg)")
    if a.hook:
        try:
            import PIL  # noqa: F401
        except ImportError:
            if PY.exists() and pathlib.Path(sys.prefix).resolve() != (HOME / "venv").resolve():
                sys.exit(subprocess.run([str(PY), __file__, *sys.argv[1:]]).returncode)
            sys.exit("FAILED - the hook needs Pillow: pip install pillow")
    speed, zoom, tint, flt = look(a.look)
    if a.no_zoom:
        zoom = 1.0
    w, h = size(a.reel)
    ow, oh = (w * 480 // h // 2 * 2, 480) if a.draft else (w, h)
    v = (f"[0:v]setpts=PTS/{speed},scale=ceil(iw*{zoom}/2)*2:ceil(ih*{zoom}/2)*2,crop={w}:{h},"
         f"{tint},{flt},format=yuv420p,scale={ow}:{oh}[v0]")
    inputs, last = ["-i", a.reel], "[v0]"
    tmp = tempfile.mkdtemp()
    if a.hook:
        png = os.path.join(tmp, "hook.png")
        hook_png(a.hook, ow, png, a.hook_full)
        inputs += ["-i", png]
        v += f";{last}[1:v]overlay=(W-w)/2:H*{a.hook_y}:enable='lt(t,{a.hook_secs})'[v1]"
        last = "[v1]"
    graph = v + (f";[0:a]atempo={speed}[a0]" if has_audio(a.reel) else "")
    cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", graph, "-map", last]
    if has_audio(a.reel):
        cmd += ["-map", "[a0]", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast" if a.draft else "medium", "-crf", "28" if a.draft else "17",
            "-movflags", "+faststart", "-map_metadata", "-1", a.out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode:
        sys.exit(f"FAILED - ffmpeg: {r.stderr.strip()[-600:]}")
    print(f"look {a.look}: speed {speed}x, zoom {zoom}x" + (f", hook '{a.hook}'" if a.hook else ""))
    print(f"DONE {a.out}")


if __name__ == "__main__":
    main()
