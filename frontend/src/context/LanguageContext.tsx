"use client";

import { createContext, useContext, useState, useEffect, ReactNode } from "react";

type Language = "es" | "en";

interface Translations {
  // App
  appTitle: string;
  subtitle: string;
  focus: string;
  oneBoard: string;
  loading: string;
  
  // Login
  loginTitle: string;
  loginSubtitle: string;
  username: string;
  password: string;
  enter: string;
  loginHint: string;
  invalidCredentials: string;
  
  // Kanban
  kanbanTitle: string;
  addCard: string;
  cardTitle: string;
  cardDetails: string;
  addCardBtn: string;
  cancel: string;
  deleteCard: string;
  
  // AI Chat
  aiAssistant: string;
  aiSubtitle: string;
  typeMessage: string;
  send: string;
  thinking: string;
  closeChat: string;
  openChat: string;
  
  // Language
  language: string;
  spanish: string;
  english: string;
  
  // Kanban columns (default)
  backlog: string;
  discovery: string;
  inProgress: string;
  review: string;
  done: string;
  
  // Card actions
  renameColumn: string;
  editCard: string;
  deleteCardConfirm: string;
  noDetails: string;
  cards: string;
  dropCardHere: string;
}

const translations: Record<Language, Translations> = {
  es: {
    appTitle: "Kanban Studio",
    subtitle: "Mantén el impulso visible. Renombra columnas, arrastra tarjetas entre etapas y captura notas rápidas sin complicaciones.",
    focus: "Enfoque",
    oneBoard: "Un tablero. Cinco columnas. Cero desorden.",
    loading: "Cargando tablero...",
    loginTitle: "Kanban Studio - Iniciar sesión",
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
    noDetails: "Sin detalles",
    cards: "tarjetas",
    dropCardHere: "Suelta una tarjeta aquí",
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
    backlog: "Backlog",
    discovery: "Discovery",
    inProgress: "En Progreso",
    review: "Revisión",
    done: "Hecho",
    renameColumn: "Renombrar columna",
    editCard: "Editar tarjeta",
    deleteCardConfirm: "¿Eliminar esta tarjeta?",
  },
  en: {
    appTitle: "Kanban Studio",
    subtitle: "Keep momentum visible. Rename columns, drag cards between stages, and capture quick notes without getting buried in settings.",
    focus: "Focus",
    oneBoard: "One board. Five columns. Zero clutter.",
    loading: "Loading board...",
    loginTitle: "Kanban Studio - Sign in",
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
    noDetails: "No details",
    cards: "cards",
    dropCardHere: "Drop a card here",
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
    backlog: "Backlog",
    discovery: "Discovery",
    inProgress: "In Progress",
    review: "Review",
    done: "Done",
    renameColumn: "Rename column",
    editCard: "Edit card",
    deleteCardConfirm: "Delete this card?",
  },
};

interface LanguageContextType {
  language: Language;
  setLanguage: (lang: Language) => void;
  t: Translations;
}

const LanguageContext = createContext<LanguageContextType | undefined>(undefined);

export function LanguageProvider({ children }: { children: ReactNode }) {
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

  return (
    <LanguageContext.Provider value={{ language, setLanguage, t: translations[language] }}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  const context = useContext(LanguageContext);
  if (!context) {
    throw new Error("useLanguage must be used within a LanguageProvider");
  }
  return context;
}

export function useTranslation() {
  const { t } = useLanguage();
  return t;
}