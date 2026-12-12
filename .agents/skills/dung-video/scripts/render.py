import csv
import json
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
    return raw

def verify(path, frames):
    data = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,nb_frames,codec_name", "-of", "json", str(path)]))
    v = data["streams"][0]
    if (v["width"], v["height"], int(v["nb_frames"]), v["codec_name"]) != (720, 1280, frames, "h264"):
        raise ValueError(f"Unexpected video metadata: {path}")

def render(plan, out):
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise RuntimeError("FFmpeg and FFprobe must be on PATH")
    raw = load(plan)
    out.mkdir(parents=True, exist_ok=False)
    shots = out / "shots"
    shots.mkdir()
    (out / "plan.json").write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
    parts, captions, rows, cursor = [], [], [], 0
    title_style = "FontName=Arial,FontSize=26,PrimaryColour=&H00FFFFFF,Outline=1,Alignment=5,Bold=1"
    for i, scene in enumerate(raw["scenes"]):
        seconds = scene["seconds"]
        color = scene.get("color", COLORS[i % len(COLORS)])
        title = shots / f"title-{i+1:02}.srt"
        title.write_text(f"1\n00:00:00,000 --> {srt_time(seconds*1000)}\n{scene['title'].strip()}\n", encoding="utf-8")
        clip = f"shot-{i+1:02}.mp4"
        subprocess.run(["ffmpeg", "-n", "-v", "error", "-f", "lavfi", "-i", f"color=c=0x{color}:s=720x1280:r=30:d={seconds}", "-vf", f"subtitles={title.name}:force_style='{title_style}'", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", clip], cwd=shots, check=True)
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
    subprocess.run(["ffmpeg", "-n", "-v", "error", "-i", "clean.mp4", "-vf", f"subtitles=captions.srt:force_style='{style}'", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "preview.mp4"], cwd=out, check=True)
    for name in ("clean.mp4", "preview.mp4"):
        verify(out / name, cursor * 30 // 1000)
        run("ffmpeg", "-v", "error", "-xerror", "-i", str(out / name), "-f", "null", "-")
    print(f"Verified {len(parts)} shots, {cursor/1000:g}s, 720x1280, no audio.")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python render.py plan.json new-output-folder")
    render(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
