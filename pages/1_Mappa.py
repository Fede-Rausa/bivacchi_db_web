"""Pagina Mappa — visualizzazione geografica con provider selezionabile."""

from __future__ import annotations

import streamlit as st

from db.intro import bootstrap

st.set_page_config(page_title="Mappa", page_icon="🗺️", layout="wide")
bootstrap()

# Import pesanti solo dopo il bootstrap: il CSS che nasconde l'app deve essere
# il primo frammento che il browser riceve, altrimenti l'interfaccia si vede
# disegnarsi sotto la tendina.
from streamlit_folium import st_folium  # noqa: E402

from db import queries  # noqa: E402
from db import sopralluoghi as sopralluoghi_db  # noqa: E402
from db.filters import fetch_frames, render_sidebar_filters  # noqa: E402
from db.geo import CartoApiKeyError, TILE_PROVIDERS  # noqa: E402
from db.map_view import build_map, render_detail, selection_from_click  # noqa: E402
from db.queries import DatabaseError  # noqa: E402
from db.ui_utils import connection_banner, init_session_state, render_logo  # noqa: E402

render_logo()

SELECTED_KEY = "selected"


def _gruppo_con_occhio(
    etichetta: str, colore_default: str, slug: str, aiuto: str
) -> tuple[bool, str]:
    """Riga della sidebar: colore del gruppo e occhio per nasconderlo.

    Ritorna ``(gruppo_visibile, colore_scelto)``. L'occhio barrato significa
    che i marker di quel gruppo non vengono disegnati sulla mappa.
    """
    flag_key = f"mostra_gruppo_{slug}"
    st.session_state.setdefault(flag_key, True)
    visibile = bool(st.session_state[flag_key])
    riga = st.sidebar.columns([5, 1], vertical_alignment="bottom")
    colore = riga[0].color_picker(
        etichetta, colore_default, key=f"colore_{slug}", help=aiuto
    )
    if riga[1].button(
        "",
        key=f"occhio_{slug}",
        icon=":material/visibility:" if visibile else ":material/visibility_off:",
        help=(
            "Nasconde dalla mappa i marker di questo gruppo."
            if visibile
            else "Mostra di nuovo i marker di questo gruppo."
        ),
    ):
        st.session_state[flag_key] = not visibile
        st.rerun()
    return visibile, colore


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
        utenti = queries.fetch_utenti()
        riepilogo_sopralluoghi = sopralluoghi_db.riepilogo_per_bivacco(
            queries.fetch_sopralluoghi(),
            queries.fetch_sopralluogo_utenti(),
            utenti,
        )
        bivacchi_df, parcheggi_df, _state = render_sidebar_filters(
            bivacchi_df,
            parcheggi_df,
            utenti=utenti,
            riepilogo_sopralluoghi=riepilogo_sopralluoghi,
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

    mostra_tracce = False
    tracce: dict[tuple[int, int], str] = {}
    if show_associated_parking_links:
        mostra_tracce = st.sidebar.toggle(
            "Sentieri dalle tracce GPX",
            value=True,
            key="show_tracce_gpx",
            help=(
                "Disegna il sentiero vero dei collegamenti che hanno una "
                "traccia GPX; per gli altri resta la linea tratteggiata."
            ),
        )
        if mostra_tracce:
            try:
                tracce = queries.fetch_tracce()
            except DatabaseError as exc:
                st.sidebar.error(f"⚠️ {exc}")
                mostra_tracce = False

    provider = st.sidebar.selectbox(
        "Provider mappa", options=list(TILE_PROVIDERS), index=0
    )

    st.sidebar.divider()
    st.sidebar.markdown("**Sopralluoghi**")
    st.sidebar.caption("L'occhio accanto a un colore nasconde o mostra quel gruppo di marker.")
    mostra_con, colore_con = _gruppo_con_occhio(
        "Con sopralluogo",
        "#43a047",
        "con_sopralluogo",
        "Colore dei bivacchi con almeno un sopralluogo registrato.",
    )
    mostra_senza, colore_senza = _gruppo_con_occhio(
        "Senza sopralluogo",
        "#9e9e9e",
        "senza_sopralluogo",
        "Colore dei bivacchi senza sopralluoghi.",
    )
    mostra_partecipante, colore_partecipante = _gruppo_con_occhio(
        "Partecipante filtrato",
        "#1e88e5",
        "partecipante",
        (
            "Colore dei bivacchi visitati dalla persona scelta nel filtro "
            "«Partecipante»."
        ),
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
                tracce=tracce,
                mostra_tracce=mostra_tracce,
                riepilogo_sopralluoghi=riepilogo_sopralluoghi,
                mostra_con_sopralluogo=mostra_con,
                mostra_senza_sopralluogo=mostra_senza,
                mostra_partecipante=mostra_partecipante,
                colore_con_sopralluogo=colore_con,
                colore_senza_sopralluogo=colore_senza,
                utente_filtrato=_state.get("partecipante"),
                colore_partecipante=colore_partecipante,
            )
        except CartoApiKeyError as exc:
            st.error(str(exc))
            return
        clicked = st_folium(
            map_obj,
            height=600,
            # La mappa occupa tutta la larghezza della colonna: senza questo
            # streamlit-folium la disegna larga 500 px e su uno schermo grande
            # resta una finestrella con il vuoto ai lati.
            use_container_width=True,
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
    con_sopralluogo = len(sopralluoghi_db.bivacchi_visitati(riepilogo_sopralluoghi))
    totali = len(all_bivacchi)
    partecipante_scelto = _state.get("partecipante")
    if partecipante_scelto is not None:
        visitati_da_lui = len(_state.get("bivacchi_partecipante") or [])
        gruppi = [
            (f"{visitati_da_lui} del partecipante scelto", mostra_partecipante),
            (
                f"{max(con_sopralluogo - visitati_da_lui, 0)} con sopralluogo di altri",
                mostra_con,
            ),
            (f"{max(totali - con_sopralluogo, 0)} senza sopralluogo", mostra_senza),
        ]
    else:
        gruppi = [
            (f"{con_sopralluogo} con sopralluogo", mostra_con),
            (f"{max(totali - con_sopralluogo, 0)} senza sopralluogo", mostra_senza),
        ]
    visibili = [testo for testo, visibile in gruppi if visibile]
    nascosti = [testo for testo, visibile in gruppi if not visibile]
    if visibili:
        riepilogo = "Sulla mappa: " + ", ".join(visibili) + "."
    else:
        riepilogo = "Nessun gruppo di marker visibile."
    if nascosti:
        riepilogo += " Nascosti: " + ", ".join(nascosti) + "."
    st.caption(riepilogo + " Colori e occhi si comandano dalla barra laterale.")
    if not st.session_state.get(SELECTED_KEY):
        st.caption("Seleziona un marker sulla mappa per visualizzare i dettagli qui.")
    st.caption(
        "Provider di tile: OpenStreetMap, CARTO Voyager, OpenTopoMap, Esri. "
        "Seleziona un marker o clicca vicino a un elemento per i dettagli. "
        "Il provider Esri e OpenTopoMap sono soggetti ai rispettivi termini d'uso."
    )


main()
