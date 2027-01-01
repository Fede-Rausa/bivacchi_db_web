"""Componenti condivisi: mappa e pannelli di dettaglio."""

from __future__ import annotations

from html import escape
from math import isfinite
from typing import Any

import folium
import pandas as pd
import streamlit as st

from db import queries
from db import sopralluoghi as sopralluoghi_db
from db.geo import add_base_layer, coordinate_formats
from db.ui_utils import format_posti_letto, format_quota

DEFAULT_CENTER = (46.0, 9.9)
DEFAULT_ZOOM = 8

# Colore dei marker quando la visualizzazione dei sopralluoghi e' spenta:
# e' il colore storico dei bivacchi, prima dei sopralluoghi.
COLORE_STANDARD = "#43a047"
BORDO_STANDARD = "#1b5e20"


def _escape_tooltip_value(value: Any) -> str:
    """Escapes text for both HTML and Folium's JavaScript template literal."""
    return (
        escape(str(value))
        .replace("`", "&#96;")
        .replace("$", "&#36;")
        .replace("\\", "&#92;")
    )


def set_selection(kind: str, element_id: int, key: str = "selected") -> None:
    """Imposta la selezione condivisa ``{"kind", "id"}``."""
    current = st.session_state.get(key)
    if current and current.get("kind") == kind and current.get("id") == element_id:
        return
    st.session_state[key] = {"kind": kind, "id": int(element_id)}


def selection_from_click(
    info: dict[str, Any] | None,
    bivacchi: list[dict[str, Any]],
    parcheggi: list[dict[str, Any]],
    key: str = "selected",
) -> None:
    """Aggiorna la selezione in base al punto più vicino al click."""
    if not isinstance(info, dict):
        return
    lat = info.get("lat")
    lon = info.get("lng")
    if lat is None or lon is None:
        return

    best: tuple[float, str, int] | None = None
    for kind, rows in (("bivacco", bivacchi), ("parcheggio", parcheggi)):
        for row in rows:
            dist = (row["lat"] - float(lat)) ** 2 + (row["lon"] - float(lon)) ** 2
            if best is None or dist < best[0]:
                best = (dist, kind, int(row["id"]))

    if best is not None and best[0] <= 0.0002:
        set_selection(best[1], best[2], key)


def _format_link_measure(value: Any, unit: str) -> str:
    """Formats a stored parking-link value, showing missing values explicitly."""
    try:
        numeric_value = float(value)
    except (TypeError, ValueError):
        return "non registrata"
    if not isfinite(numeric_value):
        return "non registrata"
    formatted = f"{numeric_value:.2f}" if unit == "km" else f"{numeric_value:g}"
    return f"{formatted} {unit}"


