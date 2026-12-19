from backend.main import app
from fastapi.testclient import TestClient


def test_user_id_header_cannot_authenticate():
    with TestClient(app) as client:
        response = client.get(
            "/notifications/", headers={"X-User-Id": "00000000-0000-0000-0000-000000000001"}
        )
    assert response.status_code == 401
