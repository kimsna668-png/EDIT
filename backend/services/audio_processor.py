import asyncio
import importlib.util
from pathlib import Path
from typing import Optional


async def separate_bgm_sfx(
    original_wav: Path,
    bgm_output_wav: Path,
    work_dir: Path,
) -> Path:
    """Separate vocals from BGM/SFX using Demucs if available, else FFmpeg vocal attenuation."""
    bgm_output_wav.parent.mkdir(parents=True, exist_ok=True)
    if importlib.util.find_spec("demucs") is not None:
        cmd = [
            "python",
            "-m",
            "demucs",
            "--two-stems=vocals",
            "-o",
            str(work_dir),
            str(original_wav),
        ]
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        await proc.communicate()
        candidates = list(work_dir.rglob("no_vocals.wav"))
        if proc.returncode == 0 and candidates:
            bgm_output_wav.write_bytes(candidates[0].read_bytes())
            return bgm_output_wav

    # FFmpeg mid-channel vocal attenuation fallback (preserves stereo BGM/SFX)
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(original_wav),
        "-af",
        "stereotools=mlev=0.25",
        "-acodec",
        "pcm_s16le",
        "-ar",
        "44100",
        "-ac",
        "2",
        str(bgm_output_wav),
    ]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await proc.communicate()
    if proc.returncode != 0 or not bgm_output_wav.exists():
        raise RuntimeError(
            f"BGM separation failed: {stderr.decode('utf-8', errors='replace')}"
        )
    return bgm_output_wav


async def mix_audio_tracks(
    *,
    mode: str,  # mode_a | mode_b | mode_c
    original_audio: Optional[Path],
    dub_audio: Path,
    bgm_audio: Optional[Path],
    output_wav: Path,
    original_volume: float = 0.0,
    bgm_volume: float = 0.85,
    dub_volume: float = 1.0,
    fade_seconds: float = 0.5,
    normalize: bool = True,
) -> Path:
    """Mix original, BGM/SFX, and AI dubbing audio according to Mode A, B, or C."""
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    mode = mode.lower().strip()

    fade_filter = f",afade=t=in:st=0:d={fade_seconds:.2f}" if fade_seconds > 0 else ""
    norm_filter = ",loudnorm=I=-16:TP=-1.5:LRA=11" if normalize else ""

    if mode == "mode_a" or original_audio is None:
        # Mode A: Mute original dialogue, use new dubbing only
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(dub_audio),
            "-af",
            f"volume={dub_volume:.2f}{fade_filter}{norm_filter}",
            "-acodec",
            "pcm_s16le",
            "-ar",
            "44100",
            "-ac",
            "2",
            str(output_wav),
        ]
    elif mode == "mode_b" and bgm_audio is not None and bgm_audio.exists():
        # Mode B: Preserve separated BGM/SFX + new dubbing
        fc = (
            f"[0:a]volume={bgm_volume:.2f}[bgm];"
            f"[1:a]volume={dub_volume:.2f}[dub];"
            f"[bgm][dub]amix=inputs=2:duration=longest:dropout_transition=2"
            f"{fade_filter}{norm_filter}[out]"
        )
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(bgm_audio),
            "-i",
            str(dub_audio),
            "-filter_complex",
            fc,
            "-map",
            "[out]",
            "-acodec",
            "pcm_s16le",
            "-ar",
            "44100",
            "-ac",
            "2",
            str(output_wav),
        ]
    else:
        # Mode C: Mix original audio and translated voice
        eff_orig = original_volume if original_volume > 0 else 0.3
        fc = (
            f"[0:a]volume={eff_orig:.2f}[orig];"
            f"[1:a]volume={dub_volume:.2f}[dub];"
            f"[orig][dub]amix=inputs=2:duration=longest:dropout_transition=2"
            f"{fade_filter}{norm_filter}[out]"
        )
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(original_audio),
            "-i",
            str(dub_audio),
            "-filter_complex",
            fc,
            "-map",
            "[out]",
            "-acodec",
            "pcm_s16le",
            "-ar",
            "44100",
            "-ac",
            "2",
            str(output_wav),
        ]

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await proc.communicate()
    if proc.returncode != 0 or not output_wav.exists():
        raise RuntimeError(
            f"FFmpeg audio mix failed: {stderr.decode('utf-8', errors='replace')}"
        )
    return output_wav