def _scurisci(colore: str, fattore: float = 0.62) -> str:
    """Scurisce un colore esadecimale, per il bordo del marker."""
    valore = (colore or "").lstrip("#")
    if len(valore) != 6:
        return "#424242"
    try:
        rosso, verde, blu = (int(valore[i : i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return "#424242"
    return "#%02x%02x%02x" % (
        int(rosso * fattore),
        int(verde * fattore),
        int(blu * fattore),
    )


def build_map(
    bivacchi: list[dict[str, Any]],
    parcheggi: list[dict[str, Any]],
    selected: dict[str, Any] | None,
    provider: str = "OpenStreetMap",
    *,
    object_counts: dict[int, int] | None = None,
    parking_counts: dict[int, int] | None = None,
    parking_links: list[dict[str, Any]] | None = None,
    show_associated_parking_links: bool = False,
    riepilogo_sopralluoghi: dict[int, dict[str, Any]] | None = None,
    mostra_sopralluoghi: bool = True,
    colore_con_sopralluogo: str = "#43a047",
    colore_senza_sopralluogo: str = "#9e9e9e",
    utente_filtrato: int | None = None,
    colore_partecipante: str = "#1e88e5",
) -> folium.Map:
    """Costruisce la mappa con il provider scelto e marker per tipo.

    I bivacchi con almeno un sopralluogo hanno il colore scelto per "con
    sopralluogo", gli altri quello per "senza". Quando è scelto un
    partecipante, i bivacchi visitati da lui prendono il colore del
    partecipante; la selezione resta rossa.

    Con ``mostra_sopralluoghi=False`` i marker tornano tutti al colore
    standard e i colori dei sopralluoghi non vengono applicati.
    """
    object_counts = object_counts or {}
    parking_counts = parking_counts or {}
    riepilogo_sopralluoghi = riepilogo_sopralluoghi or {}
    points = [(b["lat"], b["lon"]) for b in bivacchi] + [
        (p["lat"], p["lon"]) for p in parcheggi
    ]
    if points:
        center = (
            sum(p[0] for p in points) / len(points),
            sum(p[1] for p in points) / len(points),
        )
    else:
        center = DEFAULT_CENTER

    m = folium.Map(
        location=list(center),
        zoom_start=DEFAULT_ZOOM,
        tiles=None,
        control_scale=True,
    )
    add_base_layer(m, provider)

    if show_associated_parking_links:
        bivacchi_by_id = {int(row["id"]): row for row in bivacchi}
        parcheggi_by_id = {int(row["id"]): row for row in parcheggi}
        for link in parking_links or []:
            bivacco = bivacchi_by_id.get(int(link["bivacco_id"]))
            parcheggio = parcheggi_by_id.get(int(link["parcheggio_id"]))
            if bivacco is None or parcheggio is None:
                continue
            tooltip = folium.Tooltip(
                "<b>"
                + _escape_tooltip_value(bivacco["nome"])
                + "</b><br>Parcheggio: "
                + _escape_tooltip_value(parcheggio["nome"])
                + "<br>Distanza registrata: "
                + _format_link_measure(link.get("distanza_km"), "km")
                + "<br>Tempo di percorrenza: "
                + _format_link_measure(link.get("tempo_percorrenza_min"), "min"),
                sticky=True,
            )
            folium.PolyLine(
                locations=[
                    [parcheggio["lat"], parcheggio["lon"]],
                    [bivacco["lat"], bivacco["lon"]],
                ],
                color="#f4511e",
                weight=3,
                opacity=0.85,
                tooltip=tooltip,
            ).add_to(m)

    for row in parcheggi:
        is_sel = (
            bool(selected)
            and selected["kind"] == "parcheggio"
            and selected["id"] == row["id"]
        )
        icon = folium.Icon(color="blue" if not is_sel else "green", icon="car", prefix="fa")
        popup = folium.Popup(
            f"<b>🅿️ {row['nome']}</b><br>"
            f"{('Posti: %s · ' % row['posti_auto']) if row.get('posti_auto') else ''}"
            f"{row.get('descrizione') or ''}",
            max_width=320,
        )
        folium.Marker(
            location=[row["lat"], row["lon"]],
            popup=popup,
            tooltip=f"Parcheggio {row['nome']}",
            icon=icon,
        ).add_to(m)

    for row in bivacchi:
        is_sel = (
            bool(selected)
            and selected["kind"] == "bivacco"
            and selected["id"] == row["id"]
        )
        label = _escape_tooltip_value(row["nome"])
        stufa = "presente" if row.get("stufa_presente") else "assente"
        num_parcheggi = parking_counts.get(int(row["id"]), 0)
        num_accessori = object_counts.get(int(row["id"]), 0)
        voce = sopralluoghi_db.voce_bivacco(riepilogo_sopralluoghi, row["id"])
        testo_sopralluoghi = _escape_tooltip_value(
            sopralluoghi_db.descrizione_sopralluoghi(voce)
        )
        if not mostra_sopralluoghi:
            colore_marker = COLORE_STANDARD
            bordo_marker = BORDO_STANDARD
        elif utente_filtrato is not None and int(utente_filtrato) in voce.get("utenti", set()):
            colore_marker = colore_partecipante
            bordo_marker = _scurisci(colore_marker)
        elif voce.get("numero"):
            colore_marker = colore_con_sopralluogo
            bordo_marker = _scurisci(colore_marker)
        else:
            colore_marker = colore_senza_sopralluogo
            bordo_marker = _scurisci(colore_marker)
        posti_letto = format_posti_letto(row.get("posti_letto"))
        popup = folium.Popup(
            f"<b>🏔️ {label}</b><br>"
            f"Quota: {format_quota(row.get('quota'))}<br>"
            f"Posti letto: {posti_letto}<br>"
            f"Stufa: {stufa}<br>"
            f"Parcheggi collegati: {num_parcheggi}<br>"
            f"Accessori: {num_accessori}<br>"
            f"Sopralluoghi: {testo_sopralluoghi}<br>"
            f"{_escape_tooltip_value(row.get('descrizione') or '')}",
            max_width=320,
        )
        folium.CircleMarker(
            location=[row["lat"], row["lon"]],
            radius=10 if is_sel else 7,
            color="#d32f2f" if is_sel else bordo_marker,
            weight=3 if is_sel else 2,
            fill=True,
            fill_color="#ef5350" if is_sel else colore_marker,
            fill_opacity=0.85,
            popup=popup,
            tooltip=folium.Tooltip(
                f"<b>🏔️ {label}</b><br>"
                f"Quota: {format_quota(row.get('quota'))}<br>"
                f"Posti letto: {posti_letto}<br>"
                f"Stufa: {stufa}<br>"
                f"Parcheggi collegati: {num_parcheggi}<br>"
                f"Accessori: {num_accessori}<br>"
                f"Sopralluoghi: {testo_sopralluoghi}",
                sticky=True,
            ),
        ).add_to(m)

    return m


def render_coordinate_table(lat: float, lon: float) -> None:
    """Mostra le coordinate nei formati WGS84, DMM e DMS."""
    formats = coordinate_formats(lat, lon)
    st.markdown("**Coordinate**", help="Codifica calcolata automaticamente da lat/lon")
    st.dataframe(
        pd.DataFrame(
            {
                "Formato": ["WGS84 decimale", "Gradi/minuti (DMM)", "Gradi/min/sec (DMS)"],
                "Valore": [formats["WGS84"], formats["DMM"], formats["DMS"]],
            }
        ),
        hide_index=True,
        width="stretch",
    )


def render_bivacco_detail(bivacco: dict[str, Any], key: str = "selected") -> None:
    """Dettaglio di un bivacco: dati, coordinate, accessori e parcheggi."""
    st.subheader(f"🏔️ {bivacco['nome']}")
    st.caption(f"Bivacco · id {bivacco['id']}")

    cols = st.columns(3)
    cols[0].metric("Quota", format_quota(bivacco.get("quota")))
    cols[1].metric("Posti letto", format_posti_letto(bivacco.get("posti_letto")))
    cols[2].metric("Stufa", "presente" if bivacco.get("stufa_presente") else "assente")

    if bivacco.get("descrizione"):
        st.markdown("**Descrizione**")
        st.write(bivacco["descrizione"])

    render_coordinate_table(bivacco["lat"], bivacco["lon"])

    parcheggi = queries.bivacco_parcheggi(bivacco["id"])
    st.markdown(f"**Parcheggi collegati ({len(parcheggi)})**")
    if parcheggi:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Nome": p["nome"],
                        "Distanza (km)": p.get("distanza_km"),
                        "Tempo (min)": p.get("tempo_percorrenza_min"),
                    }
                    for p in parcheggi
                ]
            ),
            hide_index=True,
            width="stretch",
        )
        for p in parcheggi:
            if st.button(f"🅿️ {p['nome']}", key=f"link_p_{p['id']}"):
                set_selection("parcheggio", p["id"], key)
                st.rerun()
    else:
        st.info("Nessun parcheggio collegato.")

    oggetti = queries.oggetti_of_bivacco(bivacco["id"])
    st.markdown(f"**Accessori ({len(oggetti)})**")
    if oggetti:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Nome": o["nome"],
                        "Quantità": o.get("quantita"),
                        "Categoria": o.get("categoria") or "—",
                        "Note": o.get("note") or "—",
                    }
                    for o in oggetti
                ]
            ),
            hide_index=True,
            width="stretch",
        )
    else:
        st.caption("Nessun accessorio registrato.")

    if bivacco.get("link_utile"):
        st.markdown(f"[🔗 Link utile]({bivacco['link_utile']})")

    maps_url = (
        "https://www.google.com/maps/search/?api=1"
        f"&query={bivacco['lat']},{bivacco['lon']}"
    )
    st.link_button("Apri in Google Maps", maps_url)


