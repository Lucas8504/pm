import { vi, describe, it, expect, beforeEach } from "vitest";
import * as api from "@/lib/api";

const mockedFetch = vi.fn();
global.fetch = mockedFetch;

describe("API client", () => {
  const mockBoard = {
    columns: [
      { id: "col-1", title: "Backlog", cardIds: ["card-1"] },
    ],
    cards: {
      "card-1": { id: "card-1", title: "Card 1", details: "Details" },
    },
  };

  const mockCard = { id: "card-new", title: "New Card", details: "New details" };

  beforeEach(() => {
    mockedFetch.mockReset();
  });

  it("fetchBoard returns board data on success", async () => {
    mockedFetch.mockResolvedValue({
      ok: true,
      json: async () => mockBoard,
    });

    const result = await api.fetchBoard();
    expect(result).toEqual(mockBoard);
    expect(mockedFetch).toHaveBeenCalledWith("/api/board");
  });

  it("fetchBoard throws on error", async () => {
    mockedFetch.mockResolvedValue({
      ok: false,
      status: 401,
    });

    await expect(api.fetchBoard()).rejects.toThrow("Failed to fetch board: 401");
  });

  it("createCard sends POST request and returns card", async () => {
    mockedFetch.mockResolvedValue({
      ok: true,
      json: async () => ({ id: "card-new", title: "Test", details: "Details" }),
    });

    const card = await api.createCard("1", "Test", "Details");
    expect(card).toEqual({ id: "card-new", title: "Test", details: "Details" });
    expect(mockedFetch).toHaveBeenCalledWith("/api/cards", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ column_id: 1, title: "Test", details: "Details" }),
    });
  });

  it("createCard throws on error", async () => {
    mockedFetch.mockResolvedValue({
      ok: false,
      status: 500,
    });

    await expect(api.createCard("col-1", "Test")).rejects.toThrow("Failed to create card: 500");
  });

  it("updateCard sends PATCH request and returns card", async () => {
    mockedFetch.mockResolvedValue({
      ok: true,
      json: async () => ({ id: "card-1", title: "Updated", details: "New details" }),
    });

    const card = await api.updateCard("card-1", "Updated", "New details");
    expect(card).toEqual({ id: "card-1", title: "Updated", details: "New details" });
    expect(mockedFetch).toHaveBeenCalledWith("/api/cards/card-1", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: "Updated", details: "New details" }),
    });
  });

  it("deleteCard sends DELETE request", async () => {
    mockedFetch.mockResolvedValue({ ok: true });

    await api.deleteCard("card-1");
    expect(mockedFetch).toHaveBeenCalledWith("/api/cards/card-1", {
      method: "DELETE",
    });
  });

  it("moveCard sends POST request and returns board", async () => {
    const mockBoard = {
      columns: [{ id: "1", title: "Backlog", cardIds: ["1"] }],
      cards: { "1": { id: "1", title: "Card 1", details: "Details" } },
    };

    mockedFetch.mockResolvedValue({
      ok: true,
      json: async () => mockBoard,
    });

    const result = await api.moveCard("1", "2", 0);
    expect(result).toEqual(mockBoard);
    expect(mockedFetch).toHaveBeenCalledWith("/api/cards/1/move", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ to_column_id: 2, to_index: 0 }),
    });
  });

  it("renameColumn sends PATCH request", async () => {
    mockedFetch.mockResolvedValue({ ok: true });

    await api.renameColumn("col-1", "New Title");
    expect(mockedFetch).toHaveBeenCalledWith("/api/columns/col-1", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: "New Title" }),
    });
  });

  it("checkSession returns true on success", async () => {
    mockedFetch.mockResolvedValue({ ok: true });

    const result = await api.checkSession();
    expect(result).toBe(true);
    expect(mockedFetch).toHaveBeenCalledWith("/api/session");
  });

  it("checkSession returns false on error", async () => {
    mockedFetch.mockResolvedValue({ ok: false });

    const result = await api.checkSession();
    expect(result).toBe(false);
  });
});