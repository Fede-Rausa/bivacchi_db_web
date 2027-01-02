"""Pagina Dati — KPI, visual e esplorazione delle tabelle."""

from __future__ import annotations

import streamlit as st

from db.intro import bootstrap

st.set_page_config(page_title="Dati", page_icon="📊", layout="wide")
bootstrap()

# Import pesanti solo dopo il bootstrap: il CSS che nasconde l'app deve essere
# il primo frammento che il browser riceve, altrimenti l'interfaccia si vede
# disegnarsi sotto la tendina.
import altair as alt  # noqa: E402
import pandas as pd  # noqa: E402

from db import queries  # noqa: E402
from db.geo import coordinate_formats  # noqa: E402
from db.queries import DatabaseError  # noqa: E402
from db.ui_utils import connection_banner, format_quota, init_session_state, render_logo  # noqa: E402

render_logo()

TABLES = {
    "Bivacchi": "bivacchi",
    "Parcheggi": "parcheggi",
    "Accessori": "oggetti",
    "Collegamenti bivacco–parcheggio": "bivacco_parcheggio",
}


def render_kpis(
    bivacchi: pd.DataFrame, parcheggi: pd.DataFrame, accessori: pd.DataFrame
) -> None:
    """Riga di KPI principali."""
    if bivacchi.empty:
        st.info("Nessun bivacco nel database: i KPI verranno mostrati quando ci sono dati.")
        return

    quotas = pd.to_numeric(bivacchi["quota"], errors="coerce").dropna()
    stufe = int(bivacchi["stufa_presente"].fillna(False).astype(bool).sum())

    first_row = st.columns(3)
    first_row[0].metric("Bivacchi", len(bivacchi))
    first_row[1].metric("Parcheggi", len(parcheggi))
    first_row[2].metric("Accessori", len(accessori))
    second_row = st.columns(2)
    second_row[0].metric(
        "Quota media", format_quota(round(quotas.mean()) if not quotas.empty else None)
    )
    second_row[1].metric("Con stufa", f"{stufe} / {len(bivacchi)}")


def render_quota_chart(bivacchi: pd.DataFrame) -> None:
    """Istogramma delle quote dei bivacchi."""
    data = bivacchi[["nome", "quota"]].copy()
    data["quota"] = pd.to_numeric(data["quota"], errors="coerce")
    data = data.dropna()
    if data.empty:
        st.caption("Nessuna quota registrata.")
        return
    chart = (
        alt.Chart(data)
        .mark_bar()
        .encode(
            x=alt.X("quota:Q", title="Quota (m)"),
            y=alt.Y("nome:N", sort="-x", title="Bivacco"),
            color=alt.Color("quota:Q", scale=alt.Scale(scheme="greens"), legend=None),
            tooltip=["nome", "quota"],
        )
        .properties(height=max(280, 36 * len(data)))
    )
    st.altair_chart(chart, width="stretch")


def render_accessory_charts(accessori: pd.DataFrame) -> None:
    """Grafici sugli accessori per categoria e bivacco."""
    if accessori.empty:
        st.caption("Nessun accessorio registrato.")
        return

    left, right = st.columns(2, gap="large")

    with left:
        st.markdown("**Accessori per categoria**")
        by_cat = (
            accessori.assign(categoria=accessori["categoria"].fillna("senza categoria"))
            .groupby("categoria", as_index=False)["quantita"]
            .sum()
        )
        chart = (
            alt.Chart(by_cat)
            .mark_arc()
            .encode(theta="quantita:Q", color="categoria:N", tooltip=["categoria", "quantita"])
            .properties(height=280)
        )
        st.altair_chart(chart, width="stretch")

    with right:
        st.markdown("**Accessori per bivacco**")
        bivacchi = pd.DataFrame(queries.fetch_bivacchi())
        names = dict(zip(bivacchi["id"], bivacchi["nome"])) if not bivacchi.empty else {}
        by_bivacco = (
            accessori.assign(bivacco=accessori["bivacco_id"].map(names))
            .groupby("bivacco", as_index=False)["quantita"]
            .sum()
        )
        chart = (
            alt.Chart(by_bivacco)
            .mark_bar()
            .encode(
                x=alt.X("quantita:Q", title="Quantità"),
                y=alt.Y("bivacco:N", sort="-x", title="Bivacco"),
                tooltip=["bivacco", "quantita"],
            )
            .properties(height=max(280, 36 * len(by_bivacco)))
        )
        st.altair_chart(chart, width="stretch")


