import asyncio
import json
from pathlib import Path
from typing import Any, Dict, Optional


async def probe_video_metadata(video_path: Path) -> Dict[str, Any]:
    """Run ffprobe to extract duration, resolution, and video codec."""
    cmd = [
        "ffprobe",
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(video_path),
    ]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, _ = await proc.communicate()
    if proc.returncode != 0 or not stdout:
        return {"duration_seconds": 0.0, "width": 0, "height": 0, "codec": ""}

    data = json.loads(stdout.decode("utf-8", errors="replace"))
    fmt = data.get("format", {})
    duration = float(fmt.get("duration", 0.0) or 0.0)

    width = 0
    height = 0
    codec = ""
    for stream in data.get("streams", []):
        if stream.get("codec_type") == "video":
            width = int(stream.get("width", 0) or 0)
            height = int(stream.get("height", 0) or 0)
            codec = str(stream.get("codec_name", "") or "")
            if duration == 0.0 and stream.get("duration"):
                duration = float(stream["duration"])
            break

    return {
        "duration_seconds": round(duration, 3),
        "width": width,
        "height": height,
        "codec": codec,
    }


async def generate_thumbnail(
    video_path: Path,
    output_path: Path,
    timestamp_seconds: float = 1.0,
) -> Optional[Path]:
    """Generate a compressed 480px-wide JPEG thumbnail using ffmpeg."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        str(max(0.0, timestamp_seconds)),
        "-i",
        str(video_path),
        "-vframes",
        "1",
        "-vf",
        "scale=480:-1",
        "-q:v",
        "4",
        str(output_path),
    ]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    await proc.communicate()
    if proc.returncode == 0 and output_path.exists():
        return output_path
    return None
