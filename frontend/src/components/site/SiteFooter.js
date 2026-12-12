import React from "react";
import Logo from "@/components/Logo";
import { useLanguage } from "@/contexts/LanguageContext";

const ANTHERA_URL = "https://www.antherasystems.com";

/** Public footer: GOVERN.AI brand, link to the parent company, legal notes. */
export default function SiteFooter() {
  const { lang } = useLanguage();
  const it = lang === "it";
  return (
    <footer className="relative bg-[#070A16]" data-testid="site-footer">
      <div className="section-divider" />
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-10">
          <div>
            <Logo variant="full" size={64} />
            <p className="text-sm text-slate-400 leading-relaxed mt-5 max-w-xs">
              {it
                ? "Sovereign Control Plane per la governance degli agenti AI in azienda."
                : "Sovereign Control Plane for governing AI agents in the enterprise."}
            </p>
          </div>

          <div>
            <h2 className="font-display font-semibold text-sm text-white tracking-wide mb-4">ANTHERA Systems</h2>
            <a href={ANTHERA_URL} target="_blank" rel="noopener noreferrer" className="flex items-center gap-3 group" data-testid="footer-anthera-link">
              <img src="/brand/anthera-mark.svg" alt="" aria-hidden="true" className="h-8 w-auto" />
              <span className="flex flex-col">
                <span className="font-display font-bold text-base tracking-wider text-white leading-none">ANTHERA</span>
                <span className="font-mono-brand text-[10px] tracking-[0.3em] text-[#3B82F6] leading-none mt-1">SYSTEMS</span>
              </span>
              <span className="sr-only">{it ? "(apre il sito ANTHERA Systems)" : "(opens the ANTHERA Systems website)"}</span>
            </a>
            <p className="text-sm text-slate-400 mt-4">
              {it ? "GOVERN.AI è un prodotto di " : "GOVERN.AI is a product of "}
              <a href={ANTHERA_URL} target="_blank" rel="noopener noreferrer" className="text-[#6FC3F6] hover:text-white underline underline-offset-4">
                www.antherasystems.com
              </a>
            </p>
          </div>

          <div>
            <h2 className="font-display font-semibold text-sm text-white tracking-wide mb-4">{it ? "Note legali" : "Legal"}</h2>
            <ul className="space-y-2.5 text-sm">
              <li><a href={`${ANTHERA_URL}/privacy-policy`} target="_blank" rel="noopener noreferrer" className="text-slate-400 hover:text-white">Privacy Policy</a></li>
              <li><a href={`${ANTHERA_URL}/terms-of-service`} target="_blank" rel="noopener noreferrer" className="text-slate-400 hover:text-white">Terms of Service</a></li>
              <li><a href={`${ANTHERA_URL}/contact`} target="_blank" rel="noopener noreferrer" className="text-slate-400 hover:text-white">{it ? "Contatti" : "Contact"}</a></li>
            </ul>
          </div>
        </div>

        <div className="mt-12 pt-6 border-t border-white/[0.06] flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
          <p className="text-xs text-slate-400">&copy; 2026 ANTHERA Systems. {it ? "Tutti i diritti riservati." : "All rights reserved."}</p>
          <p className="font-mono-brand text-[10px] tracking-[0.2em] text-slate-400 uppercase">
            {it
              ? "Gli score sono indicatori euristici, non certificazioni"
              : "Scores are heuristic indicators, not certifications"}
          </p>
        </div>
      </div>
    </footer>
  );
}
