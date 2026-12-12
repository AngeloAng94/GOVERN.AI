import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Menu, X } from "lucide-react";
import Logo from "@/components/Logo";
import { useLanguage } from "@/contexts/LanguageContext";

/**
 * Public header shared by the landing page and the login page
 * (fixed, logo left, CTA right — same structure as antherasystems.com).
 */
export default function SiteHeader({ links = [], cta }) {
  const { lang, toggleLang } = useLanguage();
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const langButton = (
    <button
      type="button"
      onClick={toggleLang}
      className="px-3 py-1.5 rounded-lg text-xs font-mono-brand font-medium tracking-wider border border-white/10 text-slate-300 hover:text-white hover:bg-white/[0.06] transition-colors"
      aria-label={lang === "it" ? "Switch to English" : "Passa all'italiano"}
      data-testid="lang-toggle"
    >
      {lang === "it" ? "EN" : "IT"}
    </button>
  );

  return (
    <header
      className={`fixed top-0 inset-x-0 z-50 transition-colors duration-300 ${
        scrolled || open ? "bg-[#070A16]/85 backdrop-blur-xl border-b border-white/[0.06]" : "bg-transparent border-b border-transparent"
      }`}
      data-testid="site-header"
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 md:h-20 flex items-center justify-between gap-4">
        <Link to="/" className="shrink-0" aria-label="GOVERN.AI — home">
          <Logo variant="compact" size={40} />
        </Link>

        {links.length > 0 && (
          <nav aria-label={lang === "it" ? "Sezioni" : "Sections"} className="hidden lg:flex items-center gap-1">
            {links.map(l => (
              <a key={l.href} href={l.href} className="px-4 py-2 rounded-lg text-sm font-medium text-slate-400 hover:text-white hover:bg-white/[0.04] transition-colors">
                {l.label}
              </a>
            ))}
          </nav>
        )}

        <div className="hidden sm:flex items-center gap-2">
          {langButton}
          {cta}
        </div>

        <div className="flex sm:hidden items-center gap-2">
          {langButton}
          {(links.length > 0 || cta) && (
            <button
              type="button"
              onClick={() => setOpen(o => !o)}
              className="p-2 rounded-lg text-slate-300 hover:text-white hover:bg-white/[0.06]"
              aria-expanded={open}
              aria-controls="mobile-menu"
              aria-label={open ? (lang === "it" ? "Chiudi menu" : "Close menu") : (lang === "it" ? "Apri menu" : "Open menu")}
              data-testid="mobile-menu-toggle"
            >
              {open ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          )}
        </div>
      </div>

      {open && (
        <div id="mobile-menu" className="sm:hidden border-t border-white/[0.06] px-4 pb-5 pt-2 space-y-1">
          {links.map(l => (
            <a key={l.href} href={l.href} onClick={() => setOpen(false)} className="block px-3 py-3 rounded-lg text-sm text-slate-300 hover:text-white hover:bg-white/[0.04]">
              {l.label}
            </a>
          ))}
          {cta && <div className="pt-2" onClick={() => setOpen(false)}>{cta}</div>}
        </div>
      )}
    </header>
  );
}
