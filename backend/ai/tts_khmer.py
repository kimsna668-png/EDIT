import asyncio
import re
from pathlib import Path
from typing import Any, Dict, List

KHMER_VOICES: List[Dict[str, Any]] = [
    {
        "voice_id": "km-KH-SreymomNeural",
        "name": "Sreymom (Khmer Natural Female)",
        "language": "km-KH",
        "gender": "Female",
        "provider": "edge_tts",
        "supports_speed": True,
        "supports_pitch": True,
        "supports_emotion": False,
    },
    {
        "voice_id": "km-KH-PisethNeural",
        "name": "Piseth (Khmer Natural Male)",
        "language": "km-KH",
        "gender": "Male",
        "provider": "edge_tts",
        "supports_speed": True,
        "supports_pitch": True,
        "supports_emotion": False,
    },
]


def format_rate(speed: float) -> str:
    pct = int(round((speed - 1.0) * 100))
    return f"{pct:+d}%"


def format_pitch(pitch_hz: float) -> str:
    hz = int(round(pitch_hz))
    return f"{hz:+d}Hz"


def split_khmer_sentences(text: str) -> List[str]:
    """Split paragraph into sentence-level chunks preserving Khmer '។'."""
    parts = re.split(r"(?<=[។.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


async def _convert_mp3_to_wav(mp3_path: Path, wav_path: Path) -> Path:
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(mp3_path),
        "-acodec",
        "pcm_s16le",
        "-ar",
        "24000",
        "-ac",
        "1",
        str(wav_path),
    ]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await proc.communicate()
    if proc.returncode != 0 or not wav_path.exists():
        raise RuntimeError(
            f"FFmpeg MP3->WAV conversion failed: {stderr.decode('utf-8', errors='replace')}"
        )
    return wav_path


async def synthesize_tts(
    *,
    text: str,
    voice: str = "km-KH-SreymomNeural",
    speed: float = 1.0,
    pitch: float = 0.0,
    output_path: Path,
    output_format: str = "mp3",
) -> Path:
    """Synthesize Khmer or multilingual speech via edge-tts, outputting MP3 or WAV."""
    try:
        import edge_tts
    except ImportError as exc:
        raise RuntimeError(
            "edge-tts is not installed. Install with: pip install edge-tts"
        ) from exc

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fmt = output_format.lower().strip()
    mp3_target = output_path if fmt == "mp3" else output_path.with_suffix(".tmp.mp3")

    communicate = edge_tts.Communicate(
        text=text.strip(),
        voice=voice,
        rate=format_rate(speed),
        pitch=format_pitch(pitch),
    )
    await communicate.save(str(mp3_target))

    if fmt == "wav":
        await _convert_mp3_to_wav(mp3_target, output_path)
        mp3_target.unlink(missing_ok=True)
        return output_path
    return mp3_target
