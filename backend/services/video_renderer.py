import asyncio
from pathlib import Path
from typing import Callable, Optional

RESOLUTION_HEIGHTS = {
    "480p": 480,
    "720p": 720,
    "1080p": 1080,
    "4k": 2160,
}


async def render_translated_video(
    *,
    video_path: Path,
    audio_path: Optional[Path],
    output_mp4: Path,
    quality: str = "1080p",
    codec: str = "h264",
    burn_subtitles_path: Optional[Path] = None,
    is_cancelled: Optional[Callable[[], bool]] = None,
) -> Path:
    """Render final MP4 with H.264/H.265, AAC audio, target resolution, and faststart."""
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    height = RESOLUTION_HEIGHTS.get(quality.lower().strip(), 1080)
    vcodec = "libx265" if codec.lower().strip() in ("h265", "hevc") else "libx264"

    vf_parts = [f"scale=-2:{height}"]
    if burn_subtitles_path and burn_subtitles_path.exists():
        escaped = str(burn_subtitles_path).replace("\\", "/").replace(":", "\\:")
        vf_parts.append(f"subtitles='{escaped}'")

    cmd = ["ffmpeg", "-y", "-i", str(video_path)]
    if audio_path and audio_path.exists():
        cmd.extend(["-i", str(audio_path), "-map", "0:v:0", "-map", "1:a:0"])
    else:
        cmd.extend(["-map", "0:v:0", "-map", "0:a?"])

    cmd.extend(
        [
            "-vf",
            ",".join(vf_parts),
            "-c:v",
            vcodec,
            "-preset",
            "medium",
            "-crf",
            "22",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            "-shortest",
            str(output_mp4),
        ]
    )

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    while proc.returncode is None:
        if is_cancelled and is_cancelled():
            proc.terminate()
            await proc.wait()
            raise asyncio.CancelledError("Render cancelled by user")
        try:
            await asyncio.wait_for(proc.wait(), timeout=0.3)
        except asyncio.TimeoutError:
            continue

    if proc.returncode != 0 or not output_mp4.exists():
        stderr = await proc.stderr.read() if proc.stderr else b""
        raise RuntimeError(
            f"FFmpeg render failed: {stderr.decode('utf-8', errors='replace')}"
        )
    return output_mp4
