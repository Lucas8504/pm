"use client";

import { useState, useEffect, useMemo } from "react";
import {
  DndContext,
  DragOverlay,
  PointerSensor,
  useSensor,
  useSensors,
  closestCorners,
  type DragEndEvent,
  type DragStartEvent,
} from "@dnd-kit/core";
import { KanbanColumn } from "@/components/KanbanColumn";
import { KanbanCardPreview } from "@/components/KanbanCardPreview";
import { AiChatWidget } from "@/components/AiChatWidget";
import { LanguageSelector } from "@/components/LanguageSelector";
import { checkSession, createCard, deleteCard, moveCard, renameColumn, aiChat, type AiChatResponse } from "@/lib/api";
import { type BoardData, type Card, createId } from "@/lib/kanban";

export function KanbanBoard() {
  const [board, setBoard] = useState<BoardData | null>(null);
  const [activeCardId, setActiveCardId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const handleAiChatResponse = (response: AiChatResponse) => {
    setBoard(response.board);
  };

  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: { distance: 6 },
    })
  );

  const cardsById = useMemo(() => board?.cards ?? {}, [board]);
  const activeCard = activeCardId ? cardsById[activeCardId] : null;

  // Load board from backend on mount (client-side only)
  useEffect(() => {
    let mounted = true;
    setIsLoading(true);
    checkSession()
      .then((ok) => {
        if (!ok) {
          if (typeof window !== "undefined") window.location.href = "/login";
          return Promise.reject("Not authenticated");
        }
        return import("@/lib/api").then((mod) => mod.fetchBoard());
      })
      .then((data) => {
        if (mounted) setBoard(data);
      })
      .catch(() => {
        if (typeof window !== "undefined") window.location.href = "/login";
      })
      .finally(() => {
        if (mounted) setIsLoading(false);
      });
    return () => { mounted = false; };
  }, []);

  const handleDragStart = (event: DragStartEvent) => {
    setActiveCardId(event.active.id as string);
  };

  const handleDragEnd = async (event: DragEndEvent) => {
    const { active, over } = event;
    setActiveCardId(null);

    if (!over || active.id === over.id || !board) {
      return;
    }

    const fromColumn = board.columns.find((col) =>
      col.cardIds.includes(active.id as string)
    );
    const toColumn = board.columns.find((col) => col.id === over.id);

    if (!fromColumn) return;

    const fromIndex = fromColumn.cardIds.indexOf(active.id as string);

    let toIndex = 0;
    if (toColumn) {
      if (toColumn.id === fromColumn.id) {
        // Reordering in same column
        toIndex = toColumn.cardIds.indexOf(over.id as string);
        if (toIndex <= fromIndex) toIndex += 1;
      } else {
        toIndex = 0;
      }
    } else {
      toIndex = 0;
    }

    try {
      const newBoard = await moveCard(
        active.id as string,
        toColumn?.id ?? fromColumn.id,
        toIndex
      );
      setBoard(newBoard);
    } catch (e) {
      console.error("Failed to move card", e);
    }
  };

  const handleRenameColumn = async (columnId: string, title: string) => {
    if (!board) return;
    try {
      await renameColumn(columnId, title);
      setBoard((prev) => ({
        ...prev!,
        columns: prev!.columns.map((col) =>
          col.id === columnId ? { ...col, title } : col
        ),
      }));
    } catch (e) {
      console.error("Failed to rename column", e);
    }
  };

  const handleAddCard = async (columnId: string, title: string, details: string) => {
    if (!board) return;
    try {
      const card = await createCard(columnId, title, details || "No details yet.");
      setBoard((prev) => ({
        ...prev!,
        cards: {
          ...prev!.cards,
          [card.id]: card,
        },
        columns: prev!.columns.map((col) =>
          col.id === columnId ? { ...col, cardIds: [...col.cardIds, card.id] } : col
        ),
      }));
    } catch (e) {
      console.error("Failed to add card", e);
    }
  };

  const handleDeleteCard = async (columnId: string, cardId: string) => {
    if (!board) return;
    try {
      await deleteCard(cardId);
      setBoard((prev) => ({
        ...prev!,
        cards: Object.fromEntries(
          Object.entries(prev!.cards).filter(([id]) => id !== cardId)
        ),
        columns: prev!.columns.map((col) =>
          col.id === columnId
            ? { ...col, cardIds: col.cardIds.filter((id) => id !== cardId) }
            : col
        ),
      }));
    } catch (e) {
      console.error("Failed to delete card", e);
    }
  };

  if (isLoading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <p className="text-lg text-gray-600">Cargando tablero...</p>
      </div>
    );
  }

  if (!board) {
    return null;
  }

  return (
    <div className="relative overflow-hidden">
      <div className="pointer-events-none absolute left-0 top-0 h-[420px] w-[420px] -translate-x-1/3 -translate-y-1/3 rounded-full bg-[radial-gradient(circle,_rgba(32,157,215,0.25)_0%,_rgba(32,157,215,0.05)_55%,_transparent_70%)]" />
      <div className="pointer-events-none absolute bottom-0 right-0 h-[520px] w-[520px] translate-x-1/4 translate-y-1/4 rounded-full bg-[radial-gradient(circle,_rgba(117,57,145,0.18)_0%,_rgba(117,57,145,0.05)_55%,_transparent_75%)]" />

      <main className="relative mx-auto flex min-h-screen max-w-[1500px] flex-col gap-10 px-6 pb-16 pt-12">
        <header className="flex flex-col gap-6 rounded-[32px] border border-[var(--stroke)] bg-white/80 p-8 shadow-[var(--shadow)] backdrop-blur">
          <div className="flex flex-wrap items-start justify-between gap-6">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.35em] text-[var(--gray-text)]">
                Single Board Kanban
              </p>
              <h1 className="mt-3 font-display text-4xl font-semibold text-[var(--navy-dark)]">
                Kanban Studio
              </h1>
              <p className="mt-3 max-w-xl text-sm leading-6 text-[var(--gray-text)]">
                Keep momentum visible. Rename columns, drag cards between stages,
                and capture quick notes without getting buried in settings.
              </p>
            </div>
            <div className="rounded-2xl border border-[var(--stroke)] bg-[var(--surface)] px-5 py-4">
              <p className="text-xs font-semibold uppercase tracking-[0.25em] text-[var(--gray-text)]">
                Focus
              </p>
              <p className="mt-2 text-lg font-semibold text-[var(--primary-blue)]">
                One board. Five columns. Zero clutter.
              </p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-4">
            <LanguageSelector />
            {board.columns.map((column) => (
              <div
                key={column.id}
                className="flex items-center gap-2 rounded-full border border-[var(--stroke)] px-4 py-2 text-xs font-semibold uppercase tracking-[0.2em] text-[var(--navy-dark)]"
              >
                <span className="h-2 w-2 rounded-full bg-[var(--accent-yellow)]" />
                {column.title}
              </div>
            ))}
          </div>
        </header>

        <DndContext
          sensors={sensors}
          collisionDetection={closestCorners}
          onDragStart={handleDragStart}
          onDragEnd={handleDragEnd}
        >
          <section className="grid gap-6 lg:grid-cols-5">
            {board.columns.map((column) => (
              <KanbanColumn
                key={column.id}
                column={column}
                cards={column.cardIds.map((cardId) => board.cards[cardId])}
                onRename={handleRenameColumn}
                onAddCard={handleAddCard}
                onDeleteCard={handleDeleteCard}
              />
            ))}
          </section>
          <DragOverlay>
            {activeCard ? (
              <div className="w-[260px]">
                <KanbanCardPreview card={activeCard} />
              </div>
            ) : null}
          </DragOverlay>
        </DndContext>

        <AiChatWidget onBoardUpdate={setBoard} />
      </main>
    </div>
  );
}