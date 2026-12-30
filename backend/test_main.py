from pathlib import Path
import tempfile
from fastapi.testclient import TestClient
from main import create_app, app

def test_ping():
    client = TestClient(app)
    response = client.get("/api/ping")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["message"] == "pong"

def test_read_root_fallback():
    non_existent = Path("/non/existent/directory")
    fallback_app = create_app(static_dir=non_existent)
    client = TestClient(fallback_app)
    response = client.get("/")
    assert response.status_code == 200
    assert "Hola Mundo" in response.text
    assert "Kanban Studio" in response.text

def test_serve_static_app():
    with tempfile.TemporaryDirectory() as tmpdir:
        index_file = Path(tmpdir) / "index.html"
        index_file.write_text("<html><body><h1>Kanban Studio Live</h1></body></html>", encoding="utf-8")
        
        static_app = create_app(static_dir=Path(tmpdir))
        client = TestClient(static_app)
        response = client.get("/")
        assert response.status_code == 200
        assert "Kanban Studio Live" in response.text

def test_serve_real_frontend_if_present():
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    # Must contain HTML content from either fallback or next.js export
    assert len(response.text) > 50
