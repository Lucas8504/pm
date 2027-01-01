from pathlib import Path
import json
import tempfile
from fastapi.testclient import TestClient
from main import create_app, json_dumps, AUTH_CREDENTIALS, SESSION_TOKEN


def _login(client) -> dict:
    """Log in and return the session cookie for subsequent requests."""
    response = client.post(
        "/api/login",
        data={
            "username": AUTH_CREDENTIALS["username"],
            "password": AUTH_CREDENTIALS["password"],
        },
        allow_redirects=False,
    )
    assert response.status_code == 303
    set_cookie = response.headers.get("set-cookie", "")
    token = set_cookie.split("session_token=", 1)[1].split(";", 1)[0]
    return {"session_token": token}


def _make_client(tmp_path, **kwargs) -> TestClient:
    return TestClient(
        create_app(
            static_dir=Path("/non/existent/directory"),
            db_path=tmp_path / "test.db",
            **kwargs,
        )
    )


def test_ping(tmp_path):
    client = _make_client(tmp_path)
    response = client.get("/api/ping")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["message"] == "pong"


def test_login_page(tmp_path):
    client = _make_client(tmp_path)
    response = client.get("/login")
    assert response.status_code == 200
    assert "Kanban Studio" in response.text
    assert 'name="username"' in response.text


