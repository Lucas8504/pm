"""SQLite data access layer for the Kanban board.

The database file, tables and seed data are created automatically if they
do not exist (see docs/schema.json and docs/DATABASE.md).
"""

import os
import sqlite3
from pathlib import Path
from typing import Optional

DEFAULT_DB_PATH = Path(os.environ.get("DB_PATH", "data/app.db"))

DEFAULT_USER = ("usuario", "contraseña")

DEFAULT_COLUMNS = [
    ("Backlog", 0),
    ("Discovery", 1),
    ("In Progress", 2),
    ("Review", 3),
    ("Done", 4),
]

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS boards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL DEFAULT 'Mi Tablero',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS board_columns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    board_id INTEGER NOT NULL REFERENCES boards(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    position INTEGER NOT NULL,
    UNIQUE (board_id, position)
);

CREATE TABLE IF NOT EXISTS cards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    column_id INTEGER NOT NULL REFERENCES board_columns(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT '',
    position INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (column_id, position)
);
"""


def init_db(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Create the database file, tables and seed user if they don't exist."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    # check_same_thread=False: FastAPI runs sync handlers in a threadpool,
    # so the shared connection is used from multiple threads.
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_SQL)
    conn.execute(
        "INSERT OR IGNORE INTO users (username, password) VALUES (?, ?)",
        DEFAULT_USER,
    )
    conn.commit()
    return conn


def get_user_by_username(conn: sqlite3.Connection, username: str):
    return conn.execute(
        "SELECT id, username FROM users WHERE username = ?", (username,)
    ).fetchone()


def get_or_create_board(conn: sqlite3.Connection, user_id: int) -> int:
    """Return the user's board id, creating the board with its fixed columns on first access."""
    row = conn.execute(
        "SELECT id FROM boards WHERE user_id = ?", (user_id,)
    ).fetchone()
    if row is not None:
        return row["id"]
    cursor = conn.execute(
        "INSERT INTO boards (user_id, name) VALUES (?, ?)", (user_id, "Mi Tablero")
    )
    board_id = cursor.lastrowid
    for title, position in DEFAULT_COLUMNS:
        conn.execute(
            "INSERT INTO board_columns (board_id, title, position) VALUES (?, ?, ?)",
            (board_id, title, position),
        )
    conn.commit()
    return board_id


def get_column(conn: sqlite3.Connection, column_id: int):
    return conn.execute(
        "SELECT id, board_id, title, position FROM board_columns WHERE id = ?",
        (column_id,),
    ).fetchone()


def get_card(conn: sqlite3.Connection, card_id: int):
    return conn.execute(
        "SELECT id, column_id, title, details, position FROM cards WHERE id = ?",
        (card_id,),
    ).fetchone()


def card_belongs_to_board(conn: sqlite3.Connection, card_id: int, board_id: int) -> bool:
    row = conn.execute(
        "SELECT 1 FROM cards JOIN board_columns ON board_columns.id = cards.column_id "
        "WHERE cards.id = ? AND board_columns.board_id = ?",
        (card_id, board_id),
    ).fetchone()
    return row is not None


def column_belongs_to_board(conn: sqlite3.Connection, column_id: int, board_id: int) -> bool:
    row = conn.execute(
        "SELECT 1 FROM board_columns WHERE id = ? AND board_id = ?",
        (column_id, board_id),
    ).fetchone()
    return row is not None


