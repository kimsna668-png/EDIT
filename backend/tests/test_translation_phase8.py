import pytest

from ai import translator


@pytest.mark.asyncio
async def test_translate_segments_preserves_timestamps_and_speakers(monkeypatch):
    def fake_nmt(texts, *, source_language, target_language):
        assert target_language == "km"
        return ["សួស្តី" if "Hello" in t else "តើអ្នកសុខសប្បាយជាទេ?" for t in texts]

    monkeypatch.setattr(translator, "translate_batch_nmt", fake_nmt)

    segments = [
        {"index": 1, "start": 0.0, "end": 1.5, "text": "Hello", "speaker": "Speaker 1"},
        {"index": 2, "start": 1.6, "end": 3.0, "text": "How are you?", "speaker": "Speaker 2"},
    ]
    out = await translator.translate_segments(
        segments,
        source_language="en",
        target_language="km",
        batch_size=1,
    )
    assert len(out) == 2
    assert out[0]["translated_text"] == "សួស្តី"
    assert out[0]["speaker"] == "Speaker 1"
    assert out[1]["translated_text"] == "តើអ្នកសុខសប្បាយជាទេ?"
    assert out[1]["start"] == 1.6
