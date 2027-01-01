"use client";

import { useLanguage } from "@/context/LanguageContext";
import { ReactNode } from "react";

export function RootLayoutContent({ children }: { children: ReactNode }) {
  const { language } = useLanguage();

  return (
    <html lang={language}>
      <body className={`${displayFont.variable} ${bodyFont.variable}`}>
        {children}
      </body>
    </html>
  );
}

// Need to import fonts here for the client component
import { Manrope, Space_Grotesk } from "next/font/google";

const displayFont = Space_Grotesk({
  variable: "--font-display",
  subsets: ["latin"],
});

const bodyFont = Manrope({
  variable: "--font-body",
  subsets: ["latin"],
});