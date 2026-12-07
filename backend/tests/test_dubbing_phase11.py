import math
import struct
import wave
from pathlib import Path

import pytest

from ai import dubbing_engine


@pytest.mark.asyncio
async def test_multi_speaker_dubbing_consistency_and_sync(monkeypatch, tmp_path: Path):
    async def fake_synth(*, text, voice, speed, pitch, output_path: Path, output_format: str):
        sr = 24000
        n = int(sr * 0.4)
        freq = 300.0 if "Sreymom" in voice else 180.0
        samples = [int(8000 * math.sin(2 * math.pi * freq * i / sr)) for i in range(n)]
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(output_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))
        return output_path

    monkeypatch.setattr(dubbing_engine, "synthesize_tts", fake_synth)

    segments = [
        {"index": 1, "start": 0.0, "end": 0.6, "translated_text": "សួស្តី", "speaker": "Speaker 1"},
        {"index": 2, "start": 1.0, "end": 1.6, "translated_text": "បាទ សួស្តី", "speaker": "Speaker 2"},
        {"index": 3, "start": 2.0, "end": 2.6, "translated_text": "សុខសប្បាយទេ?", "speaker": "Speaker 1"},
    ]
    out_wav = tmp_path / "dubbed.wav"
    res = await dubbing_engine.generate_multi_speaker_dubbing(
        project_id="proj-1",
        segments=segments,
        speaker_voices={},
        work_dir=tmp_path / "work",
        output_wav=out_wav,
    )
    assert out_wav.exists()
    assert res["speaker_voice_map"]["Speaker 1"] == "km-KH-SreymomNeural"
    assert res["speaker_voice_map"]["Speaker 2"] == "km-KH-PisethNeural"
    assert res["segment_count"] == 3
