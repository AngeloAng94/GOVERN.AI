import React, { useCallback, useEffect, useState } from "react";
import axios from "axios";
import { KeyRound, Loader2, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { toast } from "sonner";
import { useLanguage } from "@/contexts/LanguageContext";
import { API } from "@/lib/api";

/**
 * Agent event ingestion: state, keys and ledger check (administrators only).
 * Keys are identified by their public id; the secret is returned once by
 * POST /api/ingest/keys and is never shown here.
 */
export default function AgentIngestionSection() {
  const { lang } = useLanguage();
  const tr = (it, en) => (lang === "it" ? it : en);
  const [data, setData] = useState(null); // { enabled, keys } | { error: true }
  const [busy, setBusy] = useState("");
  const [ledger, setLedger] = useState(null);

  const load = useCallback(async () => {
    try {
      const [status, keys] = await Promise.all([axios.get(`${API}/ingest/status`), axios.get(`${API}/ingest/keys`)]);
      setData({ enabled: status.data.enabled, keys: keys.data });
    } catch {
      setData({ error: true });
    }
  }, []);
  useEffect(() => { load(); }, [load]);

  const revoke = async (key) => {
    if (!window.confirm(tr(`Revocare la chiave ${key.id} di "${key.agent_name}"? L'effetto è immediato e non si può annullare.`,
                           `Revoke key ${key.id} of "${key.agent_name}"? It takes effect immediately and cannot be undone.`))) return;
    setBusy(key.id);
    try {
      await axios.delete(`${API}/ingest/keys/${key.id}`);
      await load();
      toast.success(tr("Chiave revocata", "Key revoked"));
    } catch {
      toast.error(tr("Revoca non riuscita: la chiave è ancora attiva", "Revocation failed: the key is still active"));
    } finally {
      setBusy("");
    }
  };

  const verify = async () => {
    setBusy("verify");
    try {
      setLedger((await axios.get(`${API}/agent-events/verify`)).data);
    } catch {
      setLedger({ error: true });
    } finally {
      setBusy("");
    }
  };

  const date = (iso) => (iso ? new Date(iso).toLocaleString(lang === "it" ? "it-IT" : "en-GB") : "—");

  return (
    <section className="bg-slate-900/40 border border-slate-800 rounded-lg p-6 mt-6" data-testid="ingestion-section">
      <div className="flex items-start justify-between gap-4 mb-4">
        <div>
          <h2 className="text-base font-semibold text-white">{tr("Eventi dagli agenti", "Agent events")}</h2>
          <p className="text-xs text-slate-400 mt-1 leading-relaxed">
            {tr("Predisposizione: un agente può inviare eventi via API con una chiave propria. Non esistono connettori pronti e gli eventi non modificano gli score.",
                "Groundwork: an agent can send events through the API with its own key. There are no ready-made connectors and events do not change the scores.")}
          </p>
        </div>
        {data && !data.error && (
          <Badge className={`shrink-0 border ${data.enabled ? "bg-emerald-950/40 text-emerald-300 border-emerald-800/60" : "bg-slate-800/50 text-slate-300 border-slate-700"}`} data-testid="ingestion-status">
            {data.enabled ? tr("Attiva", "On") : tr("Non attiva", "Off")}
          </Badge>
        )}
      </div>

      {!data && <Loader2 className="w-5 h-5 animate-spin text-slate-500" />}
      {data?.error && <p role="alert" className="text-xs text-red-300">{tr("Stato non disponibile. Ricarica la pagina.", "Status unavailable. Reload the page.")}</p>}

      {data && !data.error && (
        <>
          {!data.enabled && (
            <p className="text-xs text-slate-400 mb-4" data-testid="ingestion-off-note">
              {tr("Su questa istanza la ricezione è spenta: nessun evento viene accettato. La attiva chi gestisce il server.",
                  "Ingestion is switched off on this instance: no event is accepted. Whoever runs the server can enable it.")}
            </p>
          )}
          {data.keys.length === 0 ? (
            <p className="text-xs text-slate-400">{tr("Nessuna chiave creata.", "No keys created.")}</p>
          ) : (
            <ul className="space-y-2" data-testid="ingestion-keys">
              {data.keys.map(k => (
                <li key={k.id} className="flex flex-wrap items-center justify-between gap-3 border border-slate-800 rounded-md p-3">
                  <div className="min-w-0">
                    <p className="text-sm text-slate-200 truncate"><KeyRound className="inline w-3.5 h-3.5 mr-1.5 text-slate-500" />{k.agent_name} · {k.name}</p>
                    <p className="text-[11px] text-slate-400 font-mono mt-1">
                      {k.id} · {tr("creata", "created")} {date(k.created_at)} · {tr("ultimo uso", "last used")} {date(k.last_used_at)}
                    </p>
                  </div>
                  {k.revoked_at
                    ? <span className="text-xs text-slate-400">{tr("Revocata", "Revoked")} {date(k.revoked_at)}</span>
                    : <Button variant="outline" size="sm" disabled={busy === k.id} onClick={() => revoke(k)}
                        className="bg-transparent border-red-900/60 text-red-300 hover:bg-red-950/40 hover:text-red-200" data-testid={`revoke-${k.id}`}>
                        {tr("Revoca", "Revoke")}
                      </Button>}
                </li>
              ))}
            </ul>
          )}
          {data.enabled && (
            <div className="flex flex-wrap items-center gap-3 mt-4 pt-4 border-t border-slate-800">
              <Button variant="outline" size="sm" onClick={verify} disabled={busy === "verify"}
                className="bg-transparent border-slate-700 text-slate-200 hover:bg-slate-800 hover:text-white" data-testid="verify-ledger">
                <ShieldCheck className="w-3.5 h-3.5 mr-1.5" /> {tr("Verifica integrità del registro", "Check ledger integrity")}
              </Button>
              {ledger && (
                <span role="status" className={`text-xs ${ledger.valid ? "text-emerald-300" : "text-red-300"}`} data-testid="ledger-result">
                  {ledger.error ? tr("Verifica non riuscita. Riprova.", "Check failed. Try again.")
                    : ledger.valid ? tr(`Catena integra: ${ledger.checked} eventi verificati`, `Chain intact: ${ledger.checked} events checked`)
                    : tr(`Catena interrotta all'evento ${ledger.broken_at}`, `Chain broken at event ${ledger.broken_at}`)}
                </span>
              )}
            </div>
          )}
        </>
      )}
    </section>
  );
}
