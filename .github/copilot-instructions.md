# Istruzioni Copilot — Bivacchi Dashboard

## Progetto

Dashboard multipagina con **Streamlit** e **Supabase/PostgreSQL** per
consultare e gestire bivacchi, parcheggi e accessori. Hosting previsto:
Streamlit Community Cloud; GitHub Pages non esegue app Streamlit.

## Regole sempre valide

- Prima di modificare schema dati, interfaccia o deploy, consulta la
  documentazione pertinente in `.github/docs/`.
- Non introdurre UUID o PostGIS senza richiesta esplicita. Mantieni le chiavi
  `bigint identity`, le coordinate `double precision` e i vincoli NOT NULL
  esistenti sui campi obbligatori.
- Non esporre, stampare o registrare segreti. Leggi configurazione e
  credenziali da `st.secrets`; non committare `.streamlit/secrets.toml`.
- Mantieni la protezione con password della pagina di inserimento/modifica,
  usando `st.secrets`.
- Prima di qualsiasi modifica al progetto Supabase ospitato, spiega in modo
  chiaro cosa cambierà e attendi l'approvazione esplicita dell'utente.

## Documenti

- `.github/docs/architecture.md` — stack, segreti e flusso di deploy.
- `.github/docs/database-schema.md` — tabelle, relazioni e DDL.
- `.github/docs/ui-design.md` — viste e comportamenti dell'interfaccia.

Le istruzioni in `.github/instructions/` si applicano solo ai file indicati
nel rispettivo `applyTo`.
