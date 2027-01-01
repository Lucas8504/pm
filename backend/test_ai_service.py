"""Tests for the AI service: prompt building, output parsing and board updates."""

import json
from pathlib import Path

import pytest

from ai_service import (
    AiOutputError,
    BoardUpdate,
    CreateCardOp,
    MoveCardOp,
    RenameColumnOp,
    UpdateCardOp,
    apply_board_update,
    build_ai_messages,
    parse_ai_output,
)
from database import (
    create_card,
    get_board_data,
    get_or_create_board,
    get_user_by_username,
    init_db,
)
from openrouter import ChatMessage


@pytest.fixture
def conn(tmp_path):
    return init_db(tmp_path / "test.db")


@pytest.fixture
def board_id(conn):
    user = get_user_by_username(conn, "usuario")
    return get_or_create_board(conn, user["id"])


# --- Prompt building ---


def test_build_ai_messages_includes_system_history_board_question():
    board = {"columns": [], "cards": {}}
    history = [
        ChatMessage(role="user", content="hola"),
        ChatMessage(role="assistant", content="hi"),
        ChatMessage(role="tool", content="weird"),
    ]

    messages = build_ai_messages(board, "crea una tarjeta", history)

    assert messages[0].role == "system"
    assert "Kanban" in messages[0].content
    # Unknown roles are normalized to "user" (tool -> user)
    assert [m.role for m in messages[1:]] == ["user", "assistant", "user", "user"]
    last = messages[-1]
    assert last.role == "user"
    assert json.dumps(board) in last.content
    assert "crea una tarjeta" in last.content


def test_build_ai_messages_without_history():
    messages = build_ai_messages({"columns": [], "cards": {}}, "hola", [])
    assert len(messages) == 2
    assert messages[0].role == "system"
    assert messages[1].role == "user"


# --- Structured output parsing ---


def test_parse_ai_output_plain_json():
    output = parse_ai_output('{"reply": "Listo"}')
    assert output.reply == "Listo"
    assert output.board_update is None


def test_parse_ai_output_with_fences():
    content = '```json\n{"reply": "Hecho", "board_update": null}\n```'
    output = parse_ai_output(content)
    assert output.reply == "Hecho"
    assert output.board_update is None


def test_parse_ai_output_with_surrounding_text():
    content = 'Sure! Here is the result: {"reply": "ok"} hope it helps'
    output = parse_ai_output(content)
    assert output.reply == "ok"


def test_parse_ai_output_full_board_update_coerces_int_ids():
    content = json.dumps(
        {
            "reply": "Cambiado",
            "board_update": {
                "create_cards": [{"column_id": 1, "title": "T", "details": "d"}],
                "update_cards": [{"card_id": 2, "title": "nuevo"}],
                "move_cards": [{"card_id": 2, "to_column_id": 3, "to_index": "1"}],
                "delete_cards": [4],
                "rename_columns": [{"column_id": 5, "title": "Nueva"}],
            },
        }
    )
    output = parse_ai_output(content)
    assert output.board_update is not None
    assert output.board_update.create_cards[0].column_id == "1"
    assert output.board_update.move_cards[0].to_index == 1
    assert output.board_update.delete_cards == ["4"]


def test_parse_ai_output_empty_update_defaults():
    content = json.dumps({"reply": "nada", "board_update": {}})
    output = parse_ai_output(content)
    assert output.board_update is not None
    assert output.board_update.create_cards == []
    assert output.board_update.update_cards == []
    assert output.board_update.move_cards == []
    assert output.board_update.delete_cards == []
    assert output.board_update.rename_columns == []


def test_parse_ai_output_without_json_raises():
    with pytest.raises(AiOutputError):
        parse_ai_output("Lo siento, no puedo ayudarte.")


def test_parse_ai_output_invalid_json_raises():
    with pytest.raises(AiOutputError):
        parse_ai_output('{"reply": "roto", "board_update": {')


def test_parse_ai_output_wrong_schema_raises():
    with pytest.raises(AiOutputError):
        parse_ai_output('{"respuesta": "mal"}')


# --- Applying board updates ---


def test_apply_board_update_all_operations(conn, board_id):
    board = get_board_data(conn, board_id)
    col1 = int(board["columns"][0]["id"])
    col2 = int(board["columns"][1]["id"])
    card_a = create_card(conn, col1, "A", "")
    card_b = create_card(conn, col2, "B", "")

    update = BoardUpdate(
        create_cards=[CreateCardOp(column_id=str(col2), title="Nueva", details="d")],
        update_cards=[UpdateCardOp(card_id=str(card_a), title="Editada")],
        move_cards=[MoveCardOp(card_id=str(card_a), to_column_id=str(col2), to_index=0)],
        delete_cards=[str(card_b)],
        rename_columns=[RenameColumnOp(column_id=str(col1), title="Renombrada")],
    )

    summary = apply_board_update(conn, board_id, update)
    assert summary == {
        "created": 1,
        "updated": 1,
        "moved": 1,
        "deleted": 1,
        "renamed": 1,
        "skipped": 0,
    }

    result = get_board_data(conn, board_id)
    assert result["columns"][0]["title"] == "Renombrada"
    assert result["columns"][0]["cardIds"] == []
    assert result["columns"][1]["cardIds"][0] == str(card_a)
    assert result["cards"][str(card_a)]["title"] == "Editada"
    titles = [card["title"] for card in result["cards"].values()]
    assert "Nueva" in titles
    assert "B" not in titles


def test_apply_board_update_skips_invalid_ids(conn, board_id):
    update = BoardUpdate(
        create_cards=[CreateCardOp(column_id="9999", title="x")],
        update_cards=[UpdateCardOp(card_id="9999", title="x")],
        move_cards=[MoveCardOp(card_id="9999", to_column_id="9999", to_index=0)],
        delete_cards=["9999"],
        rename_columns=[RenameColumnOp(column_id="9999", title="x")],
    )

    summary = apply_board_update(conn, board_id, update)
    assert summary["skipped"] == 5
    assert summary["created"] == 0


def test_apply_board_update_rejects_negative_move_index(conn, board_id):
    board = get_board_data(conn, board_id)
    col1 = int(board["columns"][0]["id"])
    card_id = create_card(conn, col1, "A", "")

    update = BoardUpdate(
        move_cards=[MoveCardOp(card_id=str(card_id), to_column_id=str(col1), to_index=-1)]
    )
    summary = apply_board_update(conn, board_id, update)
    assert summary["skipped"] == 1
    assert summary["moved"] == 0
