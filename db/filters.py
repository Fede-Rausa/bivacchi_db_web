"""Filtri dinamici condivisi tra le pagine pubblica e mappa."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from db import queries
from db import sopralluoghi as sopralluoghi_db


def fetch_frames() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Ritorna i DataFrame di bivacchi e parcheggi letti dal database."""
    return pd.DataFrame(queries.fetch_bivacchi()), pd.DataFrame(queries.fetch_parcheggi())


def _intervallo_dati(values: pd.Series) -> tuple[int, int] | None:
    """Estremi interi di una colonna numerica, o ``None`` se non c'e' nessun dato.

    Gli estremi della barra si leggono dai dati, mai scritti a mano: se domani
    un bivacco ha 50 posti letto, la barra arriva a 50 da sola.
    """
    numeri = pd.to_numeric(values, errors="coerce").dropna()
    if numeri.empty:
        return None
    return int(numeri.min()), int(numeri.max())


def _range_mask(values: pd.Series, value_range: tuple[int, int]) -> pd.Series:
    """Maschera di un intervallo a due estremi su una colonna numerica.

    Chi non ha il valore (cella vuota) resta visibile finche' l'intervallo e'
    quello pieno dei dati: appena il filtro viene ristretto non si puo' dire se
    rientrerebbe, quindi viene escluso.
    """
    numeri = pd.to_numeric(values, errors="coerce")
    dentro = numeri.between(*value_range)
    noti = numeri.dropna()
    if not noti.empty and value_range[0] <= noti.min() and value_range[1] >= noti.max():
        dentro |= numeri.isna()
    return dentro


def filter_bivacchi(
    bivacchi: pd.DataFrame,
    *,
    search: str = "",
    stufa_only: bool = False,
    quota_range: tuple[int, int] | None = None,
    posti_letto_range: tuple[int, int] | None = None,
    categorie: list[str] | None = None,
    oggetti_search: str = "",
    filter_objects: bool = False,
) -> pd.DataFrame:
    """Applica filtri testuali, stufa, quota, posti letto e accessori."""
    if bivacchi.empty:
        return bivacchi

    result = bivacchi.copy()

    if search:
        result = result[
            result["nome"].str.lower().str.contains(search.lower(), na=False)
        ]

    if stufa_only:
        result = result[result["stufa_presente"].fillna(False).astype(bool)]

    if quota_range is not None and "quota" in result:
        result = result[_range_mask(result["quota"], quota_range)]

    if posti_letto_range is not None and "posti_letto" in result:
        result = result[_range_mask(result["posti_letto"], posti_letto_range)]

    if filter_objects:
        oggetti = pd.DataFrame(queries.fetch_oggetti())
        if oggetti.empty:
            return result.iloc[0:0]
        if categorie:
            oggetti = oggetti[
                oggetti["categoria"].fillna("").str.lower().isin(
                    [c.lower() for c in categorie]
                )
            ]
        if oggetti_search:
            oggetti = oggetti[
                oggetti["nome"].str.lower().str.contains(oggetti_search.lower(), na=False)
            ]
        ids = set(oggetti["bivacco_id"].unique())
        result = result[result["id"].isin(ids)]

    return result.reset_index(drop=True)


def filter_parcheggi(parcheggi: pd.DataFrame, search: str = "") -> pd.DataFrame:
    """Filtra i parcheggi per nome."""
    if parcheggi.empty or not search:
        return parcheggi
    return parcheggi[
        parcheggi["nome"].str.lower().str.contains(search.lower(), na=False)
    ].reset_index(drop=True)


def oggetti_categories() -> list[str]:
    """Ritorna le categorie distinte degli accessori presenti."""
    oggetti = pd.DataFrame(queries.fetch_oggetti())
    if oggetti.empty or "categoria" not in oggetti:
        return []
    return sorted(
        {str(c).strip() for c in oggetti["categoria"].dropna() if str(c).strip()},
        key=str.lower,
    )


