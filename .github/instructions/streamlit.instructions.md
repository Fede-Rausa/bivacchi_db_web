---
applyTo: "app.py, pages/**/*.py"
---

# Istruzioni Streamlit

- Usa Python 3.11 o superiore, type hints e docstring brevi sulle funzioni
  pubbliche.
- Scrivi etichette, messaggi e placeholder dell'interfaccia in italiano;
  usa l'inglese per nomi di variabili, funzioni e commenti.
- Realizza la mappa con `streamlit-folium` e Folium. Mantieni sincronizzate
  selezione sulla mappa, tabella e pannello di dettaglio tramite
  `st.session_state`.
- Mantieni la pagina di inserimento/modifica protetta da una password letta
  da `st.secrets`.
- Valida i campi obbligatori e i range delle coordinate in Python prima di
  inviare i dati al database.
- Dopo una scrittura, invalida la cache delle letture interessate.

Consulta `.github/docs/ui-design.md` prima di modificare viste o interazioni.
