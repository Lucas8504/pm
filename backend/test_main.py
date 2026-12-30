from pathlib import Path
import tempfile
from fastapi.testclient import TestClient
from main import create_app, json_dumps, AUTH_CREDENTIALS, SESSION_TOKEN

def test_ping():
    app = create_app()
    client = TestClient(app)
    response = client.get("/api/ping")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["message"] == "pong"

def test_login_page():
    app = create_app()
    client = TestClient(app)
    response = client.get("/login")
    assert response.status_code == 200
    assert "Iniciar sesión" in response.text or "usuario" in response.text

def test_login_success():
    """Login with valid credentials should succeed."""
    app = create_app()
    client = TestClient(app)
    response = client.post(
        "/api/login",
        data={"username": AUTH_CREDENTIALS["username"], "password": AUTH_CREDENTIALS["password"]},
        follow_redirects=False,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["authenticated"] is True

def test_login_failure():
    app = create_app()
    client = TestClient(app)
    response = client.post(
        "/api/login",
        data={"username": "wrong", "password": "wrong"},
        follow_redirects=False,
    )
    assert response.status_code == 401

def test_logout():
    app = create_app()
    client = TestClient(app)
    
    # Login first
    client.post(
        "/api/login",
        data={"username": AUTH_CREDENTIALS["username"], "password": AUTH_CREDENTIALS["password"]},
        follow_redirects=False,
    )
    
    # Then logout
    response = client.post("/api/logout")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True

def test_read_root_fallback():
    """When static dir doesn't exist, should serve hello world."""
    non_existent = Path("/non/existent/directory")
    fallback_app = create_app(static_dir=non_existent)
    client = TestClient(fallback_app)
    response = client.get("/")
    assert response.status_code == 200
    # In fallback mode, it serves the hello world form, not the static app
    assert "Iniciar sesión" in response.text or "usuario" in response.text

def test_serve_static_app_requires_auth():
    """When static dir exists but user not authenticated, redirects to login."""
    with tempfile.TemporaryDirectory() as tmpdir:
        index_file = Path(tmpdir) / "index.html"
        index_file.write_text("<html><body><h1>Kanban Studio Live</h1></body></html>", encoding="utf-8")
        
        static_app = create_app(static_dir=Path(tmpdir))
        client = TestClient(static_app)
        response = client.get("/", allow_redirects=False)
        # Without auth, should redirect to login
        assert response.status_code == 303

def test_serve_real_frontend_if_present():
    client = TestClient(create_app())
    response = client.get("/")
    assert response.status_code == 200
    # Must contain HTML content
    assert len(response.text) > 50


def test_json_dumps():
    result = json_dumps({"test": "value", "number": 42})
    assert '"test": "value"' in result
    assert '"number": 42' in result