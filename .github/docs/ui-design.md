# Interfaccia — Bivacchi Dashboard

Stack previsto: Streamlit (Streamlit Community Cloud) e Supabase. L'app ha
due viste principali.

## Pagina 1 — Mappa & Dati (pubblica)

```text
┌───────────────────────┐   ┌───────────────────────┐
│ MAPPA                 │   │ Dettaglio elemento     │
│ bivacchi e parcheggi  │   │ nome, quota, stufa     │
│ click → seleziona     │   │ descrizione, link      │
│                       │   │ oggetti, parcheggi     │
└───────────────────────┘   └───────────────────────┘

🔍 cerca per nome  |  filtro stufa  |  range quota

┌─────────────────────────────────────────────────────┐
│ TABELLA bivacchi                                     │
│ nome | quota | stufa | descrizione | parcheggi       │
│ selezione riga → aggiorna mappa e dettaglio          │
└─────────────────────────────────────────────────────┘

[Esporta CSV]
```

Comportamenti:

- Mappa, tabella e pannello dettaglio condividono la selezione tramite
  `st.session_state`; selezionare un elemento in una vista aggiorna le altre.
- Usa marker distinguibili per bivacchi e parcheggi, con popup informativo.
- Filtri: testo sul nome, presenza della stufa e intervallo di quota.
- Il pannello dettaglio offre un link per aprire la posizione selezionata in
  Google Maps.
- L'esportazione CSV contiene i dati filtrati.

## Pagina 2 — Inserisci/Modifica (protetta)

La pagina è protetta da una password letta da `st.secrets`. Organizza le
operazioni in sezioni o tab per bivacchi, parcheggi e oggetti.

- Bivacchi: crea, modifica ed elimina; consenti di collegare parcheggi
  esistenti.
- Parcheggi: crea, modifica ed elimina.
- Oggetti: scegli il bivacco, visualizza gli oggetti associati e consenti di
  aggiungerli o eliminarli.
- Prima di inviare i dati al database, valida campi obbligatori e coordinate.
- Dopo una scrittura, invalida le cache pertinenti.
- Aggiorna la tabella ponte `bivacco_parcheggio` quando cambiano i parcheggi
  collegati.

## Possibili estensioni future

Da valutare separatamente: categorie stagionali, upload di fotografie con
Supabase Storage, workflow keep-alive per il free tier o pagina statistiche.
Non implementarle senza richiesta.

## Struttura file prevista

```text
app.py
pages/
  1_Inserisci_Modifica.py
db/
  supabase_client.py
  queries.py
.streamlit/
  secrets.toml  # locale, non committato
```
