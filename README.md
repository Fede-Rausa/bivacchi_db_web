# Bivacchi Dashboard


Dashboard multipagina realizzata con Streamlit e Supabase per esplorare e
gestire bivacchi, parcheggi e accessori. Include una mappa interattiva,
schede dei bivacchi, statistiche e un'area di gestione protetta da password.

## Funzionalità

- **Mappa**: marker distinti per bivacchi e parcheggi, colore dei bivacchi
  secondo la presenza di sopralluoghi (colori modificabili dall'app e occhio
  accanto a ogni colore per nascondere quel gruppo di marker, filtro per
  partecipante), filtri nella sidebar,
  provider cartografici selezionabili e dettagli al passaggio del mouse.
  Le linee verso i parcheggi rappresentano solo associazioni registrate e
  mostrano sviluppo, dislivello e tempo di percorrenza memorizzati. Con
  l'interruttore «Sentieri dalle tracce GPX» al posto della linea in linea
  d'aria si disegna il sentiero vero, ricavato dalla traccia GPX salvata.
- **Explorer bivacchi**: ricerca e scheda con descrizione, coordinate, posti
  letto, accessori e parcheggi associati; per ogni sentiero mostra sviluppo,
  dislivello, tempo, la traccia sulla mappa e il file GPX da scaricare.
- **Dati**: KPI, grafici, tabelle esportabili in CSV e statistiche descrittive
  di sviluppi, dislivelli e tempi (minimo, massimo, media e mediana), con
  boxplot.
- **Inserisci / Modifica**: gestione protetta di bivacchi, parcheggi,
  accessori, sopralluoghi (data, bivacco, partecipanti, note) e relativi
  collegamenti, con sviluppo, dislivello e traccia GPX incollabile.
- Tema ispirato a boschi e montagne e logo vettoriale.

L'interfaccia chiama “accessori” i dati conservati nella tabella Supabase
`oggetti`; il nome tecnico dello schema non è stato modificato.

## Sentieri e tracce GPX

Ogni collegamento bivacco-parcheggio ha lo sviluppo in km, il dislivello
positivo cumulato in metri e, se c'è, il testo della traccia GPX del sentiero
(colonna `traccia_gpx` di `bivacco_parcheggio`). L'app legge la traccia con
`db/gpx.py`: i punti servono alla mappa, lo sviluppo e il dislivello si
possono ricalcolare dalla traccia.

Per caricare le tracce già pronte, dopo aver applicato la migrazione `0006`:

```bash
python scripts/backfill_tracce.py --tsv links.tsv --gpx-dir gpx --dsn "$DATABASE_URL" --apply
```

`links.tsv` ha tre colonne: `bivacco_id`, `parcheggio_id`, `file` (nome del
GPX dentro `--gpx-dir`). Senza `--apply` lo script fa solo la prova e mostra
il confronto tra lo sviluppo salvato e quello letto dalla traccia.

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
