<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="frontend/public/brand/governai-logo.svg">
    <img src="frontend/public/brand/governai-logo-light.svg" alt="GOVERN.AI by ANTHERA" width="420">
  </picture>
</p>

# GOVERN.AI

![CI](https://github.com/AngeloAng94/GOVERN.AI/actions/workflows/ci.yml/badge.svg)
![License](https://img.shields.io/badge/license-MIT-green)

Spazio di lavoro per la governance degli agenti AI in azienda, di ANTHERA Systems.
Versione **MVP 3.1**. Stack: FastAPI + MongoDB (backend), React SPA (frontend).

Serve a DPO, CISO e compliance manager per tenere in un unico posto l'inventario
degli agenti AI, le policy che li riguardano, lo stato di avanzamento sulle
normative e la traccia delle decisioni, ed esportare tutto per gli auditor.

## Cosa fa (e cosa no)

Funzionalità presenti nel codice e coperte dai test:

- **Registro agenti AI**: anagrafica degli agenti con livello di rischio
  (basso/medio/alto/critico), classificazione dei dati, owner, azioni consentite
  e domini vietati. La classificazione del rischio la sceglie l'utente.
- **Registro policy** per normativa, con **rilevamento conflitti**: analisi
  statica delle policy registrate che segnala conflitti di azione, lacune di
  copertura, sovrapposizioni e ridondanze, con guida alla risoluzione e
  risoluzione documentata (note obbligatorie, finisce nell'audit trail).
- **Stato di compliance** su 8 normative (EU AI Act, GDPR, ISO 27001, ISO 42001,
  DORA, NIS2, SOX, D.Lgs. 262/2005): stato e percentuale sono un'**autovalutazione**
  aggiornata a mano da DPO/admin nella pagina Compliance.
- **Compliance score 0–100 con spiegazione** (Intelligence Center): indicatore
  **euristico**, deterministico, calcolato solo dai dati inseriti (rischio,
  copertura policy, esiti audit, conflitti aperti) con pesi fissi. Ogni score
  riporta i fattori positivi/negativi e le azioni suggerite.
- **Wizard SOX 404**: 20 controlli modello in 5 domini, stato ed evidenze per
  controllo, Audit Readiness Score, report JSON/PDF.
- **Audit trail** degli eventi registrati dalla piattaforma (login riusciti e
  falliti, creazione/modifica/cancellazione di agenti e policy, risoluzione
  conflitti, aggiornamenti di compliance e dei controlli SOX, uso di ARIA senza il testo delle domande), con filtri ed
  **export CSV/PDF**.
- **ARIA**, assistente normativo su LLM (OpenAI tramite litellm; opzionale
  "Sovereign mode" con Apertus via Public AI). Funziona solo con una chiave API
  configurata; senza chiave il resto dell'applicazione funziona normalmente.
- **Quattro ruoli** (admin > dpo > auditor > viewer) applicati lato server su
  ogni endpoint e riflessi nell'interfaccia.
- Interfaccia **italiano/inglese**.

Cosa **non** fa, per evitare equivoci:

- **Non è una certificazione** né una valutazione legale: score e percentuali
  sono indicatori interni basati su dati autodichiarati.
- **Nessuna integrazione** con sistemi esterni (IAM, SIEM, ServiceNow, autorità,
  enti di certificazione). Le 8 normative sono un catalogo di riferimento
  interno; il numero di requisiti per normativa è una checklist interna, non un
  conteggio ufficiale degli articoli.
- **Nessun monitoraggio in tempo reale** e nessuna intercettazione delle azioni
  degli agenti: le policy sono documentali, il campo "enforcement" descrive la
  modalità prevista ma la piattaforma non blocca né filtra chiamate.
- **Nessun connettore pronto** per gli eventi degli agenti: esiste solo un'API
  predisposta, spenta di default (vedi "Eventi dagli agenti").
- L'AI serve solo ad ARIA: score, conflitti tra policy e permessi sono calcolati
  da codice deterministico.

### Dati demo

Un'installazione nuova contiene solo il catalogo di riferimento (8 normative in
stato "non valutato" allo 0%, 20 controlli SOX "non iniziati") e nessun utente
demo. Lo scenario dimostrativo (banca fittizia: 14 agenti, 20 policy con
conflitti voluti, 150 eventi di audit, percentuali illustrative) si carica solo
con `SEED_DEMO_DATA=true`; in quel caso l'interfaccia mostra un banner
"DATI DIMOSTRATIVI". Gli account demo si creano solo con `SEED_DEMO_USERS=true`.
In produzione entrambi restano `false`.

## Quick Start (da clone pulito)

### Opzione A — Docker Compose (tutto in locale)

Prerequisiti: Docker 24+ con Docker Compose v2, Git, OpenSSL.

```bash
git clone https://github.com/AngeloAng94/GOVERN.AI.git
```

```bash
cd GOVERN.AI
```

```bash
cp .env.example .env
```

Nel file `.env` imposta almeno:

- `MONGO_ROOT_PASSWORD`: password del MongoDB incluso (solo lettere e cifre),
  per esempio l'output di `openssl rand -hex 24`
- `SECRET_KEY`: almeno 32 caratteri casuali, per esempio `openssl rand -hex 32`
- `ADMIN_PASSWORD`: password del primo amministratore (almeno 10 caratteri)

Per una demo locale puoi anche mettere `SEED_DEMO_DATA=true`, `SEED_DEMO_USERS=true`
e una `DEMO_PASSWORD`.

```bash
docker compose up --build
```

Apri http://localhost:3000 e accedi con utente `admin` (o il valore di
`ADMIN_USERNAME`) e la `ADMIN_PASSWORD` scelta. Dopo il primo avvio puoi togliere
`ADMIN_PASSWORD` dal `.env`: l'utente resta nel database.

Cosa avvia il compose:

| Servizio | Porta | Note |
|----------|-------|------|
| `mongodb` | nessuna esposta | autenticazione sempre attiva, credenziali da `.env` (obbligatorie: senza, il compose si ferma) |
| `backend` | `127.0.0.1:8001` | FastAPI, raggiungibile solo dalla macchina locale |
| `frontend` | `3000` | nginx non-root; serve la SPA e inoltra `/api` al backend sulla stessa origine |

### Opzione B — Avvio manuale (sviluppo)

Prerequisiti: Python 3.11+, Node.js 20 con Yarn 1.x, MongoDB 7+ in ascolto su
`localhost:27017` (per esempio `docker run -d --name governai-mongo -p 127.0.0.1:27017:27017 mongo:7.0`).

**Backend** (terminale 1):

```bash
cd backend
```

```bash
python -m venv .venv && . .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

```bash
cp ../.env.example .env
```

In `backend/.env` imposta `SECRET_KEY` (32+ caratteri) e `ADMIN_PASSWORD`;
`MONGO_URL=mongodb://localhost:27017` e `CORS_ORIGINS=http://localhost:3000`
sono già i valori giusti per lo sviluppo locale.

```bash
uvicorn server:app --reload --port 8001
```

Verifica: http://localhost:8001/api/health deve rispondere `{"status":"ok", ...}`.
La documentazione interattiva delle API è su http://localhost:8001/api/docs
(disattivata con `ENVIRONMENT=production`).

**Frontend** (terminale 2):

```bash
cd frontend
```

```bash
cp .env.example .env
```

```bash
yarn install --frozen-lockfile
```

```bash
yarn start
```

Apri http://localhost:3000 e accedi con l'amministratore.

### Primo utente amministratore

Nessuna credenziale è predefinita. Due modi:

1. **Variabili d'ambiente** (consigliato, funziona anche su Render): imposta
   `ADMIN_PASSWORD` (e se vuoi `ADMIN_USERNAME`, `ADMIN_EMAIL`) e avvia il
   backend. Se l'utente non esiste viene creato; la password non viene mai
   scritta nei log. Poi rimuovi `ADMIN_PASSWORD`.
2. **Script** (con accesso a una shell sul backend):

   ```bash
   cd backend && python create_admin.py --username admin --email admin@example.com
   ```

   La password viene chiesta in modo interattivo; con `--reset` cambia la
   password di un utente esistente.

Gli altri utenti li crea un admin con `POST /api/auth/register` (ruoli `admin`,
`dpo`, `auditor`, `viewer`; password di almeno 10 caratteri).

## Organizzazioni (aziende)

Un'istanza può ospitare più aziende, isolate tra loro: ogni record appartiene a
un'organizzazione e ogni richiesta vede solo quella dell'utente collegato, letta
dal database e non dal browser.

- Aggiornando un'istanza esistente, tutti i dati e gli utenti già presenti
  passano all'organizzazione iniziale (`default`). Nulla viene cancellato.
- L'utente creato da `ADMIN_USERNAME` è l'**amministratore di piattaforma**: può
  elencare e creare aziende, ma non vede i loro dati.
- Gli altri amministratori gestiscono solo gli utenti della propria azienda.

Non c'è ancora una schermata per creare aziende: si usa l'API.

```bash
curl -s -c cookie.txt -H 'Content-Type: application/json' -d '{"username":"admin","password":"<password>"}' https://<host>/api/auth/login
```

```bash
curl -s -b cookie.txt -H 'Content-Type: application/json' -d '{"name":"<azienda>","admin_username":"<utente>","admin_email":"<email>","admin_password":"<password>"}' https://<host>/api/organizations
```

## Eventi dagli agenti (predisposizione)

Un agente può inviare i propri eventi con una chiave API dedicata. È una
**predisposizione**: spenta di default, senza connettori pronti, e gli eventi
non modificano gli score. Contratto completo ed esempi in
[`docs/agent-events-api.md`](docs/agent-events-api.md).

Per attivarla servono `INGESTION_ENABLED=true` e `AUDIT_CHAIN_KEY` (32+
caratteri casuali).

## Variabili d'ambiente

L'elenco completo, con descrizioni, è in [`.env.example`](.env.example). Nessun
segreto ha un valore di default nel codice: se manca qualcosa di obbligatorio il
backend si rifiuta di partire con un messaggio esplicito.

| Variabile | Obbligatoria | Descrizione |
|-----------|--------------|-------------|
| `MONGO_URL` | sì | Connection string MongoDB |
| `DB_NAME` | no (default `governai`) | Nome del database |
| `SECRET_KEY` | sì | Firma dei token di sessione, almeno 32 caratteri (accettato anche il vecchio nome `JWT_SECRET_KEY`) |
| `CORS_ORIGINS` | no | Origini ammesse, separate da virgola; `*` viene rifiutato (accettato anche `ALLOWED_ORIGINS`) |
| `ENVIRONMENT` | no | `production` attiva i controlli più severi e spegne `/api/docs` |
| `COOKIE_SECURE` | no (default `auto`) | Flag `Secure` del cookie di sessione: `auto`, `true`, `false` |
| `JWT_EXPIRATION_HOURS` | no (default 8) | Durata della sessione |
| `ADMIN_USERNAME` / `ADMIN_EMAIL` / `ADMIN_PASSWORD` | no | Creazione del primo amministratore |
| `SEED_DEMO_USERS` | no (default `false`) | Crea `demo-admin`, `demo-dpo`, `demo-auditor`, `demo-viewer` |
| `DEMO_PASSWORD` | solo con `SEED_DEMO_USERS=true` | Password degli account demo (min. 10 caratteri) |
| `SEED_DEMO_DATA` | no (default `false`) | Carica lo scenario demo |
| `LOGIN_RATE_LIMIT` / `LOGIN_USER_RATE_LIMIT` | no | Limiti di login per IP (default `5/minute`) e per username (default `10/15minutes`) |
| `REDIS_URL` | no | Storage condiviso per il rate limiting; senza, in memoria |
| `PORT` / `WEB_CONCURRENCY` | no | Porta e numero di worker dell'immagine Docker (default 8001 e 1) |
| `DEFAULT_ORG_NAME` | no | Nome visualizzato della prima organizzazione |
| `INGESTION_ENABLED` | no (default `false`) | Accetta eventi dagli agenti |
| `AUDIT_CHAIN_KEY` | solo con `INGESTION_ENABLED=true` | Firma il registro degli eventi (32+ caratteri). Se cambia, gli eventi già salvati non sono più verificabili |
| `INGEST_RATE_LIMIT` | no (default `60/minute`) | Richieste per chiave API |
| `OPENAI_API_KEY`, `LLM_MODEL` | no | Provider LLM di ARIA |
| `LLM_SOVEREIGN_ENABLED`, `PUBLICAI_API_KEY` | no | Sovereign mode (Apertus) |
| `REACT_APP_BACKEND_URL` | no (frontend, al build) | URL base delle API; vuoto = stessa origine (`/api`) |

## Sicurezza

- Sessione in **cookie httpOnly** (`SameSite=Lax`, `Secure` in HTTPS); il token
  non è accessibile al JavaScript della pagina. Le API accettano anche
  `Authorization: Bearer` per client non browser.
- Password con bcrypt; minimo 10 caratteri per i nuovi utenti.
- **Rate limiting sul login** per IP e per username (contro brute force anche da
  IP diversi). In memoria per processo; con `REDIS_URL` condiviso tra worker e,
  se Redis non risponde, ripiega sulla memoria. Ogni login fallito finisce
  nell'audit trail.
- CORS solo verso origini esplicite; `*` viene rifiutato all'avvio.
- Header di sicurezza (`X-Frame-Options`, `X-Content-Type-Options`,
  `Referrer-Policy`, `Permissions-Policy`).
- **Isolamento tra aziende**: le route non accedono mai al database direttamente,
  ma tramite `tenancy.py`, che aggiunge l'organizzazione a ogni lettura e scrittura.
- Tutti gli endpoint hanno un limite di frequenza per utente (non per indirizzo,
  che è falsificabile). In memoria per processo, o condiviso con `REDIS_URL`.
- Lo storico chat di ARIA è visibile solo all'utente che l'ha creato. Al provider
  AI vanno solo la domanda e gli ultimi 6 messaggi della conversazione, dopo aver
  oscurato email, telefoni, IBAN, carte, codici fiscali e credenziali. I nomi di
  persona **non** vengono riconosciuti. Nessun dato della piattaforma entra nei
  prompt e il testo delle domande non finisce né nell'audit né nei log.
- **Sovereign senza ripiego nascosto**: in Sovereign Mode le domande non vanno mai
  a OpenAI (USA) se l'amministratore dell'azienda non ha acceso l'interruttore
  apposito nelle Impostazioni. È spento di default, vale solo per quell'azienda, e
  chi lo cambia e quando finisce nell'audit. Da spento, se Sovereign non è
  disponibile ARIA si ferma e lo dice.
- In Performance Mode ARIA usa OpenAI. Ogni risposta indica il modello che l'ha
  generata, ripiego compreso; se nessun provider risponde, l'errore è esplicito.
- Nessuno script di terze parti o di analytics nel frontend.

## Test

Servono le dipendenze di sviluppo e un MongoDB raggiungibile (di default
`mongodb://localhost:27017`, modificabile con `TEST_MONGO_URL`):

```bash
cd backend && pip install -r requirements-dev.txt
```

```bash
pytest
```

`conftest.py` avvia da solo un backend temporaneo su una porta libera, con un
database `governai_test_<casuale>` che viene cancellato alla fine, segreti
casuali e utenti/dati demo. I test coprono autenticazione e cookie di sessione,
permessi dei quattro ruoli, rate limiting, CORS, controlli di configurazione,
CRUD di agenti e policy, audit ed export, compliance, wizard SOX, motore dei
conflitti e motore di scoring. Inoltre: isolamento tra due aziende su ogni
endpoint, ruolo minimo di **ogni** route (un endpoint nuovo non dichiarato fa
fallire i test), aggiornamento di un database esistente, ingestion degli eventi
e, con un finto provider AI locale, cosa ARIA invia all'esterno.

I due test che chiamano davvero un LLM vengono **saltati** se mancano
`OPENAI_API_KEY` / `PUBLICAI_API_KEY`, e il riepilogo lo segnala con un avviso
esplicito.

Per provare un server già avviato (mai uno di produzione: i test scrivono e
cancellano dati) imposta `API_BASE_URL` e `TEST_PASSWORD` (la sua `DEMO_PASSWORD`,
con `SEED_DEMO_USERS=true` e `SEED_DEMO_DATA=true`).

### CI

`.github/workflows/ci.yml` gira su ogni pull request verso `main` e su ogni push
su `main`. Tutti i job sono bloccanti:

| Job | Cosa verifica |
|-----|---------------|
| Backend tests | `pytest` contro MongoDB 7 |
| Security scan | bandit (severità e confidenza medie o superiori), pip-audit sulle dipendenze runtime, nessun file `.env` committato |
| Frontend build | `yarn build` con `CI=true` (anche i warning di lint fanno fallire) |
| Docker compose smoke test | build delle immagini, avvio dello stack, health check attraverso il proxy del frontend |

Secret opzionali del repository: `OPENAI_API_KEY`, `PUBLICAI_API_KEY` (solo per
eseguire i test LLM).

## Deploy su Render (+ MongoDB Atlas)

Il file [`render.yaml`](render.yaml) definisce due servizi:

- `governai-api`: web service Docker (piano free, regione Frankfurt), health
  check su `/api/health`, un worker;
- `governai-web`: static site con rewrite di `/api/*` verso il backend, così il
  browser parla solo con `governai-web.onrender.com` e il cookie di sessione
  resta first-party.

### 1. MongoDB Atlas

1. Crea un cluster **M0** (gratuito), preferibilmente in una regione UE.
2. **Database Access** → aggiungi un utente database con password (ruolo
   "Read and write to any database"). Usa una password di sole lettere e cifre,
   oppure codificala per URL.
3. **Network Access** → aggiungi `0.0.0.0/0` (Render free non ha IP statici).
4. **Connect → Drivers** → copia la connection string e completala con il nome
   del database e `authSource=admin`:

   ```
   mongodb+srv://<utente>:<password>@<cluster>.mongodb.net/governai?retryWrites=true&w=majority&authSource=admin
   ```

   Senza `/governai` e `&authSource=admin` Atlas rifiuta la connessione con
   `bad auth`.

### 2. Blueprint Render

1. Render → **New → Blueprint** → collega il repository e scegli il branch `main`.
2. Render legge `render.yaml` e chiede i valori marcati `sync: false`:
   - `MONGO_URL`: la connection string del passo 1;
   - `ADMIN_EMAIL`, `ADMIN_PASSWORD`: primo amministratore (al primo avvio);
   - `DEMO_PASSWORD`: lasciala vuota (`SEED_DEMO_USERS=false`);
   - `OPENAI_API_KEY`, `PUBLICAI_API_KEY`, `REDIS_URL`: facoltative, vuote se non usate.
3. `SECRET_KEY` la genera Render (`generateValue: true`); gli altri valori sono
   già nel Blueprint: `ENVIRONMENT=production`, `DB_NAME=governai`,
   `CORS_ORIGINS=https://governai-web.onrender.com`, `COOKIE_SECURE=true`,
   `SEED_DEMO_USERS=false`, `SEED_DEMO_DATA=false`, `WEB_CONCURRENCY=1`;
   per il frontend `REACT_APP_BACKEND_URL=https://governai-web.onrender.com`
   (è l'URL del frontend, voluto per il rewrite) e `NODE_VERSION=20`.
4. Avvia il deploy. Se Render assegna ai servizi un hostname diverso (nome già
   occupato), aggiorna in `render.yaml` `CORS_ORIGINS`, `REACT_APP_BACKEND_URL`
   e la destinazione del rewrite.
5. Dopo il primo avvio riuscito, togli `ADMIN_PASSWORD` dalle variabili del
   servizio `governai-api`.

### 3. Verifica

```bash
curl -s https://governai-api.onrender.com/api/health
```

```bash
curl -s https://governai-web.onrender.com/api/health
```

Entrambe devono rispondere `{"status":"ok","database":"connected",...}`: la
prima direttamente dal backend, la seconda attraverso il rewrite del frontend.
Poi apri https://governai-web.onrender.com, accedi come admin e controlla che
non compaia il banner dei dati demo.

Note sul piano free: il backend va in sospensione dopo un periodo di inattività
e la prima richiesta successiva può impiegare decine di secondi; il rate
limiting è in memoria (si azzera a ogni riavvio) a meno di impostare `REDIS_URL`.

## API

Con il backend avviato in sviluppo: http://localhost:8001/api/docs (Swagger).
Gruppi principali:

| Gruppo | Endpoint |
|--------|----------|
| Auth | `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`, `POST /api/auth/register` (admin) |
| Agenti | `GET/POST /api/agents`, `GET/PUT/DELETE /api/agents/{id}` |
| Policy | `GET/POST /api/policies`, `PUT/DELETE /api/policies/{id}` |
| Conflitti | `GET /api/policy-engine/conflicts`, `GET .../{id}/guidance`, `POST .../{id}/resolve`, `GET /api/policy-engine/scan-history` |
| Audit | `GET /api/audit`, `GET /api/audit/export/csv`, `GET /api/audit/export/pdf` |
| Compliance | `GET /api/compliance`, `PUT /api/compliance/{id}`, `GET /api/compliance/export/pdf` |
| Score | `GET /api/score/overview`, `/agents`, `/agents/{id}`, `/standards`, `/history`, `/insights` |
| SOX 404 | `GET /api/sox/controls`, `PATCH /api/sox/controls/{id}`, `GET /api/sox/readiness-score`, `/report`, `/report/pdf` |
| ARIA | `POST /api/chat`, `GET /api/chat/history/{session_id}` |
| Organizzazioni | `GET/POST /api/organizations` (solo amministratore di piattaforma) |
| Eventi agenti | `POST /api/ingest/v1/events` (chiave agente), `GET /api/ingest/status`, `GET/POST /api/ingest/keys`, `DELETE /api/ingest/keys/{id}`, `GET /api/agent-events`, `GET /api/agent-events/verify` |
| Altro | `GET /api/health`, `GET /api/meta`, `GET /api/dashboard/stats`, `GET/POST /api/settings/ai-mode` |

## Ruoli

| Ruolo | Lettura | Crea/modifica | Elimina | Export | Gestione utenti e impostazioni AI |
|-------|---------|---------------|---------|--------|-----------------------------------|
| admin | sì | sì | sì | sì | sì |
| dpo | sì | sì | no | sì | no |
| auditor | sì | no (solo evidenze SOX) | no | sì | no |
| viewer | sì | no | no | no | no |

## Struttura

```
backend/
  server.py            app FastAPI, health, CORS
  config.py            configurazione da variabili d'ambiente e controlli all'avvio
  routes/              endpoint (auth, agents, policies, audit, compliance, score, sox, chat, ...)
  services/            motore di scoring
  seed.py              catalogo di riferimento, primo admin, dati/utenti demo (dietro flag)
  create_admin.py      creazione/reset di un amministratore
  tests/               test API (avviati da conftest.py)
frontend/
  src/                 SPA React (pagine, contesti, traduzioni IT/EN)
  public/brand/        logo GOVERN.AI in SVG (varianti chiara/scura, marchio, favicon)
  nginx.conf           configurazione nginx per docker compose
docker-compose.yml     stack locale completo
brand/                 sorgente e generatori del logo (vedi brand/README.md)
render.yaml            Blueprint Render
.env.example           tutte le variabili, senza valori reali
```

I documenti nella radice (manuali, overview tecnica, materiali per investitori,
report delle iterazioni precedenti) sono materiale storico del progetto: per
installazione, configurazione e deploy fa fede questo README.

## Identità visiva

Logo e landing seguono il linguaggio di [antherasystems.com](https://www.antherasystems.com):
palette navy/blu, Space Grotesk / Inter / JetBrains Mono, gradiente del marchio
ANTHERA. Il logo è un SVG vettoriale generato da `brand/generate_logo.py`;
varianti, regole d'uso e rigenerazione sono in [`brand/README.md`](brand/README.md).
Font e loghi sono serviti dall'applicazione stessa, senza CDN esterni.

## Licenza

[MIT](LICENSE) — Copyright (c) 2026 ANTHERA Systems.
