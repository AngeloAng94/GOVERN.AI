import React, { createContext, useContext, useState, useCallback, useEffect } from "react";
import en from "../locales/en.json";
import it from "../locales/it.json";

const translations = { en, it };

const LanguageContext = createContext();

export const LanguageProvider = ({ children }) => {
  // Saved choice first, then the browser language (Italian or English).
  const [lang, setLangState] = useState(() => {
    try {
      const saved = localStorage.getItem("governai_lang");
      if (saved === "it" || saved === "en") return saved;
    } catch {}
    return (navigator.language || "").toLowerCase().startsWith("it") ? "it" : "en";
  });

  const setLang = useCallback((value) => {
    setLangState(value);
    try { localStorage.setItem("governai_lang", value); } catch {}
  }, []);

  useEffect(() => { document.documentElement.lang = lang; }, [lang]);

  const t = useCallback((key) => {
    return translations[lang]?.[key] || translations.en[key] || key;
  }, [lang]);

  const toggleLang = useCallback(() => {
    setLang(lang === "en" ? "it" : "en");
  }, [lang, setLang]);

  return (
    <LanguageContext.Provider value={{ lang, setLang, toggleLang, t }}>
      {children}
    </LanguageContext.Provider>
  );
};

export const useLanguage = () => useContext(LanguageContext);
