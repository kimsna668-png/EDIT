from pathlib import Path

from fastapi.testclient import TestClient

from ai import tts_khmer
from main import app


def test_khmer_tts_voices_and_preview_endpoint(monkeypatch):
    async def fake_synthesize(*, text, voice, speed, pitch, output_path: Path, output_format: str):
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(b"ID3FAKEAUDIO")
        return output_path

    monkeypatch.setattr(tts_khmer, "synthesize_tts", fake_synthesize)
    import api.routes as routes_mod
    monkeypatch.setattr(routes_mod, "synthesize_tts", fake_synthesize)

    with TestClient(app) as client:
        voices_res = client.get("/api/tts/voices")
        assert voices_res.status_code == 200
        ids = {v["voice_id"] for v in voices_res.json()["voices"]}
        assert "km-KH-SreymomNeural" in ids
        assert "km-KH-PisethNeural" in ids

        prev_res = client.post(
            "/api/tts/preview",
            json={
                "text": "សួស្តី! នេះជាសំឡេងខ្មែរ។",
                "voice": "km-KH-PisethNeural",
                "speed": 1.05,
                "pitch": 0.0,
                "output_format": "mp3",
            },
        )
        assert prev_res.status_code == 200
        dl_url = prev_res.json()["download_url"]

        dl_res = client.get(dl_url)
        assert dl_res.status_code == 200
        assert dl_res.content == b"ID3FAKEAUDIO"
