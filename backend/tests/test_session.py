
from fastapi.testclient import TestClient

from app.main import app
from app.stores.session_store import session_store

client = TestClient(app)


def test_start_session():
    response = client.post(
        "/api/v1/session",
        json={"action": "start"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["session_id"] is not None
    assert data["status"] == "active"
    assert data["expires_after_idle_seconds"] == 1800
    assert data["idle_seconds_remaining"] <= 1800
    assert data["document"] is None

    assert "session_id" in response.cookies



def test_ping_session():
    start_response = client.post(
        "/api/v1/session",
        json={"action": "start"}
    )

    assert start_response.status_code == 200

    session_id = start_response.json()["session_id"]

    ping_response = client.post(
        "/api/v1/session",
        json={"action": "ping"}
    )

    assert ping_response.status_code == 200

    data = ping_response.json()

    assert data["session_id"] == session_id
    assert data["status"] == "active"



def test_end_session():
    start_response = client.post(
        "/api/v1/session",
        json={"action": "start"}
    )

    assert start_response.status_code == 200

    session_id = start_response.json()["session_id"]

    end_response = client.post(
        "/api/v1/session",
        json={"action": "end"}
    )

    assert end_response.status_code == 204

    assert "session_id" not in end_response.cookies

    #Verify that the session was removed from memory
    assert session_store.get(session_id) is None

