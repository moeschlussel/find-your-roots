"""Cut private, original-voice WAV drafts from a human or assistant's time-coded interview log."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile
import wave


def fingerprint(path):
    digest = hashlib.sha256()
    with path.open("rb") as src:
        for block in iter(lambda: src.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def private_path(path):
    path = Path(path).resolve()
    require(not path.is_relative_to(Path(__file__).resolve().parents[1]) and
            not any((p / ".git").exists() for p in (path, *path.parents)),
            "Use a private case folder outside Git.")
    return path


def label(value):
    return isinstance(value, str) and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", value)


def selected(log):
    require(label(log.get("interview")), "Use a short interview ID.")
    require(log.get("private_edit_allowed") is True, "Check permission to keep and edit this recording.")
    last = 0
    clips = []
    seen = set()
    for row in log["segments"]:
        start, end = row["start"], row["end"]
        require(all(type(t) in (int, float) and math.isfinite(t) for t in (start, end))
                and last <= start < end, "Use ordered, non-overlapping ranges in seconds.")
        last = end
        require(row["kind"] in ("story", "research", "hold"), "Unknown segment type.")
        if row["kind"] != "story":
            require(row.get("cut", False) is False, "Research and held segments must stay private.")
            continue
        if row.get("cut") is not True:
            continue
        require(label(row.get("id")) and row["id"] not in seen, "Use unique clip IDs.")
        require(label(row.get("speaker")) and row.get("people") and isinstance(row["people"], list)
                and all(label(person) for person in row["people"]), "Use speaker and subject IDs.")
        seen.add(row["id"])
        clips.append({k: row[k] for k in ("id", "speaker", "people", "start", "end")})
    require(clips, "No story selected for a private draft.")
    return clips


def cut(source, log, destination):
    source, destination = map(private_path, (source, destination))
    require(source.is_file() and source.suffix.lower() in
            (".aac", ".flac", ".wav", ".m4a", ".mov", ".mp3", ".mp4", ".ogg", ".opus", ".webm"),
            "Choose a local recording.")
    require(not destination.exists(), "Use a new private output folder.")
    clips = selected(log)
    original = fingerprint(source)
    require(log.get("sha256") == original, "Check the recording. Its fingerprint differs from the log.")
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        folder = Path(tmp)
        for clip in clips:
            name = clip["id"] + ".wav"
            path = folder / name
            length = clip["end"] - clip["start"]
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n",
                            "-protocol_whitelist", "file,pipe", "-i", str(source),
                            "-ss", str(clip["start"]), "-t", str(length), "-map", "0:a:0",
                            "-vn", "-sn", "-dn", "-map_metadata", "-1", "-map_chapters", "-1",
                            "-c:a", "pcm_s16le", "-fflags", "+bitexact", str(path)],
                           check=True, stderr=subprocess.PIPE)
            with wave.open(str(path), "rb") as audio:
                actual = audio.getnframes() / audio.getframerate()
                require(actual > 0 and abs(actual - length) < 0.02, "The selected range is incomplete.")
            clip.update(file=name, sha256=fingerprint(path), status="private-draft")
        require(fingerprint(source) == original, "Recording changed while cutting.")
        manifest = dict(interview=log["interview"], source_sha256=original, clips=clips)
        (folder / "clips.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
        require(not destination.exists(), "Destination already exists.")
        folder.rename(destination)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path)
    parser.add_argument("log", nargs="?", type=Path)
    parser.add_argument("output", nargs="?", type=Path)
    args = parser.parse_args()
    if args.log is None and args.output is None:
        print(fingerprint(private_path(args.recording)))
        return
    if not args.log or not args.output:
        parser.error("Provide both the private log and a new output folder.")
    log = json.loads(private_path(args.log).read_text(encoding="utf-8"))
    manifest = cut(args.recording, log, args.output)
    print(f"Created {len(manifest['clips'])} private drafts. Listen to each before any use.")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError, wave.Error) as exc:
        raise SystemExit(f"Stopped. Check the recording, permissions, log, output folder and FFmpeg. {type(exc).__name__}: {exc}")
