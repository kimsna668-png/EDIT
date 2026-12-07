import math
import struct
import wave
from pathlib import Path

import pytest

from ai.diarizer import diarize_segments


@pytest.mark.asyncio
async def test_diarize_separates_two_distinct_pitch_speakers(tmp_path: Path):
    wav_path = tmp_path / "two_speakers.wav"
    sr = 16000
    # 1s of 125 Hz (male range), then 1s of 225 Hz (female range)
    samples = []
    for i in range(sr):
        samples.append(int(12000 * math.sin(2 * math.pi * 125.0 * i / sr)))
    for i in range(sr):
        samples.append(int(12000 * math.sin(2 * math.pi * 225.0 * i / sr)))

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))

    segments = [
        {"index": 1, "start": 0.1, "end": 0.9, "text": "Hello"},
        {"index": 2, "start": 1.1, "end": 1.9, "text": "Hi there"},
    ]
    res = await diarize_segments(wav_path, segments)
    assert len(res["speakers"]) == 2
    assert res["segments"][0]["speaker"] == "Speaker 1"
    assert res["segments"][1]["speaker"] == "Speaker 2"
    assert res["segments"][0]["estimated_gender"] == "Male"
    assert res["segments"][1]["estimated_gender"] == "Female"
