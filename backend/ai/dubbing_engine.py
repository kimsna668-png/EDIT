import asyncio
import struct
import wave
from pathlib import Path
from typing import Any, Callable, Coroutine, Dict, List, Optional

from ai.tts_khmer import synthesize_tts

DEFAULT_SPEAKER_VOICES: List[Dict[str, Any]] = [
    {"voice_id": "km-KH-SreymomNeural", "gender": "Female", "speed": 1.0, "pitch": 0.0},
    {"voice_id": "km-KH-PisethNeural", "gender": "Male", "speed": 1.0, "pitch": 0.0},
]


def resolve_speaker_voice(
    speaker_id: str,
    speaker_voices: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Return consistent voice assignment for a speaker across the entire project."""
    if speaker_id in speaker_voices:
        return speaker_voices[speaker_id]
    # Deterministic assignment by speaker number
    digits = "".join(ch for ch in speaker_id if ch.isdigit())
    idx = (int(digits) - 1) if digits else 0
    return DEFAULT_SPEAKER_VOICES[idx % len(DEFAULT_SPEAKER_VOICES)]


async def _fit_clip_to_slot(
    clip_wav: Path,
    fitted_wav: Path,
    max_duration_sec: float,
) -> Path:
    """Time-compress clip with FFmpeg atempo if it exceeds the subtitle time slot."""
    with wave.open(str(clip_wav), "rb") as wf:
        dur = wf.getnframes() / float(wf.getframerate() or 24000)

    if max_duration_sec <= 0.15 or dur <= max_duration_sec:
        return clip_wav

    ratio = min(2.0, max(1.0, dur / max_duration_sec))
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(clip_wav),
        "-filter:a",
        f"atempo={ratio:.3f}",
        "-acodec",
        "pcm_s16le",
        "-ar",
        "24000",
        "-ac",
        "1",
        str(fitted_wav),
    ]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    await proc.communicate()
    if proc.returncode == 0 and fitted_wav.exists():
        return fitted_wav
    return clip_wav


def _assemble_pcm_timeline(
    placements: List[tuple[float, Path]],
    output_wav: Path,
    sample_rate: int = 24000,
) -> Path:
    """Place synchronized 24kHz mono PCM clips onto a single timeline WAV."""
    max_end_sample = sample_rate  # minimum 1s
    clips_data: List[tuple[int, List[int]]] = []

    for start_sec, wav_path in placements:
        if not wav_path.exists():
            continue
        with wave.open(str(wav_path), "rb") as wf:
            raw = wf.readframes(wf.getnframes())
        samples = list(struct.unpack(f"<{len(raw) // 2}h", raw))
        start_sample = max(0, int(round(start_sec * sample_rate)))
        max_end_sample = max(max_end_sample, start_sample + len(samples))
        clips_data.append((start_sample, samples))

    timeline = [0] * max_end_sample
    for start_sample, samples in clips_data:
        for i, val in enumerate(samples):
            pos = start_sample + i
            mixed = timeline[pos] + val
            if mixed > 32767:
                mixed = 32767
            elif mixed < -32768:
                mixed = -32768
            timeline[pos] = mixed

    output_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output_wav), "wb") as out_wf:
        out_wf.setnchannels(1)
        out_wf.setsampwidth(2)
        out_wf.setframerate(sample_rate)
        out_wf.writeframes(struct.pack(f"<{len(timeline)}h", *timeline))
    return output_wav


async def generate_multi_speaker_dubbing(
    *,
    project_id: str,
    segments: List[Dict[str, Any]],
    speaker_voices: Dict[str, Dict[str, Any]],
    work_dir: Path,
    output_wav: Path,
    on_progress: Optional[Callable[[float, str], Coroutine[Any, Any, None]]] = None,
) -> Dict[str, Any]:
    """Generate and synchronize multi-speaker AI dubbing track."""
    work_dir.mkdir(parents=True, exist_ok=True)
    placements: List[tuple[float, Path]] = []
    used_voices: Dict[str, str] = {}
    total = max(1, len(segments))

    for idx, seg in enumerate(segments, start=1):
        text = str(seg.get("translated_text") or seg.get("text") or "").strip()
        if not text:
            continue
        speaker = str(seg.get("speaker") or "Speaker 1")
        vcfg = resolve_speaker_voice(speaker, speaker_voices)
        voice_id = str(vcfg.get("voice_id", "km-KH-SreymomNeural"))
        used_voices[speaker] = voice_id

        raw_clip = work_dir / f"seg_{idx:04d}.wav"
        fitted_clip = work_dir / f"seg_{idx:04d}_fit.wav"
        await synthesize_tts(
            text=text,
            voice=voice_id,
            speed=float(vcfg.get("speed", 1.0)),
            pitch=float(vcfg.get("pitch", 0.0)),
            output_path=raw_clip,
            output_format="wav",
        )
        start_sec = float(seg.get("start", 0.0))
        end_sec = float(seg.get("end", start_sec + 2.0))
        final_clip = await _fit_clip_to_slot(
            raw_clip, fitted_clip, max(0.2, end_sec - start_sec)
        )
        placements.append((start_sec, final_clip))

        if on_progress:
            await on_progress(
                idx / total,
                f"Step 10-11: Dubbed & synced {idx}/{total} ({speaker})",
            )

    _assemble_pcm_timeline(placements, output_wav)
    return {
        "project_id": project_id,
        "dub_wav_path": str(output_wav),
        "speaker_voice_map": used_voices,
        "segment_count": len(placements),
    }
