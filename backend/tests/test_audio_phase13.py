import subprocess
from pathlib import Path

import pytest

from services.audio_processor import mix_audio_tracks, separate_bgm_sfx


def _make_sine_wav(path: Path, freq: int) -> None:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency={freq}:duration=1",
            "-ac",
            "2",
            "-ar",
            "44100",
            str(path),
        ],
        check=True,
        capture_output=True,
    )


@pytest.mark.asyncio
async def test_audio_modes_a_b_c_and_bgm_separation(tmp_path: Path):
    orig = tmp_path / "orig.wav"
    dub = tmp_path / "dub.wav"
    bgm = tmp_path / "bgm.wav"
    _make_sine_wav(orig, 440)
    _make_sine_wav(dub, 660)

    # Source separation
    sep_out = await separate_bgm_sfx(orig, bgm, tmp_path / "sep")
    assert sep_out.exists()
    assert sep_out.stat().st_size > 1000

    # Mode A
    out_a = await mix_audio_tracks(
        mode="mode_a",
        original_audio=orig,
        dub_audio=dub,
        bgm_audio=None,
        output_wav=tmp_path / "out_a.wav",
    )
    assert out_a.exists()

    # Mode B
    out_b = await mix_audio_tracks(
        mode="mode_b",
        original_audio=orig,
        dub_audio=dub,
        bgm_audio=bgm,
        output_wav=tmp_path / "out_b.wav",
    )
    assert out_b.exists()

    # Mode C
    out_c = await mix_audio_tracks(
        mode="mode_c",
        original_audio=orig,
        dub_audio=dub,
        bgm_audio=None,
        output_wav=tmp_path / "out_c.wav",
        original_volume=0.35,
        dub_volume=1.0,
    )
    assert out_c.exists()
