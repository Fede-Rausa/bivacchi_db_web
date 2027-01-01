# Bivacchi Dashboard


Dashboard multipagina realizzata con Streamlit e Supabase per esplorare e
gestire bivacchi, parcheggi e accessori. Include una mappa interattiva,
schede dei bivacchi, statistiche e un'area di gestione protetta da password.

## Funzionalità

- **Mappa**: marker distinti per bivacchi e parcheggi, colore dei bivacchi
  secondo la presenza di sopralluoghi (colori modificabili dall'app,
  interruttore per spegnere la visualizzazione e riportare i marker al colore
  standard, filtro per partecipante), filtri nella sidebar,
  provider cartografici selezionabili e dettagli al passaggio del mouse.
  Le linee verso i parcheggi rappresentano solo associazioni registrate e
  mostrano distanza e tempo di percorrenza memorizzati.
- **Explorer bivacchi**: ricerca e scheda con descrizione, coordinate, posti
  letto, accessori e parcheggi associati.
- **Dati**: KPI, grafici, tabelle esportabili in CSV e statistiche descrittive
  di distanze e tempi (minimo, massimo, media e mediana), con boxplot.
- **Inserisci / Modifica**: gestione protetta di bivacchi, parcheggi,
  accessori, sopralluoghi (data, bivacco, partecipanti, note) e relativi
  collegamenti.
- Tema ispirato a boschi e montagne e logo vettoriale.

L'interfaccia chiama “accessori” i dati conservati nella tabella Supabase
`oggetti`; il nome tecnico dello schema non è stato modificato.

## Requisiti

- Python 3.11 o superiore
- Un progetto Supabase configurato con le tabelle e le policy necessarie
- Facoltativo: chiave CARTO per usare CARTO Voyager

## Avvio in locale

Clona il repository, crea un ambiente virtuale e installa le dipendenze:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

In alternativa, con [uv](https://docs.astral.sh/uv/), sincronizza l'ambiente
dal lockfile:

```powershell
uv sync
```

Crea `.streamlit/secrets.toml` localmente e inserisci i valori del tuo progetto
Supabase e una password per l'area di gestione:

```toml
SUPABASE_URL = "https://<project-ref>.supabase.co"
SUPABASE_PUBLISHABLE_KEY = "<chiave-supabase>"
ADMIN_PASSWORD = "<password-amministrativa>"
```

L'app legge anche le variabili d'ambiente. Usa una chiave Supabase adatta alle
policy del database; una chiave privilegiata deve rimanere solo sul server.
Non committare `.streamlit/secrets.toml` o `.env`: sono esclusi da Git.

Avvia la dashboard:

```powershell
streamlit run app.py
```

Per CARTO Voyager, imposta facoltativamente `CARTO_API_KEY` nel file `.env`
ignorato da Git oppure nelle variabili d'ambiente. La chiave viene usata nelle
richieste dei tile visibili dal browser: configura una chiave pubblica con
restrizioni appropriate. OpenStreetMap, OpenTopoMap ed Esri sono disponibili
come provider alternativi.

## Database

L'app si aspetta le tabelle `bivacchi`, `parcheggi`, `oggetti`,
`bivacco_parcheggio`, `sopralluoghi`, `utenti` e `sopralluogo_utenti`.
Le migrazioni SQL sono in `supabase/migrations/`. Lo schema e il DDL di riferimento sono documentati in
[`DDL_schema.md`](./DDL_schema.md) e
[ `.github/docs/database-schema.md`](./.github/docs/database-schema.md).
L'app non crea né modifica automaticamente lo schema del progetto Supabase.

## Test

Con l'ambiente virtuale attivo:

```powershell
python -m unittest discover -v
```

## Deploy

Collega il repository a
[Streamlit Community Cloud](https://share.streamlit.io/) e imposta
`app.py` come file principale. Aggiungi `SUPABASE_URL`, la chiave Supabase e
`ADMIN_PASSWORD` nella sezione **Secrets** dell'applicazione; non inserirli
nei file versionati. Il deploy può essere configurato per aggiornarsi a ogni
push sul branch collegato.

Ulteriori dettagli su architettura, sicurezza e interfaccia si trovano in
[`.github/docs/architecture.md`](./.github/docs/architecture.md) e
[`.github/docs/ui-design.md`](./.github/docs/ui-design.md).
