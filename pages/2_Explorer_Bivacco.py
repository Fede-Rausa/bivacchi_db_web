"""Explorer pubblico per consultare i dettagli di un bivacco."""

from __future__ import annotations

import streamlit as st

from db.intro import bootstrap
from db.ultima_pagina import ricorda_pagina

st.set_page_config(page_title="Explorer bivacchi", page_icon="🏕️", layout="wide")
bootstrap()
ricorda_pagina("/Explorer_Bivacco")

# Import pesanti solo dopo il bootstrap: il CSS che nasconde l'app deve essere
# il primo frammento che il browser riceve, altrimenti l'interfaccia si vede
# disegnarsi sotto la tendina.
import pandas as pd  # noqa: E402

from db import queries  # noqa: E402
from db.geo import coordinate_formats  # noqa: E402
from db.queries import DatabaseError  # noqa: E402
from db.ui_utils import connection_banner, format_posti_letto, format_quota, render_logo  # noqa: E402

render_logo()


def _stufa_label(value: object) -> str:
    if value is True:
        return "Presente"
    if value is False:
        return "Non presente"
    return "Non indicata"


def _render_objects(bivacco_id: int) -> None:
    """Mostra gli accessori del bivacco come schede consultabili."""
    oggetti = queries.oggetti_of_bivacco(bivacco_id)
    if not oggetti:
        st.info("Non sono registrati accessori per questo bivacco.")
        return

    if any("dimostrativo" in (item.get("note") or "").lower() for item in oggetti):
        st.warning(
            "Alcuni accessori sono dati dimostrativi inventati: non considerarli "
            "un inventario reale e verifica sul posto."
        )

    categories = sorted(
        {item.get("categoria") or "Senza categoria" for item in oggetti},
        key=str.lower,
    )
    st.caption(f"{len(oggetti)} voci · {len(categories)} categorie")

    for start in range(0, len(oggetti), 3):
        cols = st.columns(3)
        for col, item in zip(cols, oggetti[start : start + 3]):
            with col:
                with st.container(border=True):
                    st.markdown(f"#### {item['nome']}")
                    st.metric("Quantità", item.get("quantita") or 0)
                    st.caption(item.get("categoria") or "Senza categoria")
                    if item.get("note"):
                        st.write(item["note"])


def _render_parcheggi(bivacco_id: int) -> None:
    """Mostra i parcheggi collegati e i dettagli di accesso."""
    parcheggi = queries.bivacco_parcheggi(bivacco_id)
    if not parcheggi:
        st.info("Nessun parcheggio collegato.")
        return

    for parking in parcheggi:
        with st.container(border=True):
            st.markdown(f"#### 🅿️ {parking['nome']}")
            cols = st.columns(3)
            cols[0].metric(
                "Distanza indicativa",
                f"{parking['distanza_km']} km"
                if parking.get("distanza_km") is not None
                else "—",
            )
            cols[1].metric(
                "Tempo indicativo",
                f"{parking['tempo_percorrenza_min']} min"
                if parking.get("tempo_percorrenza_min") is not None
                else "—",
            )
            cols[2].metric("Posti auto", parking.get("posti_auto") or "—")
            if parking.get("descrizione"):
                st.caption(parking["descrizione"])
            st.link_button(
                "Apri posizione in Google Maps",
                "https://www.google.com/maps/search/?api=1"
                f"&query={parking['lat']},{parking['lon']}",
                key=f"explorer_parking_{parking['id']}",
            )


def main() -> None:
    """Mostra ricerca, selezione e schede del bivacco."""
    st.title("🏕️ Explorer bivacchi")
    st.caption("Cerca un bivacco e consulta posizione, dettagli e accessori.")

    if not connection_banner():
        return

    try:
        bivacchi = queries.fetch_bivacchi()
    except DatabaseError as exc:
        st.error(f"⚠️ {exc}")
        return

    if not bivacchi:
        st.info("Non ci sono ancora bivacchi da esplorare.")
        return

    search = st.text_input(
        "🔎 Cerca un bivacco",
        placeholder="Scrivi il nome o una località, ad esempio Ferrario o Breno",
    ).strip().casefold()
    matches = [
        row
        for row in bivacchi
        if not search
        or search in str(row.get("nome") or "").casefold()
        or search in str(row.get("descrizione") or "").casefold()
    ]

    if not matches:
        st.info("Nessun bivacco corrisponde alla ricerca.")
        return

    options = {row["id"]: row for row in matches}
    selected_id = st.selectbox(
        "Seleziona il bivacco",
        options=list(options),
        format_func=lambda bivacco_id: options[bivacco_id]["nome"],
        key="explorer_bivacco_id",
    )
    bivacco = options[selected_id]
    parcheggi = queries.bivacco_parcheggi(int(selected_id))
    oggetti = queries.oggetti_of_bivacco(int(selected_id))
    stufa = _stufa_label(bivacco.get("stufa_presente"))

    with st.container(border=True):
        st.subheader(f"🏔️ {bivacco['nome']}")
        st.caption(
            " · ".join(
                part
                for part in (
                    format_quota(bivacco.get("quota")),
                    f"{bivacco['lat']:.5f}, {bivacco['lon']:.5f}",
                )
                if part
            )
        )

        metrics = st.columns(5)
        metrics[0].metric("Quota", format_quota(bivacco.get("quota")))
        metrics[1].metric("Posti letto", format_posti_letto(bivacco.get("posti_letto")))
        metrics[2].metric("Stufa", stufa)
        metrics[3].metric("Parcheggi", len(parcheggi))
        metrics[4].metric("Accessori", len(oggetti))

        if bivacco.get("descrizione"):
            st.markdown("**Descrizione**")
            st.write(bivacco["descrizione"])
        if bivacco.get("link_utile"):
            st.link_button("🔗 Fonte / link utile", bivacco["link_utile"])

    tabs = st.tabs(["🎒 Accessori", "🚶 Accesso", "📍 Coordinate"])
    with tabs[0]:
        _render_objects(int(selected_id))
    with tabs[1]:
        _render_parcheggi(int(selected_id))
    with tabs[2]:
        formats = coordinate_formats(float(bivacco["lat"]), float(bivacco["lon"]))
        st.dataframe(
            pd.DataFrame(
                [
                    {"Formato": "WGS84 decimale", "Valore": formats["WGS84"]},
                    {"Formato": "Gradi/minuti (DMM)", "Valore": formats["DMM"]},
                    {"Formato": "Gradi/minuti/secondi (DMS)", "Valore": formats["DMS"]},
                ]
            ),
            hide_index=True,
            width="stretch",
        )
        st.link_button(
            "Apri bivacco in Google Maps",
            "https://www.google.com/maps/search/?api=1"
            f"&query={bivacco['lat']},{bivacco['lon']}",
        )


main()
