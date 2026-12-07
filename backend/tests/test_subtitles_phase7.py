import subprocess
from pathlib import Path

import pytest

from ai.asr_whisper import extract_audio_wav
from services.subtitle_service import export_subtitles, parse_srt


def test_subtitle_export_and_parse_khmer_unicode():
    segments = [
        {
            "index": 1,
            "start": 0.5,
            "end": 3.25,
            "text": "Hello everyone.",
            "translated_text": "សួស្តីអ្នកទាំងអស់គ្នា។",
            "speaker": "Speaker 1",
        }
    ]
    srt = export_subtitles(segments, fmt="srt", bilingual=True)
    assert "00:00:00,500 --> 00:00:03,250" in srt
    assert "សួស្តីអ្នកទាំងអស់គ្នា។" in srt

    vtt = export_subtitles(segments, fmt="vtt")
    assert vtt.startswith("WEBVTT")

    ass = export_subtitles(segments, fmt="ass")
    assert "Noto Sans Khmer" in ass

    txt = export_subtitles(segments, fmt="txt")
    assert "សួស្តីអ្នកទាំងអស់គ្នា។" in txt

    txt_bilingual = export_subtitles(segments, fmt="txt", bilingual=True)
    assert "Hello everyone." in txt_bilingual
    assert "សួស្តីអ្នកទាំងអស់គ្នា។" in txt_bilingual

    parsed = parse_srt(srt)
    assert len(parsed) == 1
    assert parsed[0]["start"] == pytest.approx(0.5, abs=0.01)


@pytest.mark.asyncio
async def test_ffmpeg_extract_audio_wav(tmp_path: Path):
    mp4 = tmp_path / "clip.mp4"
    wav = tmp_path / "clip.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=black:s=160x120:d=1",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=1",
            "-c:v",
            "libx264",
            "-c:a",
            "aac",
            str(mp4),
        ],
        check=True,
        capture_output=True,
    )
    out = await extract_audio_wav(mp4, wav)
    assert out.exists()
    assert out.stat().st_size > 1000
