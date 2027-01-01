"""Bivacchi Dashboard — pagina di benvenuto e navigazione."""

from __future__ import annotations

import streamlit as st

from db import queries
from db.queries import DatabaseError
from db.intro import render_intro
from db.ui_utils import connection_banner, render_logo

st.set_page_config(
    page_title="Bivacchi Dashboard",
    page_icon="🏔️",
    layout="wide",
    initial_sidebar_state="auto",
)
render_logo()
render_intro()


def main() -> None:
    """Mostra i conteggi sintetici e le sezioni dell'app."""
    st.title("🏔️ Bivacchi Dashboard")
    st.caption("Mappa e dati di bivacchi, parcheggi, accessori e sopralluoghi.")

    if not connection_banner():
        return

    try:
        bivacchi = queries.fetch_bivacchi()
        parcheggi = queries.fetch_parcheggi()
        oggetti = queries.fetch_oggetti()
    except DatabaseError as exc:
        st.error(f"⚠️ {exc}")
        return

    cols = st.columns(3)
    cols[0].metric("Bivacchi", len(bivacchi))
    cols[1].metric("Parcheggi", len(parcheggi))
    cols[2].metric("Accessori", len(oggetti))
    st.divider()
    st.markdown(
        """
        Usa le pagine nella barra laterale:

        - **1 · Mappa** — mappa interattiva con provider selezionabile e dettagli.
        - **2 · Explorer bivacchi** — ricerca e scheda dettagliata del bivacco.
        - **3 · Dati** — KPI, grafici ed esplorazione delle tabelle.
        - **4 · Inserisci / Modifica** — area protetta per gestire dati e sopralluoghi.
        """
    )


main()