def render_parcheggio_detail(parcheggio: dict[str, Any], key: str = "selected") -> None:
    """Dettaglio di un parcheggio e dei bivacchi collegati."""
    st.subheader(f"🅿️ {parcheggio['nome']}")
    st.caption(f"Parcheggio · id {parcheggio['id']}")

    if parcheggio.get("posti_auto"):
        st.metric("Posti auto", parcheggio["posti_auto"])
    if parcheggio.get("descrizione"):
        st.write(parcheggio["descrizione"])

    render_coordinate_table(parcheggio["lat"], parcheggio["lon"])

    bivacchi = queries.parcheggio_bivacchi(parcheggio["id"])
    st.markdown(f"**Bivacchi collegati ({len(bivacchi)})**")
    if bivacchi:
        for b in bivacchi:
            dist = b.get("distanza_km")
            tempo = b.get("tempo_percorrenza_min")
            suffix = " · ".join(
                part
                for part in (
                    f"{dist} km" if dist is not None else None,
                    f"{tempo} min" if tempo is not None else None,
                )
                if part
            )
            if st.button(
                f"🏔️ {b['nome']}" + (f" — {suffix}" if suffix else ""),
                key=f"link_b_{b['id']}",
            ):
                set_selection("bivacco", b["id"], key)
                st.rerun()
    else:
        st.info("Nessun bivacco collegato.")

    maps_url = (
        "https://www.google.com/maps/search/?api=1"
        f"&query={parcheggio['lat']},{parcheggio['lon']}"
    )
    st.link_button("Apri in Google Maps", maps_url)


def render_detail(
    bivacchi: list[dict[str, Any]] | None = None,
    parcheggi: list[dict[str, Any]] | None = None,
    key: str = "selected",
) -> None:
    """Mostra il pannello della selezione corrente."""
    selected = st.session_state.get(key)
    if not selected:
        st.info("Seleziona un elemento dalla mappa o dalla tabella per vederne i dettagli.")
        return

    bivacchi = bivacchi if bivacchi is not None else queries.fetch_bivacchi()
    parcheggi = parcheggi if parcheggi is not None else queries.fetch_parcheggi()

    if selected["kind"] == "bivacco":
        bivacco = next((b for b in bivacchi if b["id"] == selected["id"]), None)
        if bivacco is None:
            st.warning("Il bivacco selezionato non è più presente.")
            return
        render_bivacco_detail(bivacco, key)
    else:
        parcheggio = next((p for p in parcheggi if p["id"] == selected["id"]), None)
        if parcheggio is None:
            st.warning("Il parcheggio selezionato non è più presente.")
            return
        render_parcheggio_detail(parcheggio, key)