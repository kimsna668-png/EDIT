from fastapi.testclient import TestClient

from ai.emotion_engine import build_azure_ssml
from main import app


def test_tts_capabilities_and_emotion_detection():
    with TestClient(app) as client:
        cap_res = client.get("/api/tts/capabilities")
        assert cap_res.status_code == 200
        providers = cap_res.json()["providers"]
        assert providers["edge_tts"]["supports_emotion"] is False
        assert providers["azure_speech"]["supports_emotion"] is True

        det_res = client.post(
            "/api/emotion/detect",
            json={
                "segments": [
                    {"index": 1, "text": "I am so happy today!"},
                    {"index": 2, "text": "Please stop it, I am angry."},
                    {"index": 3, "text": "The train arrives at noon."},
                ]
            },
        )
        assert det_res.status_code == 200
        segs = det_res.json()["segments"]
        assert segs[0]["emotion"] == "Happy"
        assert segs[1]["emotion"] == "Angry"
        assert segs[2]["emotion"] == "Neutral"


def test_azure_ssml_respects_voice_style_support():
    ssml_with = build_azure_ssml(
        text="Hello!",
        voice="en-US-JennyNeural",
        emotion="Happy",
        intensity=1.4,
        voice_supports_style=True,
    )
    assert 'style="cheerful"' in ssml_with
    assert 'styledegree="1.40"' in ssml_with

    ssml_without = build_azure_ssml(
        text="សួស្តី",
        voice="km-KH-SreymomNeural",
        emotion="Happy",
        voice_supports_style=False,
    )
    assert "mstts:express-as" not in ssml_without
