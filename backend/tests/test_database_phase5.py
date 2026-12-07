from fastapi.testclient import TestClient

from main import app


def test_sqlite_project_persistence_rename_and_history():
    with TestClient(app) as client:
        # Create
        res = client.post(
            "/api/projects",
            json={
                "title": "Persisted Film",
                "project_type": "translation",
                "source_language": "en",
                "target_language": "km",
            },
        )
        assert res.status_code == 201
        pid = res.json()["id"]

        # Rename
        rename_res = client.patch(
            f"/api/projects/{pid}",
            json={"title": "Persisted Film (Khmer Dub)"},
        )
        assert rename_res.status_code == 200
        assert rename_res.json()["title"] == "Persisted Film (Khmer Dub)"

        # History endpoint
        hist_res = client.get(f"/api/projects/{pid}/history")
        assert hist_res.status_code == 200
        assert isinstance(hist_res.json(), list)

        # Cleanup
        del_res = client.delete(f"/api/projects/{pid}")
        assert del_res.status_code == 204
