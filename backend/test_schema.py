"""Schema tests for docs/schema.json (Parte 5 of the plan).

These tests validate that the database schema definition is valid JSON,
reflects the Kanban board structure, and supports multiple users even
though the MVP ships with a single one.
"""

import json
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "docs" / "schema.json"


def load_schema() -> dict:
    with SCHEMA_PATH.open(encoding="utf-8") as f:
        return json.load(f)


def test_schema_json_is_valid():
    """The JSON file parses and carries the expected top-level metadata."""
    schema = load_schema()
    assert schema["name"] == "kanban-studio-db"
    assert schema["engine"] == "SQLite"
    assert schema["version"] >= 1


def test_schema_has_expected_tables():
    schema = load_schema()
    assert set(schema["tables"]) == {"users", "boards", "board_columns", "cards"}


def test_users_table_supports_multiple_users():
    """users has a unique username and required credentials, so many users can exist."""
    schema = load_schema()
    users = schema["tables"]["users"]["columns"]
    assert users["id"]["primary_key"] is True
    assert users["username"]["unique"] is True
    assert users["password"]["nullable"] is False


def test_board_is_scoped_to_user():
    """Each board belongs to a user via a foreign key (multi-user ready)."""
    schema = load_schema()
    boards = schema["tables"]["boards"]["columns"]
    assert boards["user_id"]["references"] == "users.id"
    # MVP constraint: exactly one board per user.
    assert boards["user_id"]["unique"] is True


def test_board_columns_belong_to_board_and_keep_order():
    schema = load_schema()
    board_columns = schema["tables"]["board_columns"]["columns"]
    assert board_columns["board_id"]["references"] == "boards.id"
    assert board_columns["title"]["nullable"] is False
    assert board_columns["position"]["nullable"] is False
    index_columns = [
        index["columns"] for index in schema["tables"]["board_columns"]["indexes"]
    ]
    assert ["board_id", "position"] in index_columns


def test_cards_belong_to_column_and_keep_order():
    schema = load_schema()
    cards = schema["tables"]["cards"]["columns"]
    assert cards["column_id"]["references"] == "board_columns.id"
    assert cards["title"]["nullable"] is False
    index_columns = [index["columns"] for index in schema["tables"]["cards"]["indexes"]]
    assert ["column_id", "position"] in index_columns


def test_default_columns_match_frontend_board():
    """The five fixed columns mirror the demo board the frontend ships with."""
    schema = load_schema()
    titles = [column["title"] for column in schema["default_columns"]]
    positions = [column["position"] for column in schema["default_columns"]]
    assert titles == ["Backlog", "Discovery", "In Progress", "Review", "Done"]
    assert positions == [0, 1, 2, 3, 4]


def test_cascade_deletes_protect_integrity():
    schema = load_schema()
    assert schema["tables"]["boards"]["columns"]["user_id"]["on_delete"] == "CASCADE"
    assert schema["tables"]["board_columns"]["columns"]["board_id"]["on_delete"] == "CASCADE"
    assert schema["tables"]["cards"]["columns"]["column_id"]["on_delete"] == "CASCADE"


def test_migrations_track_schema_version():
    schema = load_schema()
    versions = [migration["version"] for migration in schema["migrations"]]
    assert schema["version"] in versions
