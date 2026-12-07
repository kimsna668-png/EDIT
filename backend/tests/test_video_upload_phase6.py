import subprocess
from pathlib import Path

from fastapi.testclient import TestClient

from main import app


def test_chunked_resumable_upload_and_ffprobe_metadata(tmp_path: Path):
    sample_mp4 = tmp_path / "sample.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=blue:s=320x240:d=1",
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
            str(sample_mp4),
        ],
        check=True,
        capture_output=True,
    )
    raw = sample_mp4.read_bytes()
    mid = len(raw) // 2
    chunks = [raw[:mid], raw[mid:]]

    with TestClient(app) as client:
        init_res = client.post(
            "/api/video/upload/init",
            json={
                "filename": "sample.mp4",
                "total_size_bytes": len(raw),
                "total_chunks": len(chunks),
            },
        )
        assert init_res.status_code == 200
        upload_id = init_res.json()["upload_id"]

        # Upload chunk 0
        c0 = client.put(f"/api/video/upload/{upload_id}/chunk/0", content=chunks[0])
        assert c0.status_code == 200

        # Check resume status
        st = client.get(f"/api/video/upload/{upload_id}/status")
        assert st.status_code == 200
        assert st.json()["uploaded_chunks"] == [0]

        # Upload chunk 1
        c1 = client.put(f"/api/video/upload/{upload_id}/chunk/1", content=chunks[1])
        assert c1.status_code == 200

        # Complete & probe with ffprobe
        done = client.post(f"/api/video/upload/{upload_id}/complete")
        assert done.status_code == 200
        meta = done.json()
        assert meta["width"] == 320
        assert meta["height"] == 240
        assert meta["duration_seconds"] > 0
        assert meta["thumbnail_url"] is not None

        # Verify thumbnail endpoint
        thumb_res = client.get(meta["thumbnail_url"])
        assert thumb_res.status_code == 200
        assert thumb_res.headers["content-type"] == "image/jpeg"
