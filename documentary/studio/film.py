"""Make a family documentary from a project folder. Run with no arguments for help.

  setup                  download the free voice (about 350 MB, once)
  voice PROJECT          speak film.txt and time every line. Add --silent for subtitles only
  check PROJECT          find missing credits, hidden highlights and cut-off labels
  stills PROJECT         save test pictures of every scene
  build PROJECT          make the film, subtitles file and phone copy. Add --jobs N to change speed
  verify PROJECT         check the finished film from start to end
  ruler PROJECT IMAGE    print pixel numbers over a picture. Add x y w h to zoom in
"""
import hashlib, json, os, re, subprocess, sys, urllib.request, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL = Path(os.environ.get("KOKORO_DIR", HERE / ".model"))
FILES = ["kokoro-v1.0.onnx", "voices-v1.0.bin"]
RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FPS, RATE = 24, 24000


def run(*cmd, **kw):
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


def node(project, *args, **kw):
    return run("node", HERE / "film.cjs", project, *args, **kw)


def read_script(path):
    """# chapter, = scene, ~ extra seconds of quiet, a blank line for a breath, anything else is one spoken line."""
    rows, chapter, scene, title = [], -1, None, None
    for raw in path.read_text(encoding="utf-8").splitlines():
        s = raw.strip()
        if s.startswith("# "):
            chapter, title = chapter + 1, s[2:]
        elif s.startswith("= "):
            scene = s[2:]
        elif s.startswith("~ "):
            rows[-1]["gap"] = float(s[2:])
        elif not s:
            if rows and rows[-1]["gap"] == 0.25:
                rows[-1]["gap"] = 0.8
        else:
            if scene is None or chapter < 0:
                raise SystemExit("film.txt must start with a # chapter and a = scene")
            rows.append({"text": s, "scene": scene, "ch": chapter, "gap": 0.25, **({"title": title} if title else {})})
            title = None
    if not rows:
        raise SystemExit("film.txt has no spoken lines")
    return rows


def setup():
    MODEL.mkdir(parents=True, exist_ok=True)
    for f in FILES:
        if (MODEL / f).exists():
            continue
        print("Downloading", f)
        part = MODEL / (f + ".part")
        urllib.request.urlretrieve(RELEASE + f, part)
        part.replace(MODEL / f)
    print("Voice ready in", MODEL)