def render_sidebar_filters(
    bivacchi: pd.DataFrame,
    parcheggi: pd.DataFrame,
    *,
    utenti: list[dict[str, Any]] | None = None,
    riepilogo_sopralluoghi: dict[int, dict[str, Any]] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Rende i filtri dinamici in sidebar e ritorna i dati filtrati.

    Quando ``riepilogo_sopralluoghi`` è passato, aggiunge la scelta del
    partecipante: non nasconde nessun bivacco, serve a colorare i suoi.
    """
    st.sidebar.header("🔍 Filtri")
    search = st.sidebar.text_input("Cerca per nome", placeholder="es. Ferrario").strip()
    stufa_only = st.sidebar.checkbox("Solo bivacchi con stufa")
    show_parking = st.sidebar.toggle(
        "Mostra parcheggi sulla mappa",
        value=False,
        help="Disattivalo per visualizzare solo i marker dei bivacchi.",
    )

    quota_range: tuple[int, int] | None = None
    if not bivacchi.empty and "quota" in bivacchi:
        estremi = _intervallo_dati(bivacchi["quota"])
        if estremi is not None:
            lo, hi = estremi
            quota_range = st.sidebar.slider(
                "Intervallo quota (m)",
                min_value=lo,
                max_value=max(hi, lo + 1),
                value=(lo, hi),
            )

    posti_letto_range: tuple[int, int] | None = None
    if not bivacchi.empty and "posti_letto" in bivacchi:
        estremi = _intervallo_dati(bivacchi["posti_letto"])
        if estremi is not None:
            lo, hi = estremi
            posti_letto_range = st.sidebar.slider(
                "Intervallo posti letto",
                min_value=lo,
                max_value=max(hi, lo + 1),
                value=(lo, hi),
                help=(
                    "Mostra solo i bivacchi con un numero di posti letto "
                    "compreso nell'intervallo. Finche' l'intervallo resta "
                    "intero si vedono anche i bivacchi senza il dato; appena "
                    "lo stringi, quelli senza dato spariscono."
                ),
            )

    st.sidebar.divider()
    filter_objects = st.sidebar.toggle(
        "Filtra per accessori",
        value=False,
        help="Mostra solo i bivacchi con gli accessori selezionati",
    )
    categorie: list[str] = []
    oggetti_search = ""
    if filter_objects:
        categorie = st.sidebar.multiselect(
            "Categorie accessori", options=oggetti_categories()
        )
        oggetti_search = st.sidebar.text_input(
            "Cerca accessorio", placeholder="es. pentola, accetta"
        ).strip()

    partecipante: int | None = None
    if riepilogo_sopralluoghi is not None:
        st.sidebar.divider()
        st.sidebar.markdown("**Sopralluoghi**")
        nomi_utenti = {int(u["id"]): str(u["nome"]) for u in (utenti or [])}
        partecipante = st.sidebar.selectbox(
            "Partecipante",
            options=[None, *nomi_utenti],
            format_func=lambda uid: "Tutti" if uid is None else nomi_utenti[uid],
            key="filtro_partecipante_sopralluogo",
            help=(
                "Colora i bivacchi visitati da questa persona con il colore "
                "del partecipante; gli altri restano come sono."
            ),
        )

    filtered_bivacchi = filter_bivacchi(
        bivacchi,
        search=search,
        stufa_only=stufa_only,
        quota_range=quota_range,
        posti_letto_range=posti_letto_range,
        categorie=categorie,
        oggetti_search=oggetti_search,
        filter_objects=filter_objects,
    )

    if riepilogo_sopralluoghi is not None and partecipante is not None:
        # Il partecipante non nasconde gli altri bivacchi: cambia solo il colore
        # dei suoi (vedi build_map). Serve solo per il conteggio mostrato sotto.
        state_partecipante = sopralluoghi_db.bivacchi_visitati(
            riepilogo_sopralluoghi, partecipante
        )
    else:
        state_partecipante = set()
    filtered_parcheggi = filter_parcheggi(parcheggi, search)
    if not show_parking:
        filtered_parcheggi = filtered_parcheggi.iloc[0:0].copy()

    st.sidebar.caption(
        f"Visibili sulla mappa: {len(filtered_bivacchi)} bivacchi, "
        f"{len(filtered_parcheggi)} parcheggi"
    )
    state = {
        "search": search,
        "stufa_only": stufa_only,
        "quota_range": quota_range,
        "posti_letto_range": posti_letto_range,
        "filter_objects": filter_objects,
        "categorie": categorie,
        "oggetti_search": oggetti_search,
        "show_parking": show_parking,
        "partecipante": partecipante,
        "bivacchi_partecipante": state_partecipante,
    }
    return filtered_bivacchi, filtered_parcheggi, state