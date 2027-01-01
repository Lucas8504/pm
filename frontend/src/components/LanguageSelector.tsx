"use client";

import { useState, useEffect } from "react";

type Language = "es" | "en";

const translations = {
  es: {
    appTitle: "Kanban Studio",
    subtitle: "Mantén el impulso visible. Renombra columnas, arrastra tarjetas entre etapas y captura notas rápidas sin complicaciones.",
    focus: "Enfoque",
    oneBoard: "Un tablero. Cinco columnas. Cero desorden.",
    loading: "Cargando tablero...",
    loginTitle: "Iniciar sesión - Kanban Studio",
    loginSubtitle: "Inicia sesión para ver tu tablero",
    username: "Usuario",
    password: "Contraseña",
    enter: "Entrar",
    loginHint: 'MVP: usuario "usuario" / contraseña "contraseña"',
    invalidCredentials: "Credenciales inválidas. Inténtalo de nuevo.",
    kanbanTitle: "Kanban Studio",
    addCard: "Agregar una tarjeta",
    cardTitle: "Título de la tarjeta",
    cardDetails: "Detalles",
    addCardBtn: "Agregar tarjeta",
    cancel: "Cancelar",
    deleteCard: "Eliminar",
    aiAssistant: "Asistente IA",
    aiSubtitle: "Tu asistente de tablero",
    typeMessage: "Escribe tu mensaje...",
    send: "Enviar",
    thinking: "Pensando...",
    closeChat: "Cerrar chat",
    openChat: "Abrir chat con IA",
    language: "Idioma",
    spanish: "Español",
    english: "Inglés",
  },
  en: {
    appTitle: "Kanban Studio",
    subtitle: "Keep momentum visible. Rename columns, drag cards between stages, and capture quick notes without getting buried in settings.",
    focus: "Focus",
    oneBoard: "One board. Five columns. Zero clutter.",
    loading: "Loading board...",
    loginTitle: "Sign in - Kanban Studio",
    loginSubtitle: "Sign in to view your board",
    username: "Username",
    password: "Password",
    enter: "Sign in",
    loginHint: 'MVP: username "usuario" / password "contraseña"',
    invalidCredentials: "Invalid credentials. Please try again.",
    kanbanTitle: "Kanban Studio",
    addCard: "Add a card",
    cardTitle: "Card title",
    cardDetails: "Details",
    addCardBtn: "Add card",
    cancel: "Cancel",
    deleteCard: "Delete",
    aiAssistant: "AI Assistant",
    aiSubtitle: "Your board assistant",
    typeMessage: "Type your message...",
    send: "Send",
    thinking: "Thinking...",
    closeChat: "Close chat",
    openChat: "Open AI chat",
    language: "Language",
    spanish: "Spanish",
    english: "English",
  },
};

export function useLanguage() {
  const [language, setLanguage] = useState<Language>(() => {
    if (typeof window !== "undefined") {
      return (localStorage.getItem("language") as Language) || "es";
    }
    return "es";
  });

  useEffect(() => {
    localStorage.setItem("language", language);
    document.documentElement.lang = language;
  }, [language]);

  const t = translations[language];

  return { language, setLanguage, t };
}

export function LanguageSelector() {
  const { language, setLanguage, t } = useLanguage();

  return (
    <div className="flex items-center gap-2">
      <span className="text-xs font-semibold uppercase tracking-[0.2em] text-[var(--gray-text)]">
        {t.language}
      </span>
      <select
        value={language}
        onChange={(e) => setLanguage(e.target.value as Language)}
        className="px-3 py-1.5 rounded-xl border border-[var(--stroke)] bg-white text-sm font-medium text-[var(--navy-dark)] outline-none focus:border-[var(--primary-blue)] cursor-pointer"
      >
        <option value="es">{t.spanish}</option>
        <option value="en">{t.english}</option>
      </select>
    </div>
  );
}