def get_board_data(conn: sqlite3.Connection, board_id: int) -> dict:
    """Return the board in the BoardData shape used by the frontend."""
    columns = conn.execute(
        "SELECT id, title FROM board_columns WHERE board_id = ? ORDER BY position",
        (board_id,),
    ).fetchall()
    cards = conn.execute(
        "SELECT cards.id, cards.title, cards.details, cards.column_id FROM cards "
        "JOIN board_columns ON board_columns.id = cards.column_id "
        "WHERE board_columns.board_id = ? ORDER BY cards.position",
        (board_id,),
    ).fetchall()

    cards_by_id = {}
    cards_by_column = {}
    for card in cards:
        key = str(card["id"])
        cards_by_id[key] = {
            "id": key,
            "title": card["title"],
            "details": card["details"],
        }
        cards_by_column.setdefault(card["column_id"], []).append(key)

    return {
        "columns": [
            {
                "id": str(column["id"]),
                "title": column["title"],
                "cardIds": cards_by_column.get(column["id"], []),
            }
            for column in columns
        ],
        "cards": cards_by_id,
    }


def create_card(
    conn: sqlite3.Connection, column_id: int, title: str, details: str = ""
) -> int:
    """Append a new card at the end of the column and return its id."""
    row = conn.execute(
        "SELECT COALESCE(MAX(position) + 1, 0) AS next FROM cards WHERE column_id = ?",
        (column_id,),
    ).fetchone()
    cursor = conn.execute(
        "INSERT INTO cards (column_id, title, details, position) VALUES (?, ?, ?, ?)",
        (column_id, title, details, row["next"]),
    )
    conn.commit()
    return cursor.lastrowid


def update_card(
    conn: sqlite3.Connection,
    card_id: int,
    title: Optional[str] = None,
    details: Optional[str] = None,
) -> None:
    conn.execute(
        "UPDATE cards SET title = COALESCE(?, title), details = COALESCE(?, details), "
        "updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (title, details, card_id),
    )
    conn.commit()


def delete_card(conn: sqlite3.Connection, card_id: int) -> bool:
    cursor = conn.execute("DELETE FROM cards WHERE id = ?", (card_id,))
    conn.commit()
    return cursor.rowcount > 0


def rename_column(conn: sqlite3.Connection, column_id: int, title: str) -> None:
    conn.execute(
        "UPDATE board_columns SET title = ? WHERE id = ?", (title, column_id)
    )
    conn.commit()


def _apply_order(conn: sqlite3.Connection, column_id: int, card_ids: list) -> None:
    """Reassign positions for the given cards in a column.

    A first pass moves every card to a temporary negative position so the
    UNIQUE (column_id, position) constraint is never violated between updates.
    """
    for index, card_id in enumerate(card_ids):
        conn.execute(
            "UPDATE cards SET column_id = ?, position = ? WHERE id = ?",
            (column_id, -(index + 1), card_id),
        )
    for index, card_id in enumerate(card_ids):
        conn.execute(
            "UPDATE cards SET column_id = ?, position = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (column_id, index, card_id),
        )


def move_card(
    conn: sqlite3.Connection, card_id: int, to_column_id: int, to_index: int
) -> bool:
    """Move a card to to_index inside to_column_id. Returns False if the card doesn't exist."""
    card = get_card(conn, card_id)
    if card is None:
        return False
    if to_index < 0:
        raise ValueError("to_index must be >= 0")

    from_column_id = card["column_id"]
    # Park the card in a unique out-of-range slot so the reorder passes below
    # never violate UNIQUE (column_id, position) while other cards shift.
    conn.execute(
        "UPDATE cards SET position = ? WHERE id = ?",
        (-(10**9 + card_id), card_id),
    )

    source_ids = [
        row["id"]
        for row in conn.execute(
            "SELECT id FROM cards WHERE column_id = ? AND id != ? ORDER BY position",
            (from_column_id, card_id),
        )
    ]

    if to_column_id == from_column_id:
        source_ids.insert(to_index, card_id)
        _apply_order(conn, from_column_id, source_ids)
    else:
        _apply_order(conn, from_column_id, source_ids)
        target_ids = [
            row["id"]
            for row in conn.execute(
                "SELECT id FROM cards WHERE column_id = ? ORDER BY position",
                (to_column_id,),
            )
        ]
        target_ids.insert(to_index, card_id)
        _apply_order(conn, to_column_id, target_ids)

    conn.commit()
    return True
