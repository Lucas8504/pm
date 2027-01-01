/** API client for the Kanban board backend */

import type { BoardData, Card } from "./kanban";

const API_BASE = "/api";

type ApiResponse<T> = {
  data: T;
  error?: string;
};

export type ChatMessage = { role: "user" | "assistant"; content: string };

export type AiChatResponse = {
  reply: string;
  applied: {
    created: number;
    updated: number;
    moved: number;
    deleted: number;
    renamed: number;
    skipped: number;
  };
  board: BoardData;
};

export async function aiChat(payload: {
  question: string;
  history: Array<{ role: "user" | "assistant"; content: string }>;
}): Promise<AiChatResponse> {
  const response = await fetch(`${API_BASE}/ai/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.detail || `AI chat failed: ${response.status}`);
  }
  return response.json();
}

export async function fetchBoard(): Promise<BoardData> {
  const response = await fetch(`${API_BASE}/board`);
  if (!response.ok) {
    throw new Error(`Failed to fetch board: ${response.status}`);
  }
  return response.json();
}

export async function createCard(
  columnId: string,
  title: string,
  details: string = ""
): Promise<Card> {
  const response = await fetch(`${API_BASE}/cards`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ column_id: parseInt(columnId, 10), title, details }),
  });
  if (!response.ok) {
    throw new Error(`Failed to create card: ${response.status}`);
  }
  const card = await response.json();
  return { id: card.id, title: card.title, details: card.details };
}

export async function updateCard(
  cardId: string,
  title: string,
  details: string
): Promise<Card> {
  const response = await fetch(`${API_BASE}/cards/${cardId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, details }),
  });
  if (!response.ok) {
    throw new Error(`Failed to update card: ${response.status}`);
  }
  const card = await response.json();
  return { id: card.id, title: card.title, details: card.details };
}

export async function deleteCard(cardId: string): Promise<void> {
  const response = await fetch(`${API_BASE}/cards/${cardId}`, {
    method: "DELETE",
  });
  if (!response.ok) {
    throw new Error(`Failed to delete card: ${response.status}`);
  }
}

export async function moveCard(
  cardId: string,
  toColumnId: string,
  toIndex: number
): Promise<BoardData> {
  const response = await fetch(`${API_BASE}/cards/${cardId}/move`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ to_column_id: parseInt(toColumnId, 10), to_index: toIndex }),
  });
  if (!response.ok) {
    throw new Error(`Failed to move card: ${response.status}`);
  }
  return response.json();
}

export async function renameColumn(columnId: string, title: string): Promise<void> {
  const response = await fetch(`${API_BASE}/columns/${columnId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title }),
  });
  if (!response.ok) {
    throw new Error(`Failed to rename column: ${response.status}`);
  }
}

export async function checkSession(): Promise<boolean> {
  const response = await fetch(`${API_BASE}/session`);
  return response.ok;
}