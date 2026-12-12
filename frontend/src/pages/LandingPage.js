import React from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight, Bot, Gauge, FileText, Activity, ClipboardCheck, MessageSquare,
  ShieldAlert, Users, KeyRound, ListChecks, Scale, Eye, Lock, Info,
} from "lucide-react";
import Logo from "@/components/Logo";
import SiteHeader from "@/components/site/SiteHeader";
import SiteFooter from "@/components/site/SiteFooter";
import { useLanguage } from "@/contexts/LanguageContext";

const ANTHERA_CONTACT = "https://www.antherasystems.com/contact";
const DEMO_URL = "https://governai-demo-web.onrender.com";

/* All landing copy lives here, in both languages. Keep it factual: no
   unverified numbers, no "real-time", no integrations that do not exist,
   no certification claims. */
const COPY = {
  it: {
    nav: [
      { href: "#funzionalita", label: "Funzionalità" },
      { href: "#come-funziona", label: "Come funziona" },
      { href: "#ruoli", label: "Ruoli" },
      { href: "#per-chi", label: "Per chi è" },
    ],
    signIn: "Accedi",
    eyebrow: "Sovereign Control Plane · by ANTHERA",
    titleA: "Governa gli",
    titleHi: "agenti AI",
    titleB: "della tua organizzazione.",
    subtitle:
      "Un solo posto per sapere quali agenti AI usate, quanto sono rischiosi, quali policy li riguardano e cosa è stato deciso. Con una traccia di audit pronta da esportare per chi la deve verificare.",
    ctaPrimary: "Accedi al Control Plane",
    ctaDemo: "PROVA AMBIENTE DEMO",
    ctaSecondary: "Come funziona",
    heroNote: "Accesso su invito: gli account li crea l'amministratore della tua organizzazione.",
    demoNote: "Ambiente dimostrativo separato, con dati fittizi: esplora GOVERN.AI a pieno regime senza toccare l'ambiente reale.",
    mock: {
      tag: "Esempio illustrativo",
      registry: "Registro agenti",
      agents: [
        ["Assistente clienti", "Medio"],
        ["Verifica KYC", "Alto"],
        ["Rilevamento frodi", "Critico"],
      ],
      score: "Score euristico",
      scoreNote: "non è una certificazione",
      conflicts: "conflitti di policy da risolvere",
      export: "Export audit",
    },
    problemEyebrow: "Il problema",
    problemTitle: "Gli agenti AI arrivano prima della loro governance.",
    problemText:
      "Spesso nessuno sa con certezza quanti agenti sono in uso, chi ne risponde, a quali dati accedono e quali regole devono rispettare. Quando arriva una verifica (EU AI Act, GDPR, DORA, SOX) le informazioni sono sparse tra fogli di calcolo, email e ticket.",
    solutionEyebrow: "La risposta",
    solutionTitle: "Un control plane unico, documentato e verificabile.",
    solutionText:
      "GOVERN.AI raccoglie inventario degli agenti, classificazione del rischio, policy collegate alle normative, stato di avanzamento dichiarato e la traccia delle decisioni. Tutto consultabile per ruolo ed esportabile in PDF e CSV.",
    featuresEyebrow: "Funzionalità",
    featuresTitle: "Quello che serve per governare, senza promesse in più.",
    features: [
      { icon: Bot, title: "Registro agenti AI", text: "Anagrafica di ogni agente: owner, modello, classificazione dei dati, azioni consentite e domini vietati." },
      { icon: ShieldAlert, title: "Classificazione del rischio", text: "Livello basso, medio, alto o critico assegnato da chi conosce l'agente: la base per mappare gli obblighi dell'EU AI Act." },
      { icon: FileText, title: "Policy e conflitti", text: "Policy per normativa e un'analisi che segnala conflitti, lacune, sovrapposizioni e ridondanze. Ogni risoluzione richiede una nota motivata." },
      { icon: Gauge, title: "Score euristico, spiegato", text: "Indicatore 0–100 deterministico, calcolato dai dati inseriti con pesi fissi. Mostra fattori positivi, negativi e azioni suggerite. Non è una certificazione." },
      { icon: ClipboardCheck, title: "Wizard SOX 404", text: "20 controlli modello in 5 domini, con stato ed evidenze per controllo, Audit Readiness Score e report PDF." },
      { icon: Activity, title: "Audit esportabile", text: "Accessi, modifiche, decisioni e risoluzioni registrati dalla piattaforma, con filtri ed export CSV e PDF." },
      { icon: MessageSquare, title: "ARIA, assistente normativo", text: "Risponde su EU AI Act, GDPR, DORA, NIS2 e SOX usando un LLM configurabile (OpenAI o Apertus). Non sostituisce un parere legale." },
    ],
    frameworksLabel: "Normative nel catalogo di tracciamento",
    frameworksNote: "Catalogo interno per l'autovalutazione: non sono integrazioni con enti o sistemi esterni.",
    howEyebrow: "Come funziona",
    howTitle: "Tre passi, dall'inventario alla verifica.",
    steps: [
      { icon: ListChecks, title: "Censisci", text: "Registra gli agenti AI in uso, con owner e dati trattati, e assegna a ciascuno un livello di rischio." },
      { icon: Scale, title: "Regola", text: "Definisci le policy per normativa, risolvi i conflitti segnalati e aggiorna l'autovalutazione di ogni standard." },
      { icon: Eye, title: "Dimostra", text: "Consulta lo score con la sua spiegazione, completa i controlli SOX ed esporta audit trail e report per gli auditor." },
    ],
    rolesEyebrow: "Ruoli e controllo accessi",
    rolesTitle: "Ognuno vede e fa solo ciò che gli compete.",
    roles: [
      { name: "Admin", text: "Gestisce utenti e impostazioni AI, può creare, modificare ed eliminare." },
      { name: "DPO", text: "Crea e modifica agenti e policy, risolve i conflitti, aggiorna l'autovalutazione, esporta." },
      { name: "Auditor", text: "Consulta tutto, registra le evidenze dei controlli SOX ed esporta i report." },
      { name: "Viewer", text: "Consultazione in sola lettura." },
    ],
    accessPoints: [
      { icon: KeyRound, text: "Accesso su invito: gli account li crea un amministratore, non esiste registrazione libera." },
      { icon: Lock, text: "Sessione in cookie httpOnly, limiti ai tentativi di login, permessi verificati dal server su ogni richiesta." },
      { icon: Activity, text: "Accessi riusciti e falliti finiscono nell'audit trail." },
    ],
    forEyebrow: "Per chi è",
    forTitle: "Per le organizzazioni che adottano agenti AI e devono governarli.",
    personas: [
      { title: "DPO e privacy", text: "Quali agenti trattano dati personali, con quali regole e quali decisioni sono state prese." },
      { title: "CISO e sicurezza", text: "Inventario e livello di rischio di ogni agente, domini vietati e azioni consentite." },
      { title: "Compliance e internal audit", text: "Stato per normativa, controlli SOX ed evidenze esportabili." },
      { title: "Team IT e AI", text: "Un registro condiviso per portare nuovi agenti in produzione in modo ordinato." },
    ],
    sectors: ["Banca e finanza", "Assicurazioni", "Sanità", "Pubblica amministrazione", "Energia e utility", "Telecomunicazioni"],
    limitsTitle: "Da sapere",
    limits: [
      "Lo score è un indicatore euristico basato su dati autodichiarati, non una certificazione né una valutazione legale.",
      "Le policy sono documentali: GOVERN.AI non intercetta né blocca le chiamate degli agenti.",
      "Nessuna integrazione con sistemi esterni (IAM, SIEM, ticketing) in questa versione.",
    ],
    ctaTitle: "Pronto a mettere ordine nei tuoi agenti AI?",
    ctaText: "Se hai già un account, accedi. Se vuoi GOVERN.AI per la tua organizzazione, scrivi ad ANTHERA.",
    ctaPrimary2: "Accedi",
    ctaSecondary2: "Contatta ANTHERA",
  },
  en: {
    nav: [
      { href: "#funzionalita", label: "Features" },
      { href: "#come-funziona", label: "How it works" },
      { href: "#ruoli", label: "Roles" },
      { href: "#per-chi", label: "Who it's for" },
    ],
    signIn: "Sign in",
    eyebrow: "Sovereign Control Plane · by ANTHERA",
    titleA: "Govern the",
    titleHi: "AI agents",
    titleB: "of your organisation.",
    subtitle:
      "One place to know which AI agents you use, how risky they are, which policies apply and what was decided. With an audit trail ready to export for whoever has to review it.",
    ctaPrimary: "Sign in to the Control Plane",
    ctaDemo: "TRY THE DEMO ENVIRONMENT",
    ctaSecondary: "How it works",
    heroNote: "Access by invitation: accounts are created by your organisation's administrator.",
    demoNote: "A separate demo environment with fictitious data: explore GOVERN.AI at full regime without touching the real environment.",
    mock: {
      tag: "Illustrative example",
      registry: "Agent registry",
      agents: [
        ["Customer assistant", "Medium"],
        ["KYC verification", "High"],
        ["Fraud detection", "Critical"],
      ],
      score: "Heuristic score",
      scoreNote: "not a certification",
      conflicts: "policy conflicts to resolve",
      export: "Audit export",
    },
    problemEyebrow: "The problem",
    problemTitle: "AI agents arrive before their governance does.",
    problemText:
      "Often nobody knows for sure how many agents are in use, who owns them, which data they touch and which rules apply. When a review comes (EU AI Act, GDPR, DORA, SOX) the information is spread across spreadsheets, emails and tickets.",
    solutionEyebrow: "The answer",
    solutionTitle: "A single control plane, documented and reviewable.",
    solutionText:
      "GOVERN.AI brings together the agent inventory, risk classification, policies mapped to regulations, declared progress and the trail of decisions. Everything viewable by role and exportable as PDF and CSV.",
    featuresEyebrow: "Features",
    featuresTitle: "What governance needs, without extra promises.",
    features: [
      { icon: Bot, title: "AI agent registry", text: "A record for every agent: owner, model, data classification, allowed actions and restricted domains." },
      { icon: ShieldAlert, title: "Risk classification", text: "Low, medium, high or critical, set by whoever knows the agent: the basis for mapping EU AI Act obligations." },
      { icon: FileText, title: "Policies and conflicts", text: "Policies per regulation and an analysis that flags conflicts, gaps, overlaps and redundancies. Every resolution needs a written note." },
      { icon: Gauge, title: "Heuristic score, explained", text: "A deterministic 0–100 indicator computed from the recorded data with fixed weights. Shows positive and negative drivers and suggested actions. Not a certification." },
      { icon: ClipboardCheck, title: "SOX 404 wizard", text: "20 template controls in 5 domains, with status and evidence per control, Audit Readiness Score and PDF report." },
      { icon: Activity, title: "Exportable audit trail", text: "Sign-ins, changes, decisions and resolutions recorded by the platform, with filters and CSV/PDF export." },
      { icon: MessageSquare, title: "ARIA, regulatory assistant", text: "Answers on EU AI Act, GDPR, DORA, NIS2 and SOX using a configurable LLM (OpenAI or Apertus). Not a substitute for legal advice." },
    ],
    frameworksLabel: "Frameworks in the tracking catalogue",
    frameworksNote: "An internal catalogue for self-assessment: not integrations with external bodies or systems.",
    howEyebrow: "How it works",
    howTitle: "Three steps, from inventory to review.",
    steps: [
      { icon: ListChecks, title: "Inventory", text: "Register the AI agents in use, with owner and data handled, and give each one a risk level." },
      { icon: Scale, title: "Govern", text: "Define policies per regulation, resolve the flagged conflicts and update the self-assessment of each framework." },
      { icon: Eye, title: "Demonstrate", text: "Read the score and its explanation, complete the SOX controls and export the audit trail and reports for auditors." },
    ],
    rolesEyebrow: "Roles and access control",
    rolesTitle: "Everyone sees and does only what is theirs to do.",
    roles: [
      { name: "Admin", text: "Manages users and AI settings, can create, edit and delete." },
      { name: "DPO", text: "Creates and edits agents and policies, resolves conflicts, updates the self-assessment, exports." },
      { name: "Auditor", text: "Reads everything, records SOX control evidence and exports reports." },
      { name: "Viewer", text: "Read-only access." },
    ],
    accessPoints: [
      { icon: KeyRound, text: "Access by invitation: accounts are created by an administrator, there is no self sign-up." },
      { icon: Lock, text: "httpOnly session cookie, limits on sign-in attempts, permissions checked by the server on every request." },
      { icon: Activity, text: "Successful and failed sign-ins are recorded in the audit trail." },
    ],
    forEyebrow: "Who it's for",
    forTitle: "For organisations that adopt AI agents and have to govern them.",
    personas: [
      { title: "DPO and privacy", text: "Which agents handle personal data, under which rules, and what was decided." },
      { title: "CISO and security", text: "Inventory and risk level of every agent, restricted domains and allowed actions." },
      { title: "Compliance and internal audit", text: "Status per framework, SOX controls and exportable evidence." },
      { title: "IT and AI teams", text: "A shared registry to bring new agents into production in an orderly way." },
    ],
    sectors: ["Banking and finance", "Insurance", "Healthcare", "Public administration", "Energy and utilities", "Telecommunications"],
    limitsTitle: "Good to know",
    limits: [
      "The score is a heuristic indicator based on self-declared data, not a certification or a legal assessment.",
      "Policies are documentary: GOVERN.AI does not intercept or block agent calls.",
      "No integrations with external systems (IAM, SIEM, ticketing) in this version.",
    ],
    ctaTitle: "Ready to bring order to your AI agents?",
    ctaText: "If you already have an account, sign in. If you want GOVERN.AI for your organisation, get in touch with ANTHERA.",
    ctaPrimary2: "Sign in",
    ctaSecondary2: "Contact ANTHERA",
  },
};

