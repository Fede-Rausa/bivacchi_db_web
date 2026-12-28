"""Pagina Mappa — visualizzazione geografica con provider selezionabile."""

from __future__ import annotations

import streamlit as st
from streamlit_folium import st_folium

from db import queries
from db.filters import fetch_frames, render_sidebar_filters
from db.geo import CartoApiKeyError, TILE_PROVIDERS
from db.map_view import build_map, render_detail, selection_from_click
from db.queries import DatabaseError
from db.ui_utils import connection_banner, init_session_state, render_logo

st.set_page_config(page_title="Mappa", page_icon="🗺️", layout="wide")
render_logo()

SELECTED_KEY = "selected"


def main() -> None:
    """Entry point della pagina mappa."""
    init_session_state({SELECTED_KEY: None})

    st.title("🗺️ Mappa")
    st.caption("Bivacchi e parcheggi su mappa interattiva.")

    if not connection_banner():
        return

    try:
        bivacchi_df, parcheggi_df = fetch_frames()
        all_bivacchi = bivacchi_df.to_dict("records")
        all_parcheggi = parcheggi_df.to_dict("records")
        object_counts: dict[int, int] = {}
        for oggetto in queries.fetch_oggetti():
            bivacco_id = int(oggetto["bivacco_id"])
            object_counts[bivacco_id] = object_counts.get(bivacco_id, 0) + 1
        parking_links = queries.fetch_links()
        parking_counts: dict[int, int] = {}
        for link in parking_links:
            bivacco_id = int(link["bivacco_id"])
            parking_counts[bivacco_id] = parking_counts.get(bivacco_id, 0) + 1
        bivacchi_df, parcheggi_df, _state = render_sidebar_filters(
            bivacchi_df, parcheggi_df
        )
    except DatabaseError as exc:
        st.error(f"⚠️ {exc}")
        return

    show_associated_parking_links = False
    if _state["show_parking"]:
        show_associated_parking_links = st.sidebar.toggle(
            "Distanze dai parcheggi collegati",
            value=False,
            key="show_linked_parking_distances",
            help=(
                "Disegna una linea arancione solo per i collegamenti registrati "
                "tra bivacchi e parcheggi."
            ),
        )

    provider = st.sidebar.selectbox(
        "Provider mappa", options=list(TILE_PROVIDERS), index=0
    )

    with st.spinner("Caricamento mappa…"):
        try:
            map_obj = build_map(
                bivacchi_df.to_dict("records"),
                parcheggi_df.to_dict("records"),
                st.session_state.get(SELECTED_KEY),
                provider,
                object_counts=object_counts,
                parking_counts=parking_counts,
                parking_links=parking_links,
                show_associated_parking_links=show_associated_parking_links,
            )
        except CartoApiKeyError as exc:
            st.error(str(exc))
            return
        clicked = st_folium(
            map_obj,
            height=600,
            key="map",
            returned_objects=["last_clicked", "last_object_clicked"],
        )
    selection_from_click(
        clicked,
        bivacchi_df.to_dict("records"),
        parcheggi_df.to_dict("records"),
        SELECTED_KEY,
    )

    if st.session_state.get(SELECTED_KEY):
        try:
            render_detail(
                all_bivacchi,
                all_parcheggi,
                SELECTED_KEY,
            )
        except DatabaseError as exc:
            st.error(f"⚠️ {exc}")

    st.divider()
    if not st.session_state.get(SELECTED_KEY):
        st.caption("Seleziona un marker sulla mappa per visualizzare i dettagli qui.")
    st.caption(
        "Provider di tile: OpenStreetMap, CARTO Voyager, OpenTopoMap, Esri. "
        "Seleziona un marker o clicca vicino a un elemento per i dettagli. "
        "Il provider Esri e OpenTopoMap sono soggetti ai rispettivi termini d'uso."
    )


main()
