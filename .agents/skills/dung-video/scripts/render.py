import csv
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys

COLORS = ("17324D", "24596B", "375840", "70483C", "553F68")

def run(*args):
    subprocess.run(args, check=True)

def srt_time(ms):
    seconds, ms = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"

def load(path):
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    scenes = raw["scenes"]
    if not isinstance(scenes, list) or not 1 <= len(scenes) <= 12:
        raise ValueError("Provide 1 to 12 scenes")
    for i, scene in enumerate(scenes):
        seconds = scene["seconds"]
        if type(seconds) is not int or not 2 <= seconds <= 20:
            raise ValueError("Scene seconds must be an integer between 2 and 20")
        for k, max_length in (("title", 70), ("caption", 190)):
            t = scene[k]
            if not isinstance(t, str) or not 1 <= len(t.strip()) <= max_length or any(x in t for x in ('<', '>', '{', '}', chr(92))) or any(ord(x) < 32 and x != chr(10) for x in t):
                raise ValueError(f"Invalid {k} for scene {i+1}")
        if not re.fullmatch(r"[0-9a-fA-F]{6}", scene.get("color", COLORS[i % len(COLORS)])):
            raise ValueError("Use a six-digit hex color")
        start = scene.get("start", 0)
        if type(start) not in (int, float) or not math.isfinite(start) or start < 0:
            raise ValueError("start must be a finite non-negative offset in seconds")
        if "source" not in scene and start:
            raise ValueError("start requires source")
        if type(scene.get("keep_audio", True)) is not bool:
            raise ValueError("keep_audio must be true or false")
    return raw

def media_info(plan, scene):
    if "source" not in scene:
        return None, False
    source = Path(scene["source"])
    if source.is_absolute() or source.drive or ".." in source.parts:
        raise ValueError("source must be inside the manifest folder")
    base = plan.parent.resolve()
    source = (base / source).resolve()
    if not source.is_relative_to(base) or not source.is_file() or source.suffix.lower() not in {".mp4", ".mov", ".mkv", ".webm", ".m4v"}:
        raise ValueError("source must be an existing local video inside the manifest folder")
    data = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,duration:format=duration", "-of", "json", str(source)]))
    video = next((s for s in data.get("streams", []) if s["codec_type"] == "video"), None)
    if video is None:
        raise ValueError(f"No video stream: {source.name}")
    duration = float(video.get("duration") or data.get("format", {}).get("duration") or 0)
    if scene.get("start", 0) + scene["seconds"] > duration + 0.02:
        raise ValueError(f"Requested clip exceeds video duration: {source.name}")
    return source, scene.get("keep_audio", True) and any(s["codec_type"] == "audio" for s in data["streams"])

def verify(path, frames):
    data = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,nb_frames,codec_name", "-of", "json", str(path)]))
    v = data["streams"][0]
    if (v["width"], v["height"], int(v["nb_frames"]), v["codec_name"]) != (720, 1280, frames, "h264"):
        raise ValueError(f"Unexpected video metadata: {path}")

def render(plan, out):
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise RuntimeError("FFmpeg and FFprobe must be on PATH")
    raw = load(plan)
    media = [media_info(plan, scene) for scene in raw["scenes"]]
    has_audio = any(audio for _, audio in media)
    out.mkdir(parents=True, exist_ok=False)
    shots = out / "shots"
    shots.mkdir()
    (out / "plan.json").write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
    parts, captions, rows, cursor = [], [], [], 0
    title_style = "FontName=Arial,FontSize=26,PrimaryColour=&H00FFFFFF,Outline=1,Alignment=5,Bold=1"
    for i, scene in enumerate(raw["scenes"]):
        seconds = scene["seconds"]
        source, source_audio = media[i]
        color = scene.get("color", COLORS[i % len(COLORS)])
        title = shots / f"title-{i+1:02}.srt"
        title.write_text(f"1\n00:00:00,000 --> {srt_time(seconds*1000)}\n{scene['title'].strip()}\n", encoding="utf-8")
        clip = f"shot-{i+1:02}.mp4"
        if source:
            inputs = ["-ss", str(scene.get("start", 0)), "-i", str(source)]
            filters = [
                "fps=30",
                "scale=720:1280:force_original_aspect_ratio=decrease:force_divisible_by=2",
                "pad=720:1280:(ow-iw)/2:(oh-ih)/2",
                "setsar=1", "tpad=stop_mode=clone:stop_duration=0.1",
            ]
            scene_style = title_style.replace("Alignment=5", "Alignment=8,MarginV=28")
        else:
            inputs = ["-f", "lavfi", "-i", f"color=c=0x{color}:s=720x1280:r=30:d={seconds}"]
            filters, scene_style = [], title_style
        filters.append(f"subtitles={title.name}:force_style='{scene_style}'")
        audio_args = ["-an"]
        if has_audio:
            audio_map = "0:a:0"
            if not source_audio:
                inputs += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
                audio_map = "1:a:0"
            audio_args = ["-map", audio_map, "-af", "apad", "-c:a", "aac", "-ar", "48000", "-ac", "2"]
        subprocess.run(["ffmpeg", "-n", "-v", "error", *inputs,
                        "-map", "0:v:0", "-map_metadata", "-1", "-map_chapters", "-1",
                        "-vf", ",".join(filters), "-t", str(seconds), "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", *audio_args, clip], cwd=shots, check=True)
        verify(shots / clip, seconds * 30)
        parts.append(f"file 'shots/{clip}'")
        end = cursor + seconds * 1000
        cue = f"{srt_time(cursor)} --> {srt_time(end)}"
        captions.append(f"{i+1}\n{cue}\n{scene['caption'].strip()}\n")
        rows.append((clip, cursor, end, scene["title"]))
        cursor = end
    (out / "concat.txt").write_text("\n".join(parts) + "\n", encoding="utf-8")
    (out / "captions.srt").write_text("\n".join(captions), encoding="utf-8")
    with (out / "timeline.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("clip", "start_ms", "end_ms", "title"))
        writer.writerows(rows)
    subprocess.run(["ffmpeg", "-n", "-v", "error", "-f", "concat", "-safe", "1", "-i", "concat.txt", "-c", "copy", "-movflags", "+faststart", "clean.mp4"], cwd=out, check=True)
    style = "FontName=Arial,FontSize=18,Outline=2,Alignment=2,MarginV=45,MarginL=16,MarginR=16"
    subprocess.run(["ffmpeg", "-n", "-v", "error", "-i", "clean.mp4", "-c:a", "copy", "-vf", f"subtitles=captions.srt:force_style='{style}'", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "preview.mp4"], cwd=out, check=True)
    for name in ("clean.mp4", "preview.mp4"):
        verify(out / name, cursor * 30 // 1000)
        run("ffmpeg", "-v", "error", "-xerror", "-i", str(out / name), "-f", "null", "-")
    print(f"Verified {len(parts)} shots, {cursor/1000:g}s, 720x1280; audio: {has_audio}.")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python render.py plan.json new-output-folder")
    render(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
