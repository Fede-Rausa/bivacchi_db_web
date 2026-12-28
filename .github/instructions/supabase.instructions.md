---
applyTo: "db/**/*.py, supabase/**/*.sql"
---

# Istruzioni Supabase

- Usa esclusivamente il client `supabase-py` condiviso in
  `db/supabase_client.py`; non creare client Supabase in altri moduli.
- Non costruire SQL concatenando stringhe.
- Leggi URL e chiavi da `st.secrets`. Non inserire credenziali nel codice,
  nei log, nei test o nei messaggi; non leggere o stampare il contenuto dei
  file locali dei segreti.
- Applica validazione lato Python oltre ai vincoli del database. Decora le
  funzioni di lettura con `st.cache_data(ttl=...)` e invalida la cache
  pertinente dopo ogni insert, update o delete.
- Non modificare il database ospitato senza aver prima descritto le
  modifiche e ottenuto l'approvazione esplicita dell'utente.
- Mantieni lo schema descritto in `.github/docs/database-schema.md`.
