# Architettura — Bivacchi Dashboard

## Stack

| Livello | Scelta |
|---|---|
| App | Streamlit |
| Hosting app | Streamlit Community Cloud |
| Database | Supabase (PostgreSQL gestito) |
| Mappa | `streamlit-folium` + Folium (Leaflet) |
| Client DB | `supabase-py` |

GitHub Pages non è usato: ospita contenuti statici e non esegue un'app
Python. GitHub è la sorgente per il deploy automatico su Streamlit Community
Cloud.

## Segreti

- In locale, conserva `SUPABASE_URL` e la chiave necessaria in
  `.streamlit/secrets.toml`. Il file non deve essere committato.
- Su Streamlit Community Cloud, configura gli stessi valori nella sezione
  **Secrets** dell'app, non nel repository.
- Accedi ai valori tramite `st.secrets`. Non inserirli nel codice, nei log o
  nei messaggi; non esporre mai una chiave privilegiata al browser.
- Non chiedere all'utente di incollare segreti in chat: chiedigli di
  configurarli direttamente nel file locale o nella dashboard.

## Cache e free tier

- Usa `st.cache_data(ttl=...)` per ridurre le query e velocizzare le letture.
- Invalida la cache pertinente dopo ogni insert, update o delete.
- I progetti Supabase free possono essere messi in pausa dopo un periodo di
  inattività. Un eventuale workflow di keep-alive è opzionale e va valutato
  separatamente, senza aggiungerlo automaticamente.

## Flusso di sviluppo e deploy

1. Sviluppo e test in locale con un ambiente virtuale e
   `streamlit run app.py`.
2. Push delle modifiche su GitHub.
3. Collegamento del repository a Streamlit Community Cloud, configurazione
   dei secrets nel pannello e deploy automatico a ogni push sul branch
   configurato.

Le modifiche al progetto Supabase ospitato richiedono una descrizione chiara
degli effetti e l'approvazione esplicita dell'utente prima di essere
applicate.

## Struttura prevista

```text
app.py
pages/
  1_Inserisci_Modifica.py
db/
  supabase_client.py
  queries.py
requirements.txt
.streamlit/
  secrets.toml  # locale, ignorato da Git
.github/
  copilot-instructions.md
  instructions/
  docs/
  prompts/
```
