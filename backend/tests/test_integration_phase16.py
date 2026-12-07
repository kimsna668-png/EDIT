import math
import struct
import subprocess
import time
import wave
from pathlib import Path

from fastapi.testclient import TestClient

from main import app


def _poll_until_done(client: TestClient, status_url: str, timeout: float = 15.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        res = client.get(status_url)
        assert res.status_code == 200
        data = res.json()
        if data["status"] in ("completed", "failed", "cancelled"):
            return data
        time.sleep(0.05)
    raise AssertionError(f"Task at {status_url} did not finish within {timeout}s")


def test_full_end_to_end_pipeline_rest_and_ws(monkeypatch, tmp_path: Path):
    import api.routes as routes_mod
    from ai import dubbing_engine, translator

    # Mock only external network/model-weight calls; keep FFmpeg, diarizer, SRT, audio mix, and render real
    async def fake_transcribe(audio_path: Path, *, language=None, model_size="base", device="auto"):
        return {
            "detected_language": "en",
            "language_probability": 0.99,
            "segments": [
                {"index": 1, "start": 0.0, "end": 0.8, "text": "Hello!", "speaker": "Speaker 1"},
                {"index": 2, "start": 0.9, "end": 1.8, "text": "Welcome to KIKSMA.", "speaker": "Speaker 1"},
            ],
        }

    def fake_nmt(texts, *, source_language, target_language):
        return ["សួស្តី!" if "Hello" in t else "សូមស្វាគមន៍មកកាន់ KIKSMA។" for t in texts]

    async def fake_synth(*, text, voice, speed, pitch, output_path: Path, output_format: str):
        sr = 24000
        n = int(sr * 0.4)
        samples = [int(6000 * math.sin(2 * math.pi * 240.0 * i / sr)) for i in range(n)]
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(output_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))
        return output_path

    monkeypatch.setattr(routes_mod, "transcribe_audio", fake_transcribe)
    monkeypatch.setattr(translator, "translate_batch_nmt", fake_nmt)
    monkeypatch.setattr(dubbing_engine, "synthesize_tts", fake_synth)

    # Create a real 2-second test MP4 with audio
    src_mp4 = tmp_path / "integration.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=navy:s=640x360:d=2",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=220:duration=2",
            "-c:v",
            "libx264",
            "-c:a",
            "aac",
            str(src_mp4),
        ],
        check=True,
        capture_output=True,
    )
    raw = src_mp4.read_bytes()

    with TestClient(app) as client:
        # 1. Create Project
        proj = client.post(
            "/api/projects",
            json={"title": "E2E Integration Film", "project_type": "translation"},
        ).json()
        pid = proj["id"]

        # 2. Chunked Upload
        init = client.post(
            "/api/video/upload/init",
            json={"filename": "integration.mp4", "total_size_bytes": len(raw), "total_chunks": 1},
        ).json()
        uid = init["upload_id"]
        assert client.put(f"/api/video/upload/{uid}/chunk/0", content=raw).status_code == 200
        vid_meta = client.post(f"/api/video/upload/{uid}/complete").json()
        vid_id = vid_meta["video_id"]
        assert vid_meta["width"] == 640

        # 3. Transcription + Diarization + Original SRT
        tr_task = client.post(
            "/api/transcription/start",
            json={"project_id": pid, "video_id": vid_id, "language": "en", "diarize": True},
        ).json()
        tr_done = _poll_until_done(client, f"/api/transcription/{tr_task['task_id']}/status")
        assert tr_done["status"] == "completed", tr_done
        orig_srt = client.get(f"/api/download/{tr_done['result']['srt_artifact_id']}")
        assert orig_srt.status_code == 200
        assert "Welcome to KIKSMA." in orig_srt.text

        # WebSocket check on completed task
        with client.websocket_connect(f"/ws/tasks/{tr_task['task_id']}") as ws:
            ws_msg = ws.receive_json()
            assert ws_msg["task_id"] == tr_task["task_id"]
            assert ws_msg["status"] == "completed"

        # 4. Translation to Khmer + Bilingual SRT
        tl_task = client.post(
            "/api/translation/start",
            json={
                "project_id": pid,
                "source_language": "en",
                "target_language": "km",
                "segments": tr_done["result"]["segments"],
            },
        ).json()
        tl_done = _poll_until_done(client, f"/api/translation/{tl_task['task_id']}/status")
        assert tl_done["status"] == "completed", tl_done
        km_srt = client.get(f"/api/download/{tl_done['result']['target_srt_artifact_id']}")
        assert "សួស្តី!" in km_srt.text

        # 5. Multi-Speaker Dubbing
        dub_task = client.post(
            "/api/dubbing/start",
            json={
                "project_id": pid,
                "segments": tl_done["result"]["segments"],
            },
        ).json()
        dub_done = _poll_until_done(client, f"/api/dubbing/{dub_task['task_id']}/status")
        assert dub_done["status"] == "completed", dub_done

        # 6. Render Final MP4 (Mode B: Preserve BGM)
        rnd_task = client.post(
            "/api/render/start",
            json={
                "project_id": pid,
                "video_id": vid_id,
                "audio_mode": "mode_b",
                "quality": "480p",
                "codec": "h264",
            },
        ).json()
        rnd_done = _poll_until_done(client, f"/api/render/{rnd_task['task_id']}/status")
        assert rnd_done["status"] == "completed", rnd_done
        mp4_dl = client.get(rnd_done["result"]["download_url"])
        assert mp4_dl.status_code == 200
        assert len(mp4_dl.content) > 1000

        # 7. Movie Recap
        rec_task = client.post(
            "/api/recap/start",
            json={
                "project_id": pid,
                "video_id": vid_id,
                "style": "YouTube Movie Recap",
                "target_language": "km",
            },
        ).json()
        rec_done = _poll_until_done(client, f"/api/recap/{rec_task['task_id']}/status")
        assert rec_done["status"] == "completed", rec_done

        # 8. Cleanup
        assert client.delete(f"/api/projects/{pid}").status_code == 204
