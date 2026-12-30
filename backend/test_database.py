"""Unit tests for the SQLite data access layer (Parte 6)."""

import json
import sqlite3
from pathlib import Path

import pytest

from database import (
    DEFAULT_COLUMNS,
    card_belongs_to_board,
    column_belongs_to_board,
    create_card,
    delete_card,
    get_board_data,
    get_card,
    get_column,
    get_or_create_board,
    get_user_by_username,
    init_db,
    move_card,
    rename_column,
    update_card,
)

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "docs" / "schema.json"


@pytest.fixture
def conn(tmp_path):
    return init_db(tmp_path / "test.db")


def _board_id(conn):
    user = get_user_by_username(conn, "usuario")
    return get_or_create_board(conn, user["id"])


def _first_column_id(conn, board_id):
    return get_board_data(conn, board_id)["columns"][0]["id"]


def test_init_db_creates_tables(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    assert db_path.exists()
    conn = sqlite3.connect(db_path)
    tables = {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    conn.close()
    assert {"users", "boards", "board_columns", "cards"} <= tables


def test_init_db_is_idempotent(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    init_db(db_path)  # must not raise
    conn = init_db(db_path)
    users = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
    assert users == 1  # seed user is not duplicated


def test_seed_user_exists(conn):
    user = get_user_by_username(conn, "usuario")
    assert user is not None
    assert user["username"] == "usuario"
    assert get_user_by_username(conn, "nadie") is None


def test_board_created_with_default_columns(conn):
    board_id = _board_id(conn)
    board = get_board_data(conn, board_id)
    assert [column["title"] for column in board["columns"]] == [
        "Backlog",
        "Discovery",
        "In Progress",
        "Review",
        "Done",
    ]
    assert all(column["cardIds"] == [] for column in board["columns"])
    assert board["cards"] == {}


def test_board_is_reused(conn):
    user = get_user_by_username(conn, "usuario")
    first = get_or_create_board(conn, user["id"])
    second = get_or_create_board(conn, user["id"])
    assert first == second


def test_default_columns_match_schema_json():
    """Keep code seeds and docs/schema.json in sync."""
    with SCHEMA_PATH.open(encoding="utf-8") as f:
        schema = json.load(f)
    expected = [(c["title"], c["position"]) for c in schema["default_columns"]]
    assert DEFAULT_COLUMNS == expected


def test_create_card_appends_to_column(conn):
    board_id = _board_id(conn)
    column_id = int(_first_column_id(conn, board_id))
    first = create_card(conn, column_id, "Card A", "details a")
    second = create_card(conn, column_id, "Card B")
    board = get_board_data(conn, board_id)
    assert board["columns"][0]["cardIds"] == [str(first), str(second)]
    assert board["cards"][str(first)]["title"] == "Card A"
    assert board["cards"][str(second)]["details"] == ""


def test_update_card_full_and_partial(conn):
    board_id = _board_id(conn)
    column_id = int(_first_column_id(conn, board_id))
    card_id = create_card(conn, column_id, "Original", "details")

    update_card(conn, card_id, title="Edited", details="new details")
    card = get_card(conn, card_id)
    assert card["title"] == "Edited"
    assert card["details"] == "new details"

    update_card(conn, card_id, title="Only title")
    card = get_card(conn, card_id)
    assert card["title"] == "Only title"
    assert card["details"] == "new details"  # unchanged


def test_delete_card(conn):
    board_id = _board_id(conn)
    column_id = int(_first_column_id(conn, board_id))
    card_id = create_card(conn, column_id, "To delete")
    assert delete_card(conn, card_id) is True
    assert get_card(conn, card_id) is None
    assert delete_card(conn, card_id) is False


def test_move_card_within_column(conn):
    board_id = _board_id(conn)
    column_id = int(_first_column_id(conn, board_id))
    a = create_card(conn, column_id, "A")
    b = create_card(conn, column_id, "B")
    c = create_card(conn, column_id, "C")

    move_card(conn, c, column_id, 0)  # C to the top
    board = get_board_data(conn, board_id)
    assert board["columns"][0]["cardIds"] == [str(c), str(a), str(b)]

    move_card(conn, a, column_id, 2)  # A to the end
    board = get_board_data(conn, board_id)
    assert board["columns"][0]["cardIds"] == [str(c), str(b), str(a)]


def test_move_card_across_columns(conn):
    board_id = _board_id(conn)
    columns = get_board_data(conn, board_id)["columns"]
    source_id = int(columns[0]["id"])
    target_id = int(columns[1]["id"])
    a = create_card(conn, source_id, "A")
    b = create_card(conn, source_id, "B")
    x = create_card(conn, target_id, "X")

    move_card(conn, a, target_id, 1)  # A after X in target column
    board = get_board_data(conn, board_id)
    assert board["columns"][0]["cardIds"] == [str(b)]
    assert board["columns"][1]["cardIds"] == [str(x), str(a)]


def test_move_card_missing_returns_false(conn):
    assert move_card(conn, 9999, 1, 0) is False


def test_move_card_rejects_negative_index(conn):
    board_id = _board_id(conn)
    column_id = int(_first_column_id(conn, board_id))
    create_card(conn, column_id, "A")
    with pytest.raises(ValueError):
        move_card(conn, 1, column_id, -1)


def test_rename_column(conn):
    board_id = _board_id(conn)
    column_id = int(_first_column_id(conn, board_id))
    rename_column(conn, column_id, "Nueva Columna")
    assert get_column(conn, column_id)["title"] == "Nueva Columna"


def test_multiple_users_have_independent_boards(conn):
    conn.execute(
        "INSERT INTO users (username, password) VALUES ('usuario2', 'clave2')"
    )
    user1 = get_user_by_username(conn, "usuario")
    user2 = get_user_by_username(conn, "usuario2")

    board1 = get_or_create_board(conn, user1["id"])
    board2 = get_or_create_board(conn, user2["id"])
    assert board1 != board2

    column1 = int(_first_column_id(conn, board1))
    create_card(conn, column1, "Solo de usuario 1")

    assert get_board_data(conn, board1)["cards"]
    assert get_board_data(conn, board2)["cards"] == {}


def test_ownership_checks(conn):
    board_id = _board_id(conn)
    column_id = int(_first_column_id(conn, board_id))
    card_id = create_card(conn, column_id, "A")

    assert column_belongs_to_board(conn, column_id, board_id) is True
    assert column_belongs_to_board(conn, 9999, board_id) is False
    assert card_belongs_to_board(conn, card_id, board_id) is True
    assert card_belongs_to_board(conn, 9999, board_id) is False
