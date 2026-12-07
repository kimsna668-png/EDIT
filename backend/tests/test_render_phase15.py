import subprocess
from pathlib import Path

import pytest

from services.media_probe import probe_video_metadata
from services.video_renderer import render_translated_video


@pytest.mark.asyncio
async def test_render_translated_video_480p_h264_aac(tmp_path: Path):
    src_mp4 = tmp_path / "src.mp4"
    dub_wav = tmp_path / "dub.wav"
    out_mp4 = tmp_path / "final_480p.mp4"

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=purple:s=1280x720:d=1",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=44100:cl=stereo",
            "-t",
            "1",
            "-c:v",
            "libx264",
            "-c:a",
            "aac",
            str(src_mp4),
        ],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=520:duration=1",
            "-ar",
            "44100",
            "-ac",
            "2",
            str(dub_wav),
        ],
        check=True,
        capture_output=True,
    )

    rendered = await render_translated_video(
        video_path=src_mp4,
        audio_path=dub_wav,
        output_mp4=out_mp4,
        quality="480p",
        codec="h264",
    )
    assert rendered.exists()
    meta = await probe_video_metadata(rendered)
    assert meta["height"] == 480
    assert meta["codec"] == "h264"
    assert meta["duration_seconds"] > 0
