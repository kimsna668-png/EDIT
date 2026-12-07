import asyncio
from pathlib import Path
from typing import Any, Dict, List, Optional

_MODEL_CACHE: Dict[str, Any] = {}


async def extract_audio_wav(video_path: Path, output_wav: Path) -> Path:
    """Extract 16kHz mono PCM WAV from video using FFmpeg."""
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-vn",
        "-acodec",
        "pcm_s16le",
        "-ar",
        "16000",
        "-ac",
        "1",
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
            f"FFmpeg audio extraction failed: {stderr.decode('utf-8', errors='replace')}"
        )
    return output_wav


def _get_whisper_model(model_size: str = "base", device: str = "auto"):
    key = f"{model_size}:{device}"
    if key in _MODEL_CACHE:
        return _MODEL_CACHE[key]
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            "faster-whisper is not installed. Install with: pip install faster-whisper"
        ) from exc

    compute_type = "int8" if device == "cpu" else "default"
    model = WhisperModel(model_size, device=device, compute_type=compute_type)
    _MODEL_CACHE[key] = model
    return model


def transcribe_audio_sync(
    audio_path: Path,
    *,
    language: Optional[str] = None,
    model_size: str = "base",
    device: str = "auto",
) -> Dict[str, Any]:
    """Run Faster-Whisper ASR and return detected language + timestamped segments."""
    model = _get_whisper_model(model_size=model_size, device=device)
    lang_arg = None if (not language or language == "auto") else language
    segments_iter, info = model.transcribe(
        str(audio_path),
        language=lang_arg,
        vad_filter=True,
    )
    segments: List[Dict[str, Any]] = []
    for idx, seg in enumerate(segments_iter, start=1):
        segments.append(
            {
                "index": idx,
                "start": round(float(seg.start), 3),
                "end": round(float(seg.end), 3),
                "text": seg.text.strip(),
                "speaker": "Speaker 1",
            }
        )
    return {
        "detected_language": info.language,
        "language_probability": round(float(info.language_probability), 4),
        "segments": segments,
    }


async def transcribe_audio(
    audio_path: Path,
    *,
    language: Optional[str] = None,
    model_size: str = "base",
    device: str = "auto",
) -> Dict[str, Any]:
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(
        None,
        lambda: transcribe_audio_sync(
            audio_path,
            language=language,
            model_size=model_size,
            device=device,
        ),
    )