const FRAMEWORKS = ["EU AI Act", "GDPR", "ISO 27001", "ISO 42001", "DORA", "NIS2", "SOX", "D.Lgs. 262/2005"];

const RISK_STYLES = [
  "bg-sky-500/10 text-sky-300 border-sky-500/30",
  "bg-amber-500/10 text-amber-300 border-amber-500/30",
  "bg-red-500/10 text-red-300 border-red-500/30",
];

function Eyebrow({ children }) {
  return (
    <p className="font-mono-brand text-[11px] uppercase tracking-[0.3em] text-[#6FC3F6] mb-4">{children}</p>
  );
}

function HeroMockup({ m }) {
  // Static, clearly labelled product mockup (no real data).
  const score = 62;
  const r = 34;
  const c = 2 * Math.PI * r;
  return (
    <div className="relative" aria-hidden="true" data-testid="hero-mockup">
      <div className="absolute -inset-6 anthera-glow" />
      <div className="relative anthera-card p-5 sm:p-6">
        <div className="flex items-center justify-between mb-5">
          <div className="flex items-center gap-2">
            <Logo variant="icon" size={22} />
            <span className="font-display text-sm font-semibold text-white">{m.registry}</span>
          </div>
          <span className="font-mono-brand text-[10px] uppercase tracking-[0.2em] text-slate-400 border border-white/10 rounded-md px-2 py-1">{m.tag}</span>
        </div>
        <ul className="space-y-2.5 mb-5">
          {m.agents.map(([name, risk], i) => (
            <li key={name} className="flex items-center justify-between gap-3 rounded-xl bg-white/[0.03] border border-white/[0.06] px-3.5 py-2.5">
              <span className="flex items-center gap-2.5 min-w-0">
                <Bot className="w-4 h-4 text-[#6FC3F6] shrink-0" />
                <span className="text-sm text-slate-200 truncate">{name}</span>
              </span>
              <span className={`text-[11px] font-medium border rounded-md px-2 py-0.5 shrink-0 ${RISK_STYLES[i]}`}>{risk}</span>
            </li>
          ))}
        </ul>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div className="rounded-xl bg-white/[0.03] border border-white/[0.06] p-4 flex items-center gap-4">
            <svg width="84" height="84" viewBox="0 0 84 84" className="shrink-0">
              <defs>
                <linearGradient id="mockScore" x1="0" y1="0" x2="1" y2="1">
                  <stop offset="0" stopColor="#6FC3F6" /><stop offset="1" stopColor="#6366F1" />
                </linearGradient>
              </defs>
              <circle cx="42" cy="42" r={r} fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="8" />
              <circle cx="42" cy="42" r={r} fill="none" stroke="url(#mockScore)" strokeWidth="8" strokeLinecap="round"
                strokeDasharray={`${(score / 100) * c} ${c}`} transform="rotate(-90 42 42)" />
              <text x="42" y="47" textAnchor="middle" className="font-display" fontSize="20" fontWeight="700" fill="#F2F5F9">{score}</text>
            </svg>
            <div>
              <p className="text-sm text-white font-medium">{m.score}</p>
              <p className="text-xs text-slate-400 mt-0.5">{m.scoreNote}</p>
            </div>
          </div>
          <div className="rounded-xl bg-white/[0.03] border border-white/[0.06] p-4 flex flex-col justify-between gap-3">
            <p className="text-sm text-slate-300"><span className="font-display text-2xl font-bold text-white mr-1.5">3</span>{m.conflicts}</p>
            <p className="inline-flex items-center gap-2 text-xs text-[#6FC3F6]"><Activity className="w-3.5 h-3.5" /> {m.export} · CSV · PDF</p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function LandingPage() {
  const { lang } = useLanguage();
  const t = COPY[lang] || COPY.en;

  return (
    <div className="min-h-screen bg-[#070A16] text-slate-100" data-testid="landing-page">
      <a href="#contenuto" className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-[60] focus:bg-white focus:text-[#070A16] focus:px-4 focus:py-2 focus:rounded-lg">
        {lang === "it" ? "Vai al contenuto" : "Skip to content"}
      </a>

      <SiteHeader
        links={t.nav}
        cta={
          <Link to="/login" className="btn-anthera px-5 py-2.5 rounded-lg font-display font-semibold text-sm inline-flex items-center gap-2" data-testid="header-signin">
            {t.signIn} <ArrowRight className="w-4 h-4" aria-hidden="true" />
          </Link>
        }
      />

      <main id="contenuto">
        {/* ── HERO ── */}
        <section className="relative overflow-hidden bg-anthera pt-32 md:pt-40 pb-20 md:pb-28" data-testid="hero-section">
          <div className="absolute inset-0 anthera-glow pointer-events-none" aria-hidden="true" />
          <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid lg:grid-cols-[1.1fr_0.9fr] gap-14 lg:gap-16 items-center">
            <div>
              <Eyebrow>{t.eyebrow}</Eyebrow>
              <h1 className="font-display font-bold text-4xl sm:text-5xl lg:text-6xl leading-[1.08] tracking-tight text-white mb-6">
                {t.titleA} <span className="gradient-text-anthera">{t.titleHi}</span> {t.titleB}
              </h1>
              <p className="text-base sm:text-lg text-slate-300 leading-relaxed max-w-xl mb-9">{t.subtitle}</p>
              <div className="flex flex-col sm:flex-row gap-3">
                <Link to="/login" className="btn-anthera px-7 py-3.5 rounded-lg font-display font-semibold text-sm inline-flex items-center justify-center gap-2" data-testid="hero-cta-btn">
                  {t.ctaPrimary} <ArrowRight className="w-4 h-4" aria-hidden="true" />
                </Link>
                <a href={DEMO_URL} target="_blank" rel="noopener noreferrer" className="px-7 py-3.5 rounded-lg font-display font-semibold text-sm inline-flex items-center justify-center gap-2 border border-[#6FC3F6]/60 bg-[#6FC3F6]/10 text-[#BFE3FF] hover:bg-[#6FC3F6]/20 transition-colors" data-testid="hero-demo-btn">
                  <Eye className="w-4 h-4" aria-hidden="true" /> {t.ctaDemo}
                </a>
                <a href="#come-funziona" className="px-7 py-3.5 rounded-lg font-display font-semibold text-sm inline-flex items-center justify-center border border-[#3B82F6]/40 text-[#9CCBFF] hover:bg-[#3B82F6]/10 transition-colors" data-testid="hero-secondary-btn">
                  {t.ctaSecondary}
                </a>
              </div>
              <p className="flex items-start gap-2 text-sm text-slate-400 mt-6">
                <KeyRound className="w-4 h-4 mt-0.5 text-[#6FC3F6] shrink-0" aria-hidden="true" /> {t.heroNote}
              </p>
              <p className="flex items-start gap-2 text-sm text-slate-400 mt-2">
                <Info className="w-4 h-4 mt-0.5 text-[#6FC3F6] shrink-0" aria-hidden="true" /> {t.demoNote}
              </p>
            </div>
            <HeroMockup m={t.mock} />
          </div>
        </section>

        {/* ── PROBLEM / SOLUTION ── */}
        <section className="py-20 md:py-28 bg-[#0A0F1F]" aria-labelledby="problem-title">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid md:grid-cols-2 gap-6">
            <div className="anthera-card p-7 sm:p-9">
              <Eyebrow>{t.problemEyebrow}</Eyebrow>
              <h2 id="problem-title" className="font-display text-2xl sm:text-3xl font-semibold text-white tracking-tight mb-4">{t.problemTitle}</h2>
              <p className="text-slate-300 leading-relaxed">{t.problemText}</p>
            </div>
            <div className="anthera-card p-7 sm:p-9 border-[#3B82F6]/30">
              <Eyebrow>{t.solutionEyebrow}</Eyebrow>
              <h2 className="font-display text-2xl sm:text-3xl font-semibold text-white tracking-tight mb-4">{t.solutionTitle}</h2>
              <p className="text-slate-300 leading-relaxed">{t.solutionText}</p>
            </div>
          </div>
        </section>

        {/* ── FEATURES ── */}
        <section id="funzionalita" className="py-20 md:py-28 scroll-mt-20" aria-labelledby="features-title" data-testid="features-section">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="max-w-2xl mb-12">
              <Eyebrow>{t.featuresEyebrow}</Eyebrow>
              <h2 id="features-title" className="font-display text-3xl sm:text-4xl font-semibold text-white tracking-tight">{t.featuresTitle}</h2>
            </div>
            <ul className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
              {t.features.map(({ icon: Icon, title, text }) => (
                <li key={title} className="anthera-card anthera-card-hover p-6 sm:p-7">
                  <div className="w-11 h-11 rounded-xl flex items-center justify-center mb-5 bg-[#3B82F6]/10 border border-[#3B82F6]/25">
                    <Icon className="w-5 h-5 text-[#6FC3F6]" aria-hidden="true" />
                  </div>
                  <h3 className="font-display text-lg font-semibold text-white mb-2">{title}</h3>
                  <p className="text-sm text-slate-300 leading-relaxed">{text}</p>
                </li>
              ))}
            </ul>
            <div className="mt-10 anthera-card p-6">
              <p className="font-mono-brand text-[11px] uppercase tracking-[0.25em] text-slate-400 mb-4">{t.frameworksLabel}</p>
              <ul className="flex flex-wrap gap-2.5">
                {FRAMEWORKS.map(f => (
                  <li key={f} className="font-mono-brand text-xs px-3 py-1.5 rounded-md bg-[#3B82F6]/10 text-[#9CCBFF] border border-[#3B82F6]/20">{f}</li>
                ))}
              </ul>
              <p className="flex items-start gap-2 text-xs text-slate-400 mt-4">
                <Info className="w-3.5 h-3.5 mt-0.5 shrink-0" aria-hidden="true" /> {t.frameworksNote}
              </p>
            </div>
          </div>
        </section>

        {/* ── HOW IT WORKS ── */}
        <section id="come-funziona" className="py-20 md:py-28 bg-[#0A0F1F] scroll-mt-20" aria-labelledby="how-title" data-testid="how-section">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="max-w-2xl mb-12">
              <Eyebrow>{t.howEyebrow}</Eyebrow>
              <h2 id="how-title" className="font-display text-3xl sm:text-4xl font-semibold text-white tracking-tight">{t.howTitle}</h2>
            </div>
            <ol className="grid md:grid-cols-3 gap-5">
              {t.steps.map(({ icon: Icon, title, text }, i) => (
                <li key={title} className="anthera-card p-7">
                  <div className="flex items-center justify-between mb-6">
                    <span className="font-display text-4xl font-bold gradient-text-anthera" aria-hidden="true">0{i + 1}</span>
                    <Icon className="w-6 h-6 text-[#6FC3F6]" aria-hidden="true" />
                  </div>
                  <h3 className="font-display text-xl font-semibold text-white mb-2">
                    <span className="sr-only">{i + 1}. </span>{title}
                  </h3>
                  <p className="text-sm text-slate-300 leading-relaxed">{text}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        {/* ── ROLES & ACCESS ── */}
        <section id="ruoli" className="py-20 md:py-28 scroll-mt-20" aria-labelledby="roles-title" data-testid="roles-section">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid lg:grid-cols-[1fr_1.1fr] gap-12 items-start">
            <div>
              <Eyebrow>{t.rolesEyebrow}</Eyebrow>
              <h2 id="roles-title" className="font-display text-3xl sm:text-4xl font-semibold text-white tracking-tight mb-8">{t.rolesTitle}</h2>
              <ul className="space-y-4">
                {t.accessPoints.map(({ icon: Icon, text }) => (
                  <li key={text} className="flex items-start gap-3 text-slate-300">
                    <span className="w-9 h-9 rounded-lg bg-[#3B82F6]/10 border border-[#3B82F6]/25 flex items-center justify-center shrink-0">
                      <Icon className="w-4 h-4 text-[#6FC3F6]" aria-hidden="true" />
                    </span>
                    <span className="text-sm leading-relaxed pt-2">{text}</span>
                  </li>
                ))}
              </ul>
            </div>
            <ul className="grid sm:grid-cols-2 gap-4">
              {t.roles.map(({ name, text }) => (
                <li key={name} className="anthera-card p-6">
                  <p className="flex items-center gap-2 mb-2">
                    <Users className="w-4 h-4 text-[#6FC3F6]" aria-hidden="true" />
                    <span className="font-display text-lg font-semibold text-white">{name}</span>
                  </p>
                  <p className="text-sm text-slate-300 leading-relaxed">{text}</p>
                </li>
              ))}
            </ul>
          </div>
        </section>

        {/* ── WHO IT'S FOR ── */}
        <section id="per-chi" className="py-20 md:py-28 bg-[#0A0F1F] scroll-mt-20" aria-labelledby="for-title" data-testid="for-section">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="max-w-3xl mb-12">
              <Eyebrow>{t.forEyebrow}</Eyebrow>
              <h2 id="for-title" className="font-display text-3xl sm:text-4xl font-semibold text-white tracking-tight">{t.forTitle}</h2>
            </div>
            <ul className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5 mb-10">
              {t.personas.map(({ title, text }) => (
                <li key={title} className="anthera-card p-6">
                  <h3 className="font-display text-base font-semibold text-white mb-2">{title}</h3>
                  <p className="text-sm text-slate-300 leading-relaxed">{text}</p>
                </li>
              ))}
            </ul>
            <ul className="flex flex-wrap gap-2.5 mb-12" aria-label={lang === "it" ? "Settori" : "Sectors"}>
              {t.sectors.map(s => (
                <li key={s} className="text-sm px-4 py-2 rounded-full border border-white/10 text-slate-300 bg-white/[0.02]">{s}</li>
              ))}
            </ul>
            <div className="anthera-card p-6 sm:p-7 border-amber-500/20" data-testid="limits-box">
              <h3 className="font-display text-base font-semibold text-white mb-3 flex items-center gap-2">
                <Info className="w-4 h-4 text-amber-300" aria-hidden="true" /> {t.limitsTitle}
              </h3>
              <ul className="space-y-2 text-sm text-slate-300 list-disc pl-5">
                {t.limits.map(l => <li key={l}>{l}</li>)}
              </ul>
            </div>
          </div>
        </section>

        {/* ── FINAL CTA ── */}
        <section className="relative overflow-hidden py-20 md:py-28" aria-labelledby="cta-title">
          <div className="absolute inset-0 anthera-glow pointer-events-none" aria-hidden="true" />
          <div className="relative max-w-3xl mx-auto px-4 sm:px-6 text-center">
            <div className="flex justify-center mb-8"><Logo variant="icon" size={72} /></div>
            <h2 id="cta-title" className="font-display text-3xl sm:text-4xl font-semibold text-white tracking-tight mb-4">{t.ctaTitle}</h2>
            <p className="text-slate-300 leading-relaxed mb-9">{t.ctaText}</p>
            <div className="flex flex-col sm:flex-row gap-3 justify-center">
              <Link to="/login" className="btn-anthera px-8 py-3.5 rounded-lg font-display font-semibold text-sm inline-flex items-center justify-center gap-2" data-testid="cta-signin">
                {t.ctaPrimary2} <ArrowRight className="w-4 h-4" aria-hidden="true" />
              </Link>
              <a href={ANTHERA_CONTACT} target="_blank" rel="noopener noreferrer" className="px-8 py-3.5 rounded-lg font-display font-semibold text-sm inline-flex items-center justify-center border border-[#3B82F6]/40 text-[#9CCBFF] hover:bg-[#3B82F6]/10 transition-colors">
                {t.ctaSecondary2}
              </a>
            </div>
          </div>
        </section>
      </main>

      <SiteFooter />
    </div>
  );
}
