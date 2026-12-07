from fastapi.testclient import TestClient

from main import app


def test_health_check():
    with TestClient(app) as client:
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"


def test_project_crud_and_task_lifecycle():
    with TestClient(app) as client:
        # Create project
        create_resp = client.post(
            "/api/projects",
            json={
                "title": "Khmer Movie Test",
                "project_type": "translation",
                "source_language": "en",
                "target_language": "km",
            },
        )
        assert create_resp.status_code == 201
        project = create_resp.json()
        project_id = project["id"]

        # List & Get
        list_resp = client.get("/api/projects")
        assert list_resp.status_code == 200
        assert any(p["id"] == project_id for p in list_resp.json())

        get_resp = client.get(f"/api/projects/{project_id}")
        assert get_resp.status_code == 200
        assert get_resp.json()["title"] == "Khmer Movie Test"

        # Start background transcription task
        task_resp = client.post(
            "/api/transcription/start",
            json={"project_id": project_id, "video_id": "vid-1", "language": "en"},
        )
        assert task_resp.status_code == 200
        task_id = task_resp.json()["task_id"]

        status_resp = client.get(f"/api/transcription/{task_id}/status")
        assert status_resp.status_code == 200
        assert status_resp.json()["task_id"] == task_id

        # Delete project
        del_resp = client.delete(f"/api/projects/{project_id}")
        assert del_resp.status_code == 204


def test_video_upload_rejects_invalid_extension():
    with TestClient(app) as client:
        resp = client.post(
            "/api/video/upload",
            files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
        )
        assert resp.status_code == 400
