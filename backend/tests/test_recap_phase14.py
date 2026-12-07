import pytest

from ai import movie_recap


@pytest.mark.asyncio
async def test_chronological_chunked_movie_recap(monkeypatch):
    monkeypatch.setattr(
        movie_recap,
        "translate_batch_nmt",
        lambda parts, *, source_language, target_language: [f"[KM] {p}" for p in parts],
    )

    # Deliberately pass segments out of order to verify chronological sorting
    segments = [
        {"start": 400.0, "end": 405.0, "speaker": "Speaker 2", "text": "We found the key."},
        {"start": 10.0, "end": 15.0, "speaker": "Speaker 1", "text": "The journey begins."},
        {"start": 60.0, "end": 65.0, "speaker": "Speaker 2", "text": "Follow the map."},
    ]
    res = await movie_recap.build_movie_recap(
        project_id="recap-1",
        segments=segments,
        style="YouTube Movie Recap",
        target_language="km",
    )
    assert res["chunk_count"] == 2
    assert res["characters"] == ["Speaker 1", "Speaker 2"]
    # Verify chronological order in events
    assert res["events"][0].startswith("[10.0s]")
    assert res["events"][1].startswith("[60.0s]")
    assert res["events"][2].startswith("[400.0s]")
    assert "[KM]" in res["narration_script"]
