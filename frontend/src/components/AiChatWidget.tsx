"use client";

import { useState, useRef, useEffect } from "react";
import { aiChat } from "@/lib/api";
import type { BoardData } from "@/lib/kanban";

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

type HistoryMessage = { role: "user" | "assistant"; content: string };

interface AiChatResponse {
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
}

export function AiChatWidget({ onBoardUpdate }: { onBoardUpdate: (board: BoardData) => void }) {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  
  const addUserMessage = (content: string) => {
    setMessages((prev) => [...prev, { role: "user", content }]);
  };
  
  const addAssistantMessage = (content: string) => {
    setMessages((prev) => [...prev, { role: "assistant", content }]);
  };
  const [inputValue, setInputValue] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [history, setHistory] = useState<HistoryMessage[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [isMounted, setIsMounted] = useState(false);

  useEffect(() => {
    setIsMounted(true);
  }, []);

  const scrollToBottom = () => {
    if (isMounted && messagesEndRef.current && typeof messagesEndRef.current.scrollIntoView === "function") {
      messagesEndRef.current.scrollIntoView({ behavior: "smooth" });
    }
  };

  useEffect(() => {
    if (isMounted) {
      scrollToBottom();
    }
  }, [messages, isMounted]);

    const handleSend = async () => {
    if (!inputValue.trim() || isLoading) return;

    const userMessage = inputValue.trim();
    setInputValue("");
    setIsLoading(true);

    addUserMessage(userMessage);

    try {
      const response = await aiChat({
        question: userMessage,
        history: history.map((m) => ({ role: m.role, content: m.content })),
      });

      addAssistantMessage(response.reply);
      setHistory((prev) => [...prev, { role: "user" as const, content: userMessage }, { role: "assistant" as const, content: response.reply }] as HistoryMessage[]);

      if (response.applied && (response.applied.created + response.applied.updated + response.applied.moved + response.applied.deleted + response.applied.renamed > 0)) {
        onBoardUpdate(response.board);
      }
    } catch (error) {
      console.error("AI chat error:", error);
      setMessages((prev) => [...prev, { role: "assistant", content: "Error al contactar la IA. Inténtalo de nuevo." }]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <>
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="fixed bottom-6 right-6 z-50 w-14 h-14 rounded-full bg-[var(--secondary-purple)] text-white shadow-lg hover:brightness-110 transition-all duration-200 flex items-center justify-center focus:outline-none focus:ring-2 focus:ring-[var(--secondary-purple)] focus:ring-offset-2"
        aria-label={isOpen ? "Cerrar chat" : "Abrir chat con IA"}
      >
        {isOpen ? (
          <svg className="w-7 h-7" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        ) : (
          <svg className="w-7 h-7" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
          </svg>
        )}
      </button>

      {isOpen && (
        <div className="fixed bottom-6 right-6 z-50 w-full max-w-md h-[500px] bg-white rounded-2xl border border-[var(--stroke)] shadow-xl flex flex-col overflow-hidden animate-slide-in">
          <div className="flex items-center justify-between p-4 border-b border-[var(--stroke)] bg-[var(--surface)] rounded-t-2xl">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-full bg-[var(--secondary-purple)] flex items-center justify-center text-white">
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                </svg>
              </div>
              <div>
                <p className="font-semibold text-[var(--navy-dark)]">Asistente IA</p>
                <p className="text-xs text-[var(--gray-text)]">Tu asistente de tablero</p>
              </div>
            </div>
            <button
              onClick={() => setIsOpen(false)}
              className="p-2 rounded-lg hover:bg-[var(--stroke)] text-[var(--gray-text)] transition-colors"
              aria-label="Cerrar chat"
              data-testid="chat-close-button"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-4" ref={messagesEndRef}>
            {messages.length === 0 && (
              <div className="text-center text-[var(--gray-text)] py-8">
                <p className="text-sm">¡Hola! Soy tu asistente de tablero.</p>
                <p className="text-xs mt-1">Pídeme crear tarjetas, moverlas, renombrar columnas...</p>
              </div>
            )}
            {messages.map((message, index) => (
              <div
                key={index}
                className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}
              >
                <div
                  className={`max-w-[80%] px-4 py-3 rounded-2xl ${
                    message.role === "user"
                      ? "bg-[var(--secondary-purple)] text-white rounded-tr-sm"
                      : "bg-[var(--surface)] text-[var(--navy-dark)] rounded-tl-sm"
                  }`}
                >
                  <p className="text-sm whitespace-pre-wrap">{message.content}</p>
                </div>
              </div>
            ))}
            {isLoading && (
              <div className="flex justify-start">
                <div className="bg-[var(--surface)] text-[var(--navy-dark)] px-4 py-3 rounded-2xl rounded-tl-sm">
                  <div className="flex items-center gap-2 text-sm">
                    <div className="w-4 h-4 border-2 border-[var(--secondary-purple)] border-t-transparent rounded-full animate-spin"></div>
                    <span className="text-[var(--gray-text)]">Pensando...</span>
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <div className="p-4 border-t border-[var(--stroke)] bg-[var(--surface)] rounded-b-2xl">
            <form onSubmit={(e) => { e.preventDefault(); handleSend(); }} className="flex gap-2">
              <input
                type="text"
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Escribe tu mensaje..."
                className="flex-1 px-4 py-2.5 rounded-xl border border-[var(--stroke)] bg-white text-[var(--navy-dark)] placeholder-[var(--gray-text)] focus:outline-none focus:border-[var(--primary-blue)] focus:ring-1 focus:ring-[var(--primary-blue)]"
                disabled={isLoading}
                autoComplete="off"
              />
              <button
                type="submit"
                disabled={isLoading || !inputValue.trim()}
                className="px-5 py-2.5 rounded-xl bg-[var(--secondary-purple)] text-white font-semibold hover:brightness-110 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
              >
                Enviar
              </button>
            </form>
          </div>
        </div>
      )}
    </>
  );
}