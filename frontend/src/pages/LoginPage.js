import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "@/contexts/AuthContext";
import { useLanguage } from "@/contexts/LanguageContext";
import { Loader2, AlertCircle, ArrowLeft } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import Logo from "@/components/Logo";
import SiteHeader from "@/components/site/SiteHeader";

export default function LoginPage() {
  const { login } = useAuth();
  const { lang } = useLanguage();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(username, password);
      navigate("/dashboard");
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === "string" ? detail : (lang === "it" ? "Credenziali non valide" : "Invalid credentials"));
    } finally {
      setLoading(false);
    }
  };

  const it = lang === "it";

  return (
    <div className="min-h-screen bg-anthera flex flex-col" data-testid="login-page">
      <SiteHeader
        cta={
          <Link to="/" className="px-4 py-2 rounded-lg text-sm font-medium border border-white/10 text-slate-300 hover:text-white hover:bg-white/[0.06] inline-flex items-center gap-1.5">
            <ArrowLeft className="w-4 h-4" aria-hidden="true" /> {it ? "Torna al sito" : "Back to site"}
          </Link>
        }
      />

      <main className="relative flex-1 flex items-center justify-center px-4 pt-28 pb-16">
        <div className="absolute inset-0 anthera-glow pointer-events-none" aria-hidden="true" />

        <div className="relative w-full max-w-md">
          <div className="anthera-card p-8 sm:p-10" data-testid="login-card">
            <div className="flex justify-center mb-6">
              <Logo variant="icon" size={64} />
            </div>

            <p className="font-mono-brand text-[11px] text-center text-[#6FC3F6] uppercase tracking-[0.3em] mb-2">
              {it ? "Accesso al Control Plane" : "Control Plane Access"}
            </p>
            <h1 className="font-display text-2xl font-semibold text-center text-white tracking-tight mb-8">
              {it ? "Accedi a GOVERN.AI" : "Sign in to GOVERN.AI"}
            </h1>

            <form onSubmit={handleSubmit} className="space-y-5" noValidate>
              <div className="space-y-2">
                <Label htmlFor="login-username" className="text-slate-300 text-sm">Username</Label>
                <Input
                  id="login-username"
                  className="h-11 bg-[#070A16]/80 border-white/10 text-slate-100 rounded-lg focus-visible:ring-2 focus-visible:ring-[#3B82F6] focus-visible:ring-offset-0"
                  value={username}
                  onChange={e => setUsername(e.target.value)}
                  autoComplete="username"
                  required
                  data-testid="login-username-input"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="login-password" className="text-slate-300 text-sm">Password</Label>
                <Input
                  id="login-password"
                  type="password"
                  className="h-11 bg-[#070A16]/80 border-white/10 text-slate-100 rounded-lg focus-visible:ring-2 focus-visible:ring-[#3B82F6] focus-visible:ring-offset-0"
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  autoComplete="current-password"
                  required
                  data-testid="login-password-input"
                />
              </div>

              {error && (
                <div role="alert" className="flex items-center gap-2 text-red-300 text-sm bg-red-950/40 border border-red-900/60 rounded-lg p-3" data-testid="login-error">
                  <AlertCircle className="w-4 h-4 shrink-0" aria-hidden="true" />
                  {error}
                </div>
              )}

              <button
                type="submit"
                disabled={loading || !username || !password}
                className="btn-anthera w-full h-11 rounded-lg font-display font-semibold text-sm inline-flex items-center justify-center disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none"
                data-testid="login-submit-btn"
              >
                {loading ? <Loader2 className="w-4 h-4 animate-spin" aria-label={it ? "Accesso in corso" : "Signing in"} /> : (it ? "Accedi" : "Sign in")}
              </button>
            </form>

            <p className="text-xs text-slate-400 text-center leading-relaxed mt-7" data-testid="login-invite-note">
              {it
                ? "L'accesso è su invito: gli account vengono creati dall'amministratore della tua organizzazione. Non è prevista la registrazione libera."
                : "Access is by invitation: accounts are created by your organisation's administrator. There is no self sign-up."}
            </p>
          </div>

          <p className="font-mono-brand text-[10px] text-center text-slate-500 tracking-[0.2em] uppercase mt-6">
            GOVERN.AI by ANTHERA Systems &copy; 2026
          </p>
        </div>
      </main>
    </div>
  );
}
