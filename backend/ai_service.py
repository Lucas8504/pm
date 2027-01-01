"""AI service: prompt building, structured output parsing and board updates.

The AI always receives the full board JSON plus the user's question and the
conversation history. It must answer with a single JSON object (Structured
Outputs) containing its text reply and an optional set of board operations.
"""

import json
from typing import List, Optional

from pydantic import BaseModel, field_validator

from database import (
    card_belongs_to_board,
    column_belongs_to_board,
    create_card,
    delete_card,
    get_board_data,
    get_or_create_board,
    move_card,
    rename_column,
    update_card,
)
from openrouter import ChatMessage, get_openrouter_client

SYSTEM_PROMPT = """You are an AI assistant that manages a Kanban board.

You receive:
1. The current board state as JSON: {"columns": [{"id", "title", "cardIds"}], "cards": {"<id>": {"id", "title", "details"}}}.
2. The conversation history.
3. The user's request.

You MUST respond with ONLY one valid JSON object (no markdown, no code fences, no extra text) with exactly this shape:

{
  "reply": "<your text answer to the user>",
  "board_update": null
}

or

{
  "reply": "<your text answer to the user>",
  "board_update": {
    "create_cards": [{"column_id": "<existing column id>", "title": "...", "details": "..."}],
    "update_cards": [{"card_id": "<existing card id>", "title": "...", "details": "..."}],
    "move_cards": [{"card_id": "<existing card id>", "to_column_id": "<existing column id>", "to_index": 0}],
    "delete_cards": ["<existing card id>"],
    "rename_columns": [{"column_id": "<existing column id>", "title": "..."}]
  }
}

Rules:
- All ids are strings taken from the provided board JSON. Never invent ids.
- to_index is the 0-based position inside the target column.
- If no board change is needed, set "board_update" to null.
- "reply" is always required and must answer the user in their language."""


class AiOutputError(Exception):
    """Raised when the AI response cannot be parsed as valid structured output."""


def _as_str(value) -> Optional[str]:
    if value is None:
        return None
    return str(value)


class CreateCardOp(BaseModel):
    column_id: str
    title: str
    details: str = ""
    _normalize = field_validator("column_id", mode="before")(_as_str)


class UpdateCardOp(BaseModel):
    card_id: str
    title: Optional[str] = None
    details: Optional[str] = None
    _normalize = field_validator("card_id", mode="before")(_as_str)


class MoveCardOp(BaseModel):
    card_id: str
    to_column_id: str
    to_index: int
    _normalize = field_validator("card_id", "to_column_id", mode="before")(_as_str)


class RenameColumnOp(BaseModel):
    column_id: str
    title: str
    _normalize = field_validator("column_id", mode="before")(_as_str)


class BoardUpdate(BaseModel):
    create_cards: List[CreateCardOp] = []
    update_cards: List[UpdateCardOp] = []
    move_cards: List[MoveCardOp] = []
    delete_cards: List[str] = []
    rename_columns: List[RenameColumnOp] = []

    _normalize_delete = field_validator("delete_cards", mode="before")(
        lambda v: [str(x) for x in v] if isinstance(v, list) else v
    )


class AiStructuredOutput(BaseModel):
    reply: str
    board_update: Optional[BoardUpdate] = None


def build_ai_messages(
    board: dict, question: str, history: List[ChatMessage]
) -> List[ChatMessage]:
    """Build the message list: system prompt + history + board + question."""
    messages: List[ChatMessage] = [ChatMessage(role="system", content=SYSTEM_PROMPT)]
    for message in history:
        role = message.role if message.role in ("user", "assistant") else "user"
        messages.append(ChatMessage(role=role, content=message.content))
    messages.append(
        ChatMessage(
            role="user",
            content=(
                f"Board:\n{json.dumps(board)}\n\n"
                f"User request: {question}\n\n"
                "Respond ONLY with the JSON object."
            ),
        )
    )
    return messages


def parse_ai_output(content: str) -> AiStructuredOutput:
    """Parse and validate the AI structured output, tolerating code fences."""
    text = content.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]

    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end <= start:
        raise AiOutputError("No JSON object found in AI response")

    try:
        data = json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        raise AiOutputError(f"Invalid JSON from AI: {exc}")

    try:
        return AiStructuredOutput(**data)
    except Exception as exc:
        raise AiOutputError(f"AI output does not match expected schema: {exc}")


def _safe_int(value) -> Optional[int]:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def apply_board_update(conn, board_id: int, update: BoardUpdate) -> dict:
    """Apply the AI board operations, skipping any that reference unknown ids."""
    summary = {
        "created": 0,
        "updated": 0,
        "moved": 0,
        "deleted": 0,
        "renamed": 0,
        "skipped": 0,
    }

    for op in update.create_cards:
        column_id = _safe_int(op.column_id)
        if column_id is None or not column_belongs_to_board(conn, column_id, board_id):
            summary["skipped"] += 1
            continue
        create_card(conn, column_id, op.title, op.details)
        summary["created"] += 1

    for op in update.update_cards:
        card_id = _safe_int(op.card_id)
        if card_id is None or not card_belongs_to_board(conn, card_id, board_id):
            summary["skipped"] += 1
            continue
        update_card(conn, card_id, op.title, op.details)
        summary["updated"] += 1

    for op in update.move_cards:
        card_id = _safe_int(op.card_id)
        to_column_id = _safe_int(op.to_column_id)
        if (
            card_id is None
            or to_column_id is None
            or not card_belongs_to_board(conn, card_id, board_id)
            or not column_belongs_to_board(conn, to_column_id, board_id)
            or op.to_index < 0
        ):
            summary["skipped"] += 1
            continue
        move_card(conn, card_id, to_column_id, op.to_index)
        summary["moved"] += 1

    for raw_card_id in update.delete_cards:
        card_id = _safe_int(raw_card_id)
        if card_id is None or not card_belongs_to_board(conn, card_id, board_id):
            summary["skipped"] += 1
            continue
        delete_card(conn, card_id)
        summary["deleted"] += 1

    for op in update.rename_columns:
        column_id = _safe_int(op.column_id)
        if column_id is None or not column_belongs_to_board(conn, column_id, board_id):
            summary["skipped"] += 1
            continue
        rename_column(conn, column_id, op.title)
        summary["renamed"] += 1

    return summary


async def run_ai_chat(
    board: dict, question: str, history: List[ChatMessage]
) -> AiStructuredOutput:
    """Call OpenRouter with board + question + history and parse the output."""
    client = get_openrouter_client()
    messages = build_ai_messages(board, question, history)
    response = await client.chat_completion(messages, temperature=0.2)
    if not response.choices:
        raise AiOutputError("No choices returned from OpenRouter")
    return parse_ai_output(response.choices[0].message.content)
