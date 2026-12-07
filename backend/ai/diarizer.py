import asyncio
import math
import os
import struct
import wave
from pathlib import Path
from typing import Any, Dict, List, Tuple


def _estimate_segment_f0_hz(samples: List[int], sample_rate: int) -> float:
    """Estimate fundamental frequency (F0) in Hz via normalized autocorrelation."""
    if len(samples) < 256:
        return 0.0
    # Use a center window of up to 4096 samples for speed
    mid = len(samples) // 2
    half = min(2048, mid)
    win = samples[mid - half : mid + half]
    energy = sum(x * x for x in win)
    if energy < 1e4:
        return 0.0

    min_lag = max(1, int(sample_rate / 320))  # 320 Hz
    max_lag = min(len(win) // 2, int(sample_rate / 75))  # 75 Hz
    if max_lag <= min_lag:
        return 0.0

    best_lag = min_lag
    best_corr = -1.0
    n = len(win)
    for lag in range(min_lag, max_lag + 1):
        corr = sum(win[i] * win[i + lag] for i in range(n - lag))
        if corr > best_corr:
            best_corr = corr
            best_lag = lag

    return sample_rate / best_lag if best_corr > 0 else 0.0


def _read_wav_mono_16bit(wav_path: Path) -> Tuple[int, List[int]]:
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        n_channels = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    total_samples = len(raw) // 2
    unpacked = struct.unpack(f"<{total_samples}h", raw)
    if n_channels == 1:
        return sr, list(unpacked)
    return sr, list(unpacked[::n_channels])


def _acoustic_diarize_segments(
    wav_path: Path,
    segments: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Cluster speakers by acoustic F0 pitch when pyannote.audio is not configured."""
    if not wav_path.exists() or not segments:
        return segments

    sr, samples = _read_wav_mono_16bit(wav_path)
    centroids: List[float] = []  # F0 centroids in Hz
    result = [dict(s) for s in segments]

    for seg in result:
        start_idx = max(0, int(float(seg.get("start", 0.0)) * sr))
        end_idx = min(len(samples), int(float(seg.get("end", 0.0)) * sr))
        f0 = _estimate_segment_f0_hz(samples[start_idx:end_idx], sr)
        if f0 <= 0.0:
            seg["speaker"] = "Speaker 1"
            continue

        # Match existing speaker centroid within 35 Hz
        matched_idx = None
        best_diff = math.inf
        for idx, c_hz in enumerate(centroids):
            diff = abs(c_hz - f0)
            if diff < 35.0 and diff < best_diff:
                best_diff = diff
                matched_idx = idx

        if matched_idx is None:
            centroids.append(f0)
            matched_idx = len(centroids) - 1
        else:
            centroids[matched_idx] = (centroids[matched_idx] + f0) / 2.0

        seg["speaker"] = f"Speaker {matched_idx + 1}"
        seg["estimated_gender"] = "Female" if f0 >= 165.0 else "Male"

    return result


def diarize_segments_sync(
    wav_path: Path,
    segments: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Run pyannote.audio diarization if configured, else acoustic F0 clustering."""
    hf_token = os.getenv("HF_TOKEN")
    if hf_token:
        try:
            from pyannote.audio import Pipeline  # type: ignore

            pipeline = Pipeline.from_pretrained(
                "pyannote/speaker-diarization-3.1",
                use_auth_token=hf_token,
            )
            diarization = pipeline(str(wav_path))
            turns = [
                (turn.start, turn.end, speaker)
                for turn, _, speaker in diarization.itertracks(yield_label=True)
            ]
            label_map: Dict[str, str] = {}
            out = [dict(s) for s in segments]
            for seg in out:
                s0, s1 = float(seg.get("start", 0.0)), float(seg.get("end", 0.0))
                best_spk = None
                best_overlap = 0.0
                for t0, t1, spk in turns:
                    overlap = max(0.0, min(s1, t1) - max(s0, t0))
                    if overlap > best_overlap:
                        best_overlap = overlap
                        best_spk = spk
                if best_spk:
                    if best_spk not in label_map:
                        label_map[best_spk] = f"Speaker {len(label_map) + 1}"
                    seg["speaker"] = label_map[best_spk]
            speakers = sorted({s.get("speaker", "Speaker 1") for s in out})
            return {"segments": out, "speakers": speakers, "engine": "pyannote"}
        except Exception:
            pass

    out = _acoustic_diarize_segments(wav_path, segments)
    speakers = sorted({s.get("speaker", "Speaker 1") for s in out})
    return {"segments": out, "speakers": speakers, "engine": "acoustic_f0"}


async def diarize_segments(
    wav_path: Path,
    segments: List[Dict[str, Any]],
) -> Dict[str, Any]:
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(
        None, lambda: diarize_segments_sync(wav_path, segments)
    )