def test_login_success_redirects(tmp_path):
    client = _make_client(tmp_path)
    response = client.post(
        "/api/login",
        data={
            "username": AUTH_CREDENTIALS["username"],
            "password": AUTH_CREDENTIALS["password"],
        },
        allow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers.get("location") == "/"


def test_login_failure_redirects(tmp_path):
    client = _make_client(tmp_path)
    response = client.post(
        "/api/login",
        data={"username": "wrong", "password": "wrong"},
        allow_redirects=False,
    )
    assert response.status_code == 303
    assert "error=1" in response.headers.get("location", "")


def test_login_page_shows_error(tmp_path):
    client = _make_client(tmp_path)
    response = client.get("/login", params={"error": "1"})
    assert response.status_code == 200
    assert "Credenciales inválidas" in response.text


def test_logout(tmp_path):
    client = _make_client(tmp_path)
    response = client.post("/api/logout")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True


def test_read_root_fallback(tmp_path):
    client = _make_client(tmp_path)
    response = client.get("/")
    assert response.status_code == 200
    assert "Hola Mundo" in response.text


def test_serve_real_frontend_if_present(tmp_path):
    with tempfile.TemporaryDirectory() as tmpdir:
        index_file = Path(tmpdir) / "index.html"
        index_file.write_text(
            "<html><body><h1>Kanban Studio Live</h1></body></html>", encoding="utf-8"
        )
        client = TestClient(
            create_app(static_dir=Path(tmpdir), db_path=tmp_path / "test.db")
        )
        response = client.get("/", allow_redirects=False)
        # Without auth the board is protected; login then read it.
        assert response.status_code == 303
        cookies = _login(client)
        response = client.get("/", cookies=cookies)
        assert response.status_code == 200
        assert "Kanban Studio Live" in response.text


def test_json_dumps():
    result = json_dumps({"test": "value", "number": 42})
    assert '"test": "value"' in result
    assert '"number": 42' in result


# --- Board API (Parte 6) ---


def test_api_board_requires_auth(tmp_path):
    client = _make_client(tmp_path)
    response = client.get("/api/board")
    assert response.status_code == 401


def test_api_board_returns_default_board(tmp_path):
    client = _make_client(tmp_path)
    cookies = _login(client)
    response = client.get("/api/board", cookies=cookies)
    assert response.status_code == 200
    data = response.json()
    assert [column["title"] for column in data["columns"]] == [
        "Backlog",
        "Discovery",
        "In Progress",
        "Review",
        "Done",
    ]
    assert data["cards"] == {}


def test_api_card_crud_flow(tmp_path):
    client = _make_client(tmp_path)
    cookies = _login(client)

    board = client.get("/api/board", cookies=cookies).json()
    first_column = int(board["columns"][0]["id"])
    second_column = int(board["columns"][1]["id"])

    # Create
    created = client.post(
        "/api/cards",
        json={"column_id": first_column, "title": "Tarea nueva", "details": "detalle"},
        cookies=cookies,
    )
    assert created.status_code == 201
    card = created.json()
    assert card["title"] == "Tarea nueva"
    card_id = int(card["id"])

    # Read (appears at the end of the column)
    board = client.get("/api/board", cookies=cookies).json()
    assert board["columns"][0]["cardIds"] == [card["id"]]

    # Update
    patched = client.patch(
        f"/api/cards/{card_id}",
        json={"title": "Editada", "details": "nuevo detalle"},
        cookies=cookies,
    )
    assert patched.status_code == 200
    assert patched.json()["title"] == "Editada"

    # Move to another column at index 0
    moved = client.post(
        f"/api/cards/{card_id}/move",
        json={"to_column_id": second_column, "to_index": 0},
        cookies=cookies,
    )
    assert moved.status_code == 200
    board = moved.json()
    assert board["columns"][0]["cardIds"] == []
    assert board["columns"][1]["cardIds"] == [card["id"]]

    # Delete
    deleted = client.delete(f"/api/cards/{card_id}", cookies=cookies)
    assert deleted.status_code == 204
    board = client.get("/api/board", cookies=cookies).json()
    assert board["columns"][1]["cardIds"] == []
    assert card["id"] not in board["cards"]


def test_api_rename_column(tmp_path):
    client = _make_client(tmp_path)
    cookies = _login(client)
    board = client.get("/api/board", cookies=cookies).json()
    column_id = int(board["columns"][0]["id"])

    response = client.patch(
        f"/api/columns/{column_id}", json={"title": "Por hacer"}, cookies=cookies
    )
    assert response.status_code == 200

    board = client.get("/api/board", cookies=cookies).json()
    assert board["columns"][0]["title"] == "Por hacer"


def test_api_board_not_found_cases(tmp_path):
    client = _make_client(tmp_path)
    cookies = _login(client)

    assert (
        client.post(
            "/api/cards",
            json={"column_id": 9999, "title": "x"},
            cookies=cookies,
        ).status_code
        == 404
    )
    assert (
        client.patch("/api/cards/9999", json={"title": "x"}, cookies=cookies).status_code
        == 404
    )
    assert client.delete("/api/cards/9999", cookies=cookies).status_code == 404
    assert (
        client.post(
            "/api/cards/1/move",
            json={"to_column_id": 9999, "to_index": 0},
            cookies=cookies,
        ).status_code
        == 404
    )
    assert (
        client.patch(
            "/api/columns/9999", json={"title": "x"}, cookies=cookies
        ).status_code
        == 404
    )


def test_api_move_rejects_negative_index(tmp_path):
    client = _make_client(tmp_path)
    cookies = _login(client)
    board = client.get("/api/board", cookies=cookies).json()
    column_id = int(board["columns"][0]["id"])
    created = client.post(
        "/api/cards",
        json={"column_id": column_id, "title": "Tarea"},
        cookies=cookies,
    )
    card_id = created.json()["id"]

    response = client.post(
        f"/api/cards/{card_id}/move",
        json={"to_column_id": column_id, "to_index": -1},
        cookies=cookies,
    )
    assert response.status_code == 422


def test_board_persists_across_restart(tmp_path):
    db_path = tmp_path / "persist.db"

    first = TestClient(
        create_app(static_dir=Path("/non/existent/directory"), db_path=db_path)
    )
    cookies = _login(first)
    board = first.get("/api/board", cookies=cookies).json()
    column_id = int(board["columns"][0]["id"])
    first.post(
        "/api/cards",
        json={"column_id": column_id, "title": "Persistente", "details": "dato"},
        cookies=cookies,
    )

    # A brand new app instance against the same database file.
    second = TestClient(
        create_app(static_dir=Path("/non/existent/directory"), db_path=db_path)
    )
    cookies = _login(second)
    board = second.get("/api/board", cookies=cookies).json()
    titles = [board["cards"][cid]["title"] for cid in board["columns"][0]["cardIds"]]
    assert titles == ["Persistente"]


# --- AI Chat (Parte 9) ---


class _FakeAiClient:
    """Mock client that returns a fixed AI response."""

    def __init__(self, content: str):
        self.content = content
        self.config = type("obj", (object,), {"model": "test-model"})()

    async def chat_completion(self, messages, **kwargs):
        resp = type("obj", (object,), {})()
        choice = type("obj", (object,), {})()
        choice.message = type("obj", (object,), {})()
        choice.message.content = self.content
        resp.choices = [choice]
        return resp


def test_ai_chat_requires_auth(tmp_path):
    client = _make_client(tmp_path)
    response = client.post("/api/ai/chat", json={"question": "Hola"})
    assert response.status_code == 401


def test_ai_chat_with_board_update_creates_card(tmp_path, monkeypatch):
    client = _make_client(tmp_path)
    cookies = _login(client)

    board = client.get("/api/board", cookies=cookies).json()
    column_id = board["columns"][0]["id"]

    ai_payload = {
        "reply": "Listo, cree la tarjeta.",
        "board_update": {
            "create_cards": [
                {"column_id": column_id, "title": "De la IA", "details": "creada por IA"}
            ]
        },
    }
    fake = _FakeAiClient(json.dumps(ai_payload))

    import ai_service
    monkeypatch.setattr(ai_service, "get_openrouter_client", lambda: fake)

    response = client.post(
        "/api/ai/chat", json={"question": "Crea una tarjeta"}, cookies=cookies
    )
    assert response.status_code == 200
    data = response.json()
    assert data["reply"] == "Listo, cree la tarjeta."
    assert data["applied"]["created"] == 1

    board = client.get("/api/board", cookies=cookies).json()
    titles = [card["title"] for card in board["cards"].values()]
    assert "De la IA" in titles


def test_ai_chat_without_update(tmp_path, monkeypatch):
    client = _make_client(tmp_path)
    cookies = _login(client)

    ai_payload = {"reply": "Respuesta sin cambios al tablero"}
    fake = _FakeAiClient(json.dumps(ai_payload))

    import ai_service
    monkeypatch.setattr(ai_service, "get_openrouter_client", lambda: fake)

    response = client.post(
        "/api/ai/chat", json={"question": "Solo charlar"}, cookies=cookies
    )
    assert response.status_code == 200
    data = response.json()
    assert data["reply"] == "Respuesta sin cambios al tablero"
    assert data["applied"] == {
        "created": 0,
        "updated": 0,
        "moved": 0,
        "deleted": 0,
        "renamed": 0,
        "skipped": 0,
    }

    board = client.get("/api/board", cookies=cookies).json()
    assert board["cards"] == {}


def test_ai_chat_invalid_json_returns_502(tmp_path, monkeypatch):
    client = _make_client(tmp_path)
    cookies = _login(client)

    fake = _FakeAiClient("no es json")
    import ai_service
    monkeypatch.setattr(ai_service, "get_openrouter_client", lambda: fake)

    response = client.post(
        "/api/ai/chat", json={"question": "Hola"}, cookies=cookies
    )
    assert response.status_code == 502


def test_ai_chat_passes_board_and_history_to_ai(tmp_path, monkeypatch):
    client = _make_client(tmp_path)
    cookies = _login(client)

    captured = {}

    class FakeClient:
        async def chat_completion(self, messages, **kwargs):
            captured["messages"] = messages
            resp = type("obj", (object,), {})()
            choice = type("obj", (object,), {})()
            choice.message = type("obj", (object,), {})()
            choice.message.content = json.dumps(
                {"reply": "OK", "board_update": null}
            )
            resp.choices = [choice]
            return resp

    import ai_service
    monkeypatch.setattr(ai_service, "get_openrouter_client", lambda: FakeClient())

    # Only one history message provided
    client.post("/api/ai/chat", json={"question": "Test", "history": [{"role": "user", "content": "hola"}]}, cookies=cookies)

    msgs = captured["messages"]
    assert msgs[0].role == "system"
    # history has 1 message + the final user message = 2 in msgs[1:-1]
    assert [m.role for m in msgs[1:-1]] == ["user"]
    last = msgs[-1]
    assert last.role == "user"
    assert "Test" in last.content
    assert "columns" in last.content
