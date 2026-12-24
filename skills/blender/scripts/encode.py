"""Encode an explicit inclusive range of frame_####.png files as silent H.264."""
import argparse
import json
import subprocess
from fractions import Fraction
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("frames", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("--start", type=int, default=1)
parser.add_argument("--end", type=int, required=True)
parser.add_argument("--fps", type=Fraction, required=True)
parser.add_argument("--crf", type=int, default=18)
args = parser.parse_args()
out = args.output.absolute()
if args.start < 0 or args.end < args.start or args.fps <= 0 or not 0 <= args.crf <= 51:
    parser.error("Invalid frame range, frame rate or CRF")
if out.suffix != ".mp4" or out.exists():
    parser.error("Choose a new .mp4 file")
for number in range(args.start, args.end + 1):
    frame = args.frames / f"frame_{number:04d}.png"
    if not frame.is_file() or not frame.stat().st_size:
        parser.error(f"Missing or empty frame: {frame}")
count = args.end - args.start + 1
out.parent.mkdir(parents=True, exist_ok=True)
subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-n", "-framerate", str(args.fps),
                "-start_number", str(args.start), "-i", str(args.frames.absolute() / "frame_%04d.png"),
                "-frames:v", str(count), "-an", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                "-c:v", "libx264", "-crf", str(args.crf), "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", str(out)], check=True)
info = json.loads(subprocess.check_output([
    "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
    "stream=codec_name,width,height,avg_frame_rate,nb_frames,duration,pix_fmt",
    "-of", "json", str(out)]))["streams"][0]
print(json.dumps(info))
if int(info["nb_frames"]) != count or Fraction(info["avg_frame_rate"]) != args.fps:
    raise RuntimeError("Unexpected output frame count or rate")
