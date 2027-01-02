"""Componenti condivisi: mappa e pannelli di dettaglio.

Le tracce GPX dei sentieri si disegnano qui: ``build_map`` con ``tracce``
e ``build_traccia_map`` per la singola scheda.
"""

from __future__ import annotations

from html import escape
from math import cos, isfinite, log2, radians
from typing import Any

import folium
import pandas as pd
import streamlit as st
from jinja2 import Template

from db import gpx
from db import queries
from db import sopralluoghi as sopralluoghi_db
from db.geo import add_base_layer, coordinate_formats
from db.ui_utils import format_posti_letto, format_quota

DEFAULT_CENTER = (46.0, 9.9)
DEFAULT_ZOOM = 8

#: Stile dei due comandi disegnati sulla mappa: pulsante schermo intero e
#: indicatore del nord. Grandi abbastanza per il dito su un telefono.
_CONTROLLI_CSS = """
.biv-schermo { margin: 10px 10px 6px 0; }
.biv-schermo__bottone {
  display: flex; align-items: center; gap: 6px;
  min-height: 44px; padding: 0 12px;
  background: #ffffff; color: #24362B;
  border: 1px solid #D7DFD3; border-radius: 6px;
  box-shadow: 0 1px 5px rgba(0, 0, 0, 0.35);
  font: 600 14px/1 Arial, Helvetica, sans-serif;
  cursor: pointer;
}
.biv-schermo__bottone:hover { background: #EEF2E8; }
.biv-schermo__bottone:active { background: #DDE6D6; }
.biv-schermo__icona { font-size: 17px; line-height: 1; }
.biv-nord {
  margin: 0 10px 10px 0;
  padding: 5px 9px;
  display: flex; flex-direction: column; align-items: center; gap: 1px;
  background: rgba(255, 255, 255, 0.94); color: #24362B;
  border: 1px solid #D7DFD3; border-radius: 6px;
  box-shadow: 0 1px 5px rgba(0, 0, 0, 0.3);
  font: 700 13px/1 Arial, Helvetica, sans-serif;
}
.biv-nord__punta { font-size: 11px; color: #C62828; }
/* Senza l'API Fullscreen (iPhone) la mappa si allarga dentro il suo riquadro. */
.leaflet-container.biv-schermo-finto { position: fixed; inset: 0; z-index: 9999; }
@media (max-width: 520px) {
  .biv-schermo__bottone { font-size: 13px; padding: 0 10px; }
}
"""

_CONTROLLI_JS = """
{% macro script(this, kwargs) %}
(function () {
  var mappa = {{ this._parent.get_name() }};
  var contenitore = mappa.getContainer();
  var chiediSchermo = contenitore.requestFullscreen || contenitore.webkitRequestFullscreen
      || contenitore.mozRequestFullScreen || contenitore.msRequestFullscreen;
  var lasciaSchermo = document.exitFullscreen || document.webkitExitFullscreen
      || document.mozCancelFullScreen || document.msExitFullscreen;

  function inSchermoIntero() {
    return !!(document.fullscreenElement || document.webkitFullscreenElement
        || document.mozFullScreenElement || document.msFullscreenElement);
  }

  var Schermo = L.Control.extend({
    options: { position: 'topright' },
    onAdd: function () {
      var riquadro = L.DomUtil.create('div', 'biv-schermo');
      var bottone = L.DomUtil.create('button', 'biv-schermo__bottone', riquadro);
      bottone.type = 'button';
      var icona = L.DomUtil.create('span', 'biv-schermo__icona', bottone);
      var testo = L.DomUtil.create('span', 'biv-schermo__testo', bottone);

      function finto() { return riquadro.classList.contains('biv-schermo--finto'); }

      function disegna() {
        var attivo = inSchermoIntero() || finto();
        icona.textContent = attivo ? '\u2715' : '\u26F6';
        testo.textContent = attivo ? 'Esci' : 'Schermo intero';
        bottone.title = attivo
          ? 'Esci dallo schermo intero'
          : 'Porta la mappa a tutto schermo';
        bottone.setAttribute('aria-label', bottone.title);
      }

      function esci() {
        if (inSchermoIntero() && lasciaSchermo) { lasciaSchermo.call(document); }
        riquadro.classList.remove('biv-schermo--finto');
        contenitore.classList.remove('biv-schermo-finto');
        mappa.invalidateSize();
        disegna();
      }

      function attivaFinto() {
        riquadro.classList.add('biv-schermo--finto');
        contenitore.classList.add('biv-schermo-finto');
        mappa.invalidateSize();
        disegna();
      }

      L.DomEvent.on(bottone, 'click', function (evento) {
        L.DomEvent.preventDefault(evento);
        L.DomEvent.stopPropagation(evento);
        if (inSchermoIntero() || finto()) { esci(); return; }
        if (chiediSchermo) {
          var richiesta = chiediSchermo.call(contenitore);
          if (richiesta && richiesta.catch) { richiesta.catch(attivaFinto); }
        } else {
          attivaFinto();
        }
      });

      document.addEventListener('fullscreenchange', function () {
        mappa.invalidateSize();
        disegna();
      });
      document.addEventListener('webkitfullscreenchange', function () {
        mappa.invalidateSize();
        disegna();
      });

      disegna();
      return riquadro;
    }
  });
  mappa.addControl(new Schermo());

  var Nord = L.Control.extend({
    options: { position: 'topright' },
    onAdd: function () {
      var riquadro = L.DomUtil.create('div', 'biv-nord');
      riquadro.title = 'Il nord \u00E8 in alto';
      riquadro.innerHTML = '<span class="biv-nord__lettera">N</span>'
        + '<span class="biv-nord__punta">\u25B2</span>';
      L.DomEvent.disableClickPropagation(riquadro);
      return riquadro;
    }
  });
  mappa.addControl(new Nord());
})();
{% endmacro %}
"""


