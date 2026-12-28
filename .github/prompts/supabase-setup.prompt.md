---
description: "Imposta o collega in modo sicuro il progetto Streamlit a Supabase."
---

# Setup Supabase

Usa questo workflow solo quando l'utente chiede di configurare o collegare
Supabase. Prima ispeziona il repository e i nomi delle variabili attese, ma
non leggere né stampare il contenuto di `.streamlit/secrets.toml`, `.env` o
altri file che possono contenere segreti.

## Prima di procedere

1. Riassumi lo stato del progetto e chiedi solo le informazioni mancanti:
   se preferisce lavorare con Supabase locale (serve Docker) o collegarsi al
   progetto ospitato, quale progetto usare se non è già chiaro, e quali
   funzionalità vuole abilitare (database, Auth, Storage, Realtime o
   Functions).
2. Non chiedere mai all'utente di incollare password o chiavi in chat.
   Spiega dove configurare i valori in `.streamlit/secrets.toml` o nella
   sezione Secrets di Streamlit Community Cloud.
3. Se manca l'app, concorda con l'utente cosa creare e dove prima di
   generare file.

## Configurazione

- Controlla se Supabase CLI e la struttura `supabase/` sono già presenti;
  installa o inizializza solo ciò che manca e spiega i passaggi che
  richiedono autenticazione dell'utente.
- Per lo sviluppo locale, verifica Docker e usa i valori mostrati dalla CLI.
  Per il progetto ospitato, usa il progetto selezionato/confermato
  dall'utente, senza copiare URL o chiavi in file versionati.
- Integra l'accesso dal server Streamlit tramite `supabase-py` e il client
  condiviso in `db/supabase_client.py`, leggendo configurazione da
  `st.secrets`.
- Segui la guida ufficiale Supabase pertinente al framework o alla
  funzionalità richiesta. Non aggiungere plugin o strumenti non necessari.

## Schema e modifiche al database

- Mantieni le modifiche allo schema nel repository: in locale usa i file di
  schema/migrazione previsti dal progetto; per un collegamento diretto crea
  una migrazione versionata. Consulta `.github/docs/database-schema.md`.
- Prima di importare o alterare lo schema remoto, spiega in termini semplici
  cosa verrà letto o modificato e attendi l'approvazione esplicita.
- Prima di inviare modifiche al database ospitato, mostra un riepilogo e
  attendi una nuova approvazione esplicita. Usa una simulazione/anteprima
  quando disponibile.
- Non creare tabelle o righe di prova, non cancellare dati e non applicare
  automaticamente migrazioni per verificare la connessione. Preferisci una
  verifica di sola lettura su dati esistenti; chiedi prima di qualsiasi
  scrittura di test.
- Non disabilitare RLS o creare policy pubbliche permissive per aggirare un
  problema di connessione.

## Chiusura

Riporta i file modificati, i comandi necessari per avviare l'app e ogni
passaggio che l'utente deve completare nella propria dashboard. Non
riportare valori di segreti.