def render_parking_statistics(links: list[dict]) -> None:
    """Mostra statistiche da tabella e boxplot delle distanze associate."""
    links_df = pd.DataFrame(links)
    if links_df.empty:
        st.info("Non ci sono collegamenti tra bivacchi e parcheggi.")
        return

    summaries = []
    for label, column, decimals in (
        ("Sviluppo (km)", "sviluppo_km", 2),
        ("Dislivello (m)", "dislivello_m", 0),
        ("Durata percorrenza (min)", "tempo_percorrenza_min", 1),
    ):
        values = pd.to_numeric(
            links_df.get(column, pd.Series(dtype="float64")), errors="coerce"
        ).dropna()
        if values.empty:
            summaries.append(
                {
                    "Misura": label,
                    "Minimo": "—",
                    "Massimo": "—",
                    "Media": "—",
                    "Mediana": "—",
                    "Valori": 0,
                }
            )
            continue
        summaries.append(
            {
                "Misura": label,
                "Minimo": f"{values.min():.{decimals}f}",
                "Massimo": f"{values.max():.{decimals}f}",
                "Media": f"{values.mean():.{decimals}f}",
                "Mediana": f"{values.median():.{decimals}f}",
                "Valori": len(values),
            }
        )

    statistics_col, chart_col = st.columns([1.3, 1], gap="large")
    with statistics_col:
        st.markdown("**Statistiche descrittive**")
        st.dataframe(
            pd.DataFrame(summaries),
            hide_index=True,
            width="stretch",
            alt="Valori minimi, massimi, medi e mediani di sviluppi, dislivelli e durate",
        )

    with chart_col:
        st.markdown("**Distribuzione degli sviluppi**")
        distances = pd.to_numeric(
            links_df.get("sviluppo_km", pd.Series(dtype="float64")),
            errors="coerce",
        ).dropna()
        if distances.empty:
            st.caption("Nessuno sviluppo registrato per i collegamenti.")
            return
        chart_data = pd.DataFrame(
            {
                "Collegamento": ["Parcheggi associati"] * len(distances),
                "Sviluppo (km)": distances,
            }
        )
        chart = (
            alt.Chart(chart_data)
            .mark_boxplot(extent="min-max")
            .encode(
                x=alt.X(
                    "Collegamento:N",
                    title=None,
                    axis=alt.Axis(labels=False, ticks=False),
                ),
                y=alt.Y("Sviluppo (km):Q", title="Sviluppo (km)"),
                tooltip=[
                    "Collegamento:N",
                    alt.Tooltip("Sviluppo (km):Q", format=".2f"),
                ],
            )
            .properties(height=280)
        )
        st.altair_chart(
            chart,
            width="stretch",
            alt="Distribuzione degli sviluppi dei sentieri tra bivacchi e parcheggi",
        )


def render_table_explorer() -> None:
    """Consente di esplorare le tabelle grezze del database."""
    st.subheader("Esplora le tabelle")
    choice = st.selectbox("Tabella", options=list(TABLES))
    try:
        if TABLES[choice] == "bivacchi":
            df = pd.DataFrame(queries.fetch_bivacchi())
        elif TABLES[choice] == "parcheggi":
            df = pd.DataFrame(queries.fetch_parcheggi())
        elif TABLES[choice] == "oggetti":
            df = pd.DataFrame(queries.fetch_oggetti())
        else:
            df = pd.DataFrame(queries.fetch_links())
            if not df.empty:
                tracce = queries.fetch_tracce()
                df["Traccia GPX"] = [
                    "sì" if tracce.get((int(row.bivacco_id), int(row.parcheggio_id)))
                    else "—"
                    for row in df.itertuples()
                ]
    except DatabaseError as exc:
        st.error(f"⚠️ {exc}")
        return

    if df.empty:
        st.info("Tabella vuota.")
        return

    if {"lat", "lon"}.issubset(df.columns):
        coords = df.apply(
            lambda row: coordinate_formats(float(row["lat"]), float(row["lon"])),
            axis=1,
        )
        df["WGS84"] = coords.map(lambda formats: formats["WGS84"])
        df["DMM"] = coords.map(lambda formats: formats["DMM"])
        df["DMS"] = coords.map(lambda formats: formats["DMS"])

    st.dataframe(df, hide_index=True, width="stretch")
    st.download_button(
        "⬇️ Esporta CSV",
        data=df.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"{TABLES[choice]}.csv",
        mime="text/csv",
        key=f"csv_{TABLES[choice]}",
    )


def main() -> None:
    """Entry point della pagina dati."""
    init_session_state({"selected": None})

    st.title("📊 Dati & KPI")
    st.caption("Sintesi dei dati di bivacchi, parcheggi e accessori.")

    if not connection_banner():
        return

    section_columns = st.columns(5)
    show_kpis = section_columns[0].toggle(
        "Mostra KPI", value=False, key="data_show_kpis"
    )
    show_quotas = section_columns[1].toggle(
        "Mostra quote", value=False, key="data_show_quotas"
    )
    show_accessories = section_columns[2].toggle(
        "Mostra accessori", value=False, key="data_show_accessories"
    )
    show_parking_statistics = section_columns[3].toggle(
        "Sviluppi e tempi",
        value=False,
        key="data_show_parking_statistics",
        help="Mostra minimi, massimi, media, mediana e boxplot dei collegamenti.",
    )
    show_tables = section_columns[4].toggle(
        "Mostra tabelle", value=True, key="data_show_tables"
    )

    parking_links: list[dict] | None = None
    try:
        bivacchi = pd.DataFrame(queries.fetch_bivacchi())
        parcheggi = pd.DataFrame(queries.fetch_parcheggi())
        accessori = pd.DataFrame(queries.fetch_oggetti())
        if show_parking_statistics:
            parking_links = queries.fetch_links()
    except DatabaseError as exc:
        st.error(f"⚠️ {exc}")
        return

    if show_kpis:
        render_kpis(bivacchi, parcheggi, accessori)
        st.divider()

    if show_quotas:
        st.markdown("**Quote dei bivacchi**")
        if not bivacchi.empty:
            render_quota_chart(bivacchi)
        else:
            st.caption("Nessuna quota disponibile.")
        st.divider()

    if show_accessories:
        st.markdown("**Distribuzione accessori**")
        render_accessory_charts(accessori)
        st.divider()

    if show_parking_statistics:
        st.subheader("Sentieri dai parcheggi")
        render_parking_statistics(parking_links or [])

    if show_tables:
        render_table_explorer()


main()