class _ControlliMappa(folium.MacroElement):
    """Comandi sulla mappa: schermo intero (con uscita) e indicatore del nord.

    Il pulsante cambia etichetta: «Schermo intero» per entrare, «Esci» per
    uscire. Sui browser senza API Fullscreen (Safari su iPhone) il pulsante
    allarga la mappa dentro il suo riquadro invece di restare muto.
    """

    _template = Template(_CONTROLLI_JS)

    def __init__(self) -> None:
        super().__init__()
        self._name = "ControlliMappa"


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
    tracce: dict[tuple[int, int], str] | None = None,
    mostra_tracce: bool = False,
    riepilogo_sopralluoghi: dict[int, dict[str, Any]] | None = None,
    mostra_con_sopralluogo: bool = True,
    mostra_senza_sopralluogo: bool = True,
    mostra_partecipante: bool = True,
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

    I tre gruppi si possono nascondere uno per uno: un bivacco che appartiene
    a un gruppo nascosto non viene disegnato sulla mappa.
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

    # Comandi sulla mappa: pulsante schermo intero con uscita esplicita e
    # indicatore del nord. La mappa dentro la pagina e' gia' larga quanto la
    # colonna (``use_container_width`` in ``pages/1_Mappa.py``); il pulsante
    # serve quando si vuole sfruttare anche lo spazio della barra laterale e
    # dell'intestazione, da PC e da telefono.
    m.get_root().header.add_child(
        folium.Element(f"<style>{_CONTROLLI_CSS}</style>")
    )
    _ControlliMappa().add_to(m)

    if show_associated_parking_links:
        bivacchi_by_id = {int(row["id"]): row for row in bivacchi}
        parcheggi_by_id = {int(row["id"]): row for row in parcheggi}
        tracce = tracce or {}
        for link in parking_links or []:
            bivacco = bivacchi_by_id.get(int(link["bivacco_id"]))
            parcheggio = parcheggi_by_id.get(int(link["parcheggio_id"]))
            if bivacco is None or parcheggio is None:
                continue
            punti = []
            if mostra_tracce:
                punti = gpx.punti_traccia(
                    tracce.get((int(link["bivacco_id"]), int(link["parcheggio_id"])))
                )
            testo = (
                "<b>"
                + _escape_tooltip_value(bivacco["nome"])
                + "</b><br>Parcheggio: "
                + _escape_tooltip_value(parcheggio["nome"])
                + "<br>Sviluppo registrato: "
                + _format_link_measure(link.get("sviluppo_km"), "km")
                + "<br>Dislivello: "
                + _format_link_measure(link.get("dislivello_m"), "m")
                + "<br>Tempo di percorrenza: "
                + _format_link_measure(link.get("tempo_percorrenza_min"), "min")
            )
            if punti:
                testo += f"<br>Traccia GPX: {len(punti)} punti"
            tooltip = folium.Tooltip(testo, sticky=True)
            folium.PolyLine(
                # Con la traccia si disegna il sentiero vero; senza, resta la
                # linea tratteggiata in linea d'aria tra i due punti.
                locations=punti
                if punti
                else [
                    [parcheggio["lat"], parcheggio["lon"]],
                    [bivacco["lat"], bivacco["lon"]],
                ],
                color="#f4511e",
                weight=4 if punti else 3,
                opacity=0.9 if punti else 0.85,
                dash_array=None if punti else "6",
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
        if utente_filtrato is not None and int(utente_filtrato) in voce.get("utenti", set()):
            gruppo = "partecipante"
            colore_marker = colore_partecipante
        elif voce.get("numero"):
            gruppo = "con"
            colore_marker = colore_con_sopralluogo
        else:
            gruppo = "senza"
            colore_marker = colore_senza_sopralluogo
        visibile = {
            "con": mostra_con_sopralluogo,
            "senza": mostra_senza_sopralluogo,
            "partecipante": mostra_partecipante,
        }[gruppo]
        if not visibile:
            continue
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


def _inquadra(
    punti: list[list[float]],
    larghezza_px: int = 760,
    altezza_px: int = 320,
) -> tuple[list[float], int]:
    """Centro e zoom che tengono tutta la traccia dentro la mappa.

    Lo zoom si calcola dalla proiezione di Mercatore invece di usare
    ``fit_bounds``: ``fit_bounds`` dipende dalla dimensione del riquadro al
    momento in cui gira lo script, e in una pagina che sta ancora caricando
    quella dimensione può essere zero, lasciando la mappa al mondo intero.
    """
    lats = [p[0] for p in punti]
    lons = [p[1] for p in punti]
    centro = [(min(lats) + max(lats)) / 2, (min(lons) + max(lons)) / 2]
    lat_span = max(max(lats) - min(lats), 1e-6)
    lon_span = max(max(lons) - min(lons), 1e-6)
    zoom_lon = log2(360 * larghezza_px / (256 * lon_span))
    zoom_lat = log2(
        360 * altezza_px * cos(radians(centro[0])) / (256 * lat_span)
    )
    zoom = int(min(zoom_lon, zoom_lat))
    return centro, max(1, min(17, zoom))


def build_traccia_map(
    bivacco: dict[str, Any],
    parcheggio: dict[str, Any],
    testo: str | None,
    provider: str = "OpenStreetMap",
) -> folium.Map | None:
    """Mappa del solo sentiero parcheggio → bivacco, con i due estremi.

    Ritorna ``None`` se la traccia non si legge: chi chiama mostra un avviso
    invece di una mappa vuota.
    """
    try:
        dati = gpx.leggi_traccia(testo)
    except gpx.TracciaError:
        return None
    punti = dati["punti"]
    centro, zoom = _inquadra(punti)
    m = folium.Map(
        location=centro,
        zoom_start=zoom,
        tiles=None,
        control_scale=True,
    )
    add_base_layer(m, provider)
    folium.PolyLine(
        locations=punti,
        color="#f4511e",
        weight=5,
        opacity=0.9,
        tooltip=folium.Tooltip(
            f"Sentiero: {dati['sviluppo_km']:.2f} km · +{dati['dislivello_m']} m",
            sticky=True,
        ),
    ).add_to(m)
    folium.Marker(
        location=[parcheggio["lat"], parcheggio["lon"]],
        tooltip=f"Partenza: {parcheggio['nome']}",
        icon=folium.Icon(color="blue", icon="car", prefix="fa"),
    ).add_to(m)
    folium.Marker(
        location=[bivacco["lat"], bivacco["lon"]],
        tooltip=f"Arrivo: {bivacco['nome']}",
        icon=folium.Icon(color="green", icon="home", prefix="fa"),
    ).add_to(m)
    return m


def render_traccia(
    testo: str | None,
    bivacco: dict[str, Any],
    parcheggio: dict[str, Any],
    chiave: str,
    provider: str = "OpenStreetMap",
) -> None:
    """Mappa e dati di una traccia GPX, con il pulsante per scaricarla."""
    from streamlit_folium import st_folium

    mappa = build_traccia_map(bivacco, parcheggio, testo, provider)
    if mappa is None:
        st.warning("La traccia GPX di questo collegamento non si legge.")
        return
    st.caption(gpx.riassunto_traccia(testo))
    st_folium(mappa, height=340, use_container_width=True, key=chiave,
              returned_objects=[])
    nome = (
        str(bivacco["nome"]).replace(" ", "_")
        + "__"
        + str(parcheggio["nome"]).replace(" ", "_")
        + ".gpx"
    )
    st.download_button(
        "⬇️ Scarica la traccia GPX",
        data=(testo or "").encode("utf-8"),
        file_name=nome,
        mime="application/gpx+xml",
        key=f"{chiave}_download",
    )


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
        tracce = queries.fetch_tracce_bivacco(bivacco["id"])
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Nome": p["nome"],
                        "Sviluppo (km)": p.get("sviluppo_km"),
                        "Dislivello (m)": p.get("dislivello_m"),
                        "Tempo (min)": p.get("tempo_percorrenza_min"),
                        "Traccia GPX": "sì" if tracce.get(p["id"]) else "—",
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
        for p in parcheggi:
            if not tracce.get(p["id"]):
                continue
            with st.expander(f"🥾 Sentiero da {p['nome']}"):
                render_traccia(
                    tracce[p["id"]],
                    bivacco,
                    p,
                    f"traccia_detail_{bivacco['id']}_{p['id']}",
                )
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
            sviluppo = b.get("sviluppo_km")
            dislivello = b.get("dislivello_m")
            tempo = b.get("tempo_percorrenza_min")
            suffix = " · ".join(
                part
                for part in (
                    f"{sviluppo} km" if sviluppo is not None else None,
                    f"+{dislivello} m" if dislivello is not None else None,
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