def voice(project, film, silent):
    import numpy as np

    rows, build = read_script(project / "film.txt"), project / "build"
    cache = build / "lines"
    cache.mkdir(parents=True, exist_ok=True)
    settings, clips = film.get("voice", {}), []
    if silent:
        clips = [np.zeros(int(RATE * max(1.6, 0.6 + len(r["text"].split()) / 2.6))) for r in rows]
    else:
        import soundfile as sf
        from say import sounds

        if not all((MODEL / f).exists() for f in FILES):
            raise SystemExit("Run setup first, or use --silent for a film with subtitles only")
        from kokoro_onnx import Kokoro

        names = project / "names.json"
        names = json.loads(names.read_text(encoding="utf-8")) if names.exists() else {}
        name, speed = settings.get("name", "af_heart"), settings.get("speed", 0.95)
        lang, engine, fresh = "en-gb" if name[0] == "b" else "en-us", Kokoro(str(MODEL / FILES[0]), str(MODEL / FILES[1])), 0
        for r in rows:
            exact = sounds(engine.tokenizer, r["text"], names, lang)
            path = cache / (hashlib.sha256(f"{exact}|{name}|{speed}".encode()).hexdigest()[:16] + ".wav")
            if not path.exists():  # only lines you changed are spoken again
                a, _ = engine.create(exact, voice=name, speed=speed, lang=lang, is_phonemes=True)
                a = np.asarray(a, dtype=float)
                loud = np.flatnonzero(abs(a) > 0.01)
                sf.write(path, a[max(0, loud[0] - 600) : loud[-1] + 1800], RATE)
                fresh += 1
            clips.append(sf.read(path)[0])
        print(f"Spoke {fresh} new line(s), reused {len(rows) - fresh}")
    sound, t = [], 0

    def add(a):
        nonlocal t
        sound.append(a)
        t += len(a)

    for r, clip in zip(rows, clips):
        if "title" in r:
            r["chapter"] = t / RATE
            add(np.zeros(int(RATE * (4.0 if r["ch"] else 2.0))))  # room for the chapter title
        r["start"] = t / RATE
        add(clip)
        r["end"] = t / RATE
        add(np.zeros(int(RATE * r["gap"])))
    whole = np.concatenate(sound)
    whole = whole / max(1e-9, abs(whole).max()) * 0.85
    with wave.open(str(build / "voice.wav"), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(RATE)
        w.writeframes((whole * 32767).astype("<i2").tobytes())
    (build / "timing.json").write_text(json.dumps({"total": t / RATE, "silent": silent, "lines": rows}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(rows)} lines, {t / RATE / 60:.1f} minutes before the credits")


def subtitles(timing, path):
    def clock(s):
        ms = round(s * 1000)
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"

    path.write_text("\n".join(f"{i}\n{clock(l['start'])} --> {clock(l['end'] + 0.2)}\n{l['text']}\n" for i, l in enumerate(timing["lines"], 1)), encoding="utf-8")


def make_music(film, timing, seconds, path):
    import numpy as np
    from music import RATE as R, score

    scenes, lines = film.get("quiet", []), timing["lines"]
    quiet = [(min(l["start"] for l in lines if l["scene"] == s), max(l["end"] for l in lines if l["scene"] == s) + 1) for s in scenes]
    data = score([l["chapter"] for l in lines if "chapter" in l] + [timing["total"]], seconds, quiet)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(R)
        w.writeframes((data * 32767).astype("<i2").tobytes())


def build(project, film, jobs):
    node(project, "check")
    out, timing = project / "build", json.loads((project / "build/timing.json").read_text(encoding="utf-8"))
    frames = int(node(project, "length", capture_output=True, text=True).stdout)
    seconds, parts = frames / FPS, max(jobs, min(16, frames // 480 + 1))
    make_music(film, timing, seconds, out / "music.wav")
    print(f"Drawing {frames} frames in {parts} parts, {jobs} at a time")
    cuts = [frames * i // parts for i in range(parts + 1)]

    def part(i):
        node(project, "frames", out / f"part{i}.mp4", cuts[i], cuts[i + 1])
        print(f"  part {i + 1} of {parts} done", flush=True)

    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(part, range(parts)))
    (out / "parts.txt").write_text("".join(f"file 'part{i}.mp4'\n" for i in range(parts)))
    end = f"atrim=duration={seconds},afade=t=out:st={max(0, seconds - 3)}:d=3"
    if timing["silent"]:
        sound = f"[2:a]aresample=48000,volume=-1dB,{end}[a]"
    else:  # the music dips whenever the voice speaks
        sound = (
            "[1:a]aresample=48000,highpass=f=70,loudnorm=I=-17:TP=-2:LRA=9,aresample=48000,apad,asplit[v][k];"
            "[2:a]aresample=48000,volume=-7dB[m];[m][k]sidechaincompress=threshold=0.03:ratio=4:attack=60:release=700[d];"
            f"[v][d]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.89:level=false,{end}[a]"
        )
    ff = ["ffmpeg", "-v", "error", "-y"]
    run(*ff, "-f", "concat", "-safe", "0", "-i", out / "parts.txt", "-i", out / "voice.wav", "-i", out / "music.wav", "-filter_complex", sound, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-movflags", "+faststart", out / "film.mp4")
    run(*ff, "-i", out / "film.mp4", "-vf", "scale=1280:720:flags=lanczos,hqdn3d=1.5:1:3:3", "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-maxrate", "1400k", "-bufsize", "4M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out / "film-phone.mp4")
    subtitles(timing, out / "film.srt")
    for i in range(parts):
        (out / f"part{i}.mp4").unlink()
    print(f"Done: {out / 'film.mp4'}")
    verify(project)


def verify(project):
    ok, want = True, int(node(project, "length", capture_output=True, text=True).stdout)
    for name in ["film.mp4", "film-phone.mp4"]:
        f = project / "build" / name
        info = json.loads(run("ffprobe", "-v", "error", "-show_entries", "stream=codec_type,nb_frames,duration,width,height", "-of", "json", f, capture_output=True, text=True).stdout)["streams"]
        v, a = (next(s for s in info if s["codec_type"] == k) for k in ("video", "audio"))
        errors = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "null", "-"], capture_output=True, text=True).stderr.strip()
        good = not errors and int(v["nb_frames"]) == want and abs(float(v["duration"]) - float(a["duration"])) < 0.2
        ok &= good
        print("PASS" if good else "FAIL", name, f"{v['width']}x{v['height']}", f"{float(v['duration']):.1f} seconds", f"{f.stat().st_size / 1e6:.0f} MB", errors[:200])
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(project / "build/film.mp4"), "-vn", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    print("Loudness", re.findall(r"I:\s+(-?[\d.]+ LUFS)", log)[-1], "(about -16 to -20 is comfortable)")
    if not ok:
        raise SystemExit(1)


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        return print(__doc__)
    sys.path.insert(0, str(HERE))
    command, rest = argv[0], argv[1:]
    if command == "setup":
        return setup()
    if not rest or not (Path(rest[0]) / "film.json").exists():
        raise SystemExit("Give the project folder. It needs film.txt and film.json")
    project = Path(rest[0]).resolve()
    film = json.loads((project / "film.json").read_text(encoding="utf-8"))
    if command == "voice":
        voice(project, film, "--silent" in rest)
    elif command == "check":
        node(project, "check")
    elif command == "stills":
        node(project, "stills", project / "build/stills", *rest[1:])
    elif command == "build":
        build(project, film, int(rest[rest.index("--jobs") + 1]) if "--jobs" in rest else max(1, min(4, (os.cpu_count() or 2) // 2)))
    elif command == "verify":
        verify(project)
    elif command == "ruler":
        (project / "build").mkdir(exist_ok=True)
        node(project, "ruler", rest[1], project / "build" / f"ruler-{rest[1]}.jpg", *rest[2:])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except subprocess.CalledProcessError as e:
        sys.exit(e.returncode)
