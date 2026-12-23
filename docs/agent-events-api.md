# Eventi dagli agenti: contratto API (v1)

**Stato: predisposizione.** L'endpoint esiste ed è testato, ma è spento di
default (`INGESTION_ENABLED=false`). Non ci sono connettori o SDK pronti: chi
gestisce un agente deve chiamare l'API dal proprio codice. Gli eventi ricevuti
non modificano score, policy o conflitti.

## 1. Creare una chiave

Serve un amministratore dell'azienda. Ogni chiave appartiene a un solo agente
(massimo 5 attive per agente).

```http
POST /api/ingest/keys
Cookie: governai_session=<sessione admin>
Content-Type: application/json

{"agent_id": "<id agente dal registro>", "name": "produzione"}
```

La risposta `201` contiene `key`: **è l'unica volta in cui compare**. Nel
database resta solo il suo hash SHA-256; interfaccia, audit e log mostrano solo
l'identificativo pubblico (`id`).

- Elenco: `GET /api/ingest/keys`
- Revoca: `DELETE /api/ingest/keys/{id}`, oppure Impostazioni → Eventi dagli
  agenti. Vale dalla richiesta successiva e non si annulla. Eliminare un agente
  ne revoca le chiavi.

## 2. Inviare eventi

```http
POST /api/ingest/v1/events
Authorization: Bearer <chiave agente>
Content-Type: application/json

{
  "events": [
    {
      "event_id": "ord-2026-000123",
      "occurred_at": "2026-12-23T10:15:00+01:00",
      "action": "document.read",
      "outcome": "allowed",
      "actor": "servizio-ordini",
      "resource": "contratti/42",
      "risk_level": "low",
      "details": "Lettura per riepilogo",
      "metadata": {"pagine": 3}
    }
  ]
}
```

Risposta `202`:

```json
{"accepted": 1, "duplicates": 0}
```

| Campo | Obbligatorio | Regole |
|-------|--------------|--------|
| `event_id` | sì | 8-64 caratteri `A-Z a-z 0-9 . _ : -`. Lo stesso id dallo stesso agente viene salvato una volta sola: in caso di errore di rete si può ripetere l'invio |
| `occurred_at` | sì | ISO 8601 con fuso orario; ultimi 30 giorni, non nel futuro (tolleranza 5 minuti) |
| `action` | sì | minuscole, cifre, `.` e `_`; 2-64 caratteri |
| `outcome` | sì | `allowed`, `blocked`, `logged`, `escalated` |
| `actor` | no | per conto di chi agisce l'agente, max 120 caratteri. È dichiarato dall'agente, non verificato |
| `resource` | no | max 200 caratteri |
| `risk_level` | no | `low` (default), `medium`, `high`, `critical` |
| `details` | no | max 1000 caratteri |
| `metadata` | no | max 20 voci, solo testo (max 500), numeri e booleani, senza annidamenti |

Agente e azienda si ricavano **dalla chiave**: inviarli nel corpo è un errore,
come qualsiasi campo non previsto. Da 1 a 100 eventi per richiesta, massimo
256 KB. Se un evento non è valido, l'intera richiesta viene rifiutata.

Non inviare dati personali non necessari: il registro non si può modificare.

| Codice | Significato |
|--------|-------------|
| `202` | Eventi salvati (o già presenti) |
| `401` | Chiave assente, errata o revocata |
| `413` | Corpo oltre 256 KB |
| `422` | Evento non valido: la risposta indica campo e motivo, senza ripetere i valori |
| `429` | Limite superato: 60 richieste al minuto per chiave (`INGEST_RATE_LIMIT`), 20 chiavi errate al minuto per indirizzo. Rispettare `Retry-After` |
| `503` | Ricezione spenta su questa istanza |

## 3. Leggere e verificare il registro

- `GET /api/agent-events?agent_id=&before_seq=&limit=`: eventi della propria
  azienda, dal più recente. Tutti i ruoli.
- `GET /api/agent-events/verify`: ricalcola la catena. Dal ruolo auditor in su.

Ogni evento salvato contiene **chi** (`agent_id`, `key_id`, `actor`), **quando**
(`occurred_at` dichiarato dall'agente, `received_at` assegnato dal server) e
**cosa** (`action`, `resource`, `outcome`, ...). Riceve un numero progressivo e
una firma HMAC-SHA256 che include quella dell'evento precedente.

### Quanto è "immutabile"

- Nessuna API e nessun punto del codice modifica o elimina eventi.
- Se qualcuno altera, toglie o riordina eventi direttamente nel database, la
  verifica lo segnala e indica da quale evento la catena è interrotta.
- **Limite:** chi avesse sia la scrittura sul database sia `AUDIT_CHAIN_KEY`
  potrebbe ricostruire la catena. Non è una marca temporale qualificata né
  un'archiviazione a norma.
