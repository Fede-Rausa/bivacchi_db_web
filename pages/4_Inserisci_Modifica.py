"""Pagina protetta per inserire, modificare ed eliminare i dati."""

from __future__ import annotations

import hmac
import os
import re
from datetime import date
from typing import Any

import streamlit as st

from db.intro import bootstrap

st.set_page_config(page_title="Inserisci / Modifica", page_icon="🛠️", layout="wide")
bootstrap()

# Import pesanti solo dopo il bootstrap: il CSS che nasconde l'app deve essere
# il primo frammento che il browser riceve, altrimenti l'interfaccia si vede
# disegnarsi sotto la tendina.
from db import gpx  # noqa: E402
from db import queries  # noqa: E402
from db import sopralluoghi as sopralluoghi_db  # noqa: E402
from db.queries import DatabaseError  # noqa: E402
from db.supabase_client import load_local_dotenv  # noqa: E402
from db.ui_utils import connection_banner, init_session_state, render_logo  # noqa: E402

render_logo()

AUTH_KEY = "admin_authenticated"
FLASH_KEY = "admin_flash"


def flash(message: str) -> None:
    """Accoda un messaggio da mostrare dopo il prossimo rerun."""
    st.session_state[FLASH_KEY] = message


def render_flash() -> None:
    """Mostra e consuma l'eventuale messaggio flash."""
    message = st.session_state.pop(FLASH_KEY, None)
    if message:
        st.success(message)


def _admin_password() -> str | None:
    """Legge la password amministrativa da ``st.secrets`` o dall'ambiente."""
    load_local_dotenv()
    try:
        value = st.secrets.get("ADMIN_PASSWORD")
    except Exception:
        value = None
    if isinstance(value, str) and value:
        return value
    return os.environ.get("ADMIN_PASSWORD") or None


def require_login() -> bool:
    """Mostra il form di accesso e sblocca la pagina dopo la verifica."""
    if st.session_state.get(AUTH_KEY):
        return True

    password = _admin_password()
    if not password:
        st.error(
            "⚠️ Password amministrativa non configurata: aggiungi "
            "`ADMIN_PASSWORD` in `.streamlit/secrets.toml` (locale) o nella "
            "sezione Secrets di Streamlit Community Cloud."
        )
        return False

    st.title("🔒 Area riservata")
    st.caption("Inserisci la password per gestire bivacchi, parcheggi e accessori.")
    with st.form("login_form"):
        entered = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Accedi", type="primary")
    if submitted:
        if hmac.compare_digest(entered.encode(), password.encode()):
            st.session_state[AUTH_KEY] = True
            st.rerun()
        else:
            st.error("Password errata.")
    return False


def _show_db_error(exc: Exception) -> None:
    st.error(f"⚠️ {exc}")


# --------------------------------------------------------------------------
# Bivacchi
# --------------------------------------------------------------------------


def _parcheggi_selector(bivacco_id: int | None) -> None:
    """Gestisce i collegamenti bivacco-parcheggio per un bivacco esistente."""
    parcheggi = queries.fetch_parcheggi()
    if not parcheggi:
        st.caption("Nessun parcheggio disponibile: creane uno nella scheda Parcheggi.")
        return

    links = {link["parcheggio_id"]: link for link in queries.fetch_links()}
    current_links = {
        pid: link for pid, link in links.items() if link["bivacco_id"] == bivacco_id
    }
    tracce = queries.fetch_tracce_bivacco(bivacco_id) if bivacco_id is not None else {}
    options = {p["id"]: p["nome"] for p in parcheggi}

    selected_ids = st.multiselect(
        "Parcheggi collegati",
        options=list(options),
        default=[pid for pid in current_links if pid in options],
        format_func=lambda pid: options[pid],
        key=f"bp_select_{bivacco_id}",
        # Nessun "Select all": un clic solo collegherebbe tutti i parcheggi al
        # bivacco. La selezione multipla normale resta, si scelgono a uno a uno.
        select_all=False,
    )

    details: dict[int, dict[str, Any]] = {}
    for pid in selected_ids:
        link = current_links.get(pid, {})
        cols = st.columns(3)
        details[pid] = {
            "sviluppo_km": cols[0].text_input(
                f"Sviluppo per {options[pid]} (km)",
                value="" if link.get("sviluppo_km") is None else str(link["sviluppo_km"]),
                key=f"bp_dist_{bivacco_id}_{pid}",
            ),
            "dislivello_m": cols[1].text_input(
                f"Dislivello per {options[pid]} (m)",
                value=""
                if link.get("dislivello_m") is None
                else str(link["dislivello_m"]),
                key=f"bp_gain_{bivacco_id}_{pid}",
            ),
            "tempo_percorrenza_min": cols[2].text_input(
                f"Tempo per {options[pid]} (min)",
                value=""
                if link.get("tempo_percorrenza_min") is None
                else str(link["tempo_percorrenza_min"]),
                key=f"bp_time_{bivacco_id}_{pid}",
            ),
        }
        testo_attuale = tracce.get(pid)
        stato = (
            f"presente ({gpx.riassunto_traccia(testo_attuale)})"
            if testo_attuale
            else "nessuna"
        )
        with st.expander(f"🥾 Traccia GPX per {options[pid]} — {stato}"):
            if testo_attuale:
                st.caption(
                    "La traccia attuale resta se non tocchi niente qui sotto. "
                    "Il dislivello si ricava dalla traccia quando il campo è vuoto."
                )
            nuovo = st.text_area(
                "Incolla il contenuto del file GPX",
                value="",
                height=120,
                placeholder="<gpx …>…</gpx>",
                key=f"bp_gpx_{bivacco_id}_{pid}",
            )
            if nuovo.strip():
                details[pid]["traccia_gpx"] = nuovo.strip()
                try:
                    dati = gpx.leggi_traccia(nuovo)
                except gpx.TracciaError as exc:
                    st.error(f"Traccia GPX non valida: {exc}")
                else:
                    st.caption(
                        f"Letta: {dati['punti_n']} punti, "
                        f"{dati['sviluppo_km']:.2f} km, +{dati['dislivello_m']} m."
                    )
            if testo_attuale and st.checkbox(
                "Rimuovi la traccia", key=f"bp_gpx_del_{bivacco_id}_{pid}"
            ):
                details[pid]["traccia_gpx"] = ""

    if st.button("💾 Salva collegamenti", key=f"bp_save_{bivacco_id}"):
        try:
            queries.set_bivacco_parcheggi(bivacco_id, selected_ids, details)
            flash("Collegamenti aggiornati.")
            st.rerun()
        except (DatabaseError, ValueError) as exc:
            _show_db_error(exc)


def _bivacco_form(existing: dict[str, Any] | None = None) -> None:
    """Form di creazione/modifica di un bivacco."""
    is_edit = existing is not None
    prefix = f"b_{existing['id']}_" if is_edit else "b_new_"
    current = existing or {}

    with st.form(f"form_bivacco_{prefix}"):
        nome = st.text_input("Nome *", value=current.get("nome", ""))
        cols = st.columns(2)
        lat = cols[0].text_input(
            "Latitudine *",
            value="" if current.get("lat") is None else str(current["lat"]),
            placeholder="es. 46.1234",
        )
        lon = cols[1].text_input(
            "Longitudine *",
            value="" if current.get("lon") is None else str(current["lon"]),
            placeholder="es. 10.5678",
        )
        cols = st.columns(2)
        quota = cols[0].text_input(
            "Quota (m)",
            value="" if current.get("quota") is None else str(current["quota"]),
        )
        posti_letto = cols[1].text_input(
            "Posti letto",
            value=""
            if current.get("posti_letto") is None
            else str(current["posti_letto"]),
            placeholder="es. 12",
            help="Numero di posti letto del bivacco: solo un numero, vuoto se non lo sai.",
        )
        stufa = st.checkbox("Stufa presente", value=bool(current.get("stufa_presente")))
        descrizione = st.text_area("Descrizione", value=current.get("descrizione") or "")
        link_utile = st.text_input(
            "Link utile", value=current.get("link_utile") or "", placeholder="https://..."
        )
        submitted = st.form_submit_button(
            "💾 Salva modifiche" if is_edit else "➕ Crea bivacco", type="primary"
        )

    if submitted:
        payload = {
            "nome": nome,
            "lat": lat,
            "lon": lon,
            "quota": quota,
            "posti_letto": posti_letto,
            "stufa_presente": stufa,
            "descrizione": descrizione,
            "link_utile": link_utile,
        }
        try:
            if is_edit:
                queries.update_bivacco(int(existing["id"]), payload)
                flash(f"Bivacco “{nome}” aggiornato.")
            else:
                queries.create_bivacco(payload)
                flash(f"Bivacco “{nome}” creato.")
            st.rerun()
        except (DatabaseError, ValueError) as exc:
            _show_db_error(exc)


def render_bivacchi_tab() -> None:
    st.subheader("Bivacchi")
    bivacchi = queries.fetch_bivacchi()

    with st.expander("➕ Nuovo bivacco", expanded=not bivacchi):
        _bivacco_form()

    if not bivacchi:
        st.info("Nessun bivacco presente.")
        return

    labels = {b["id"]: f"{b['nome']} (id {b['id']})" for b in bivacchi}
    selected_id = st.selectbox(
        "Seleziona un bivacco da modificare",
        options=list(labels),
        format_func=lambda bid: labels[bid],
        key="admin_bivacco_select",
    )
    bivacco = next(b for b in bivacchi if b["id"] == selected_id)

    _bivacco_form(bivacco)
    _parcheggi_selector(int(selected_id))

    with st.expander("🗑️ Elimina bivacco"):
        st.warning(
            "L'eliminazione rimuove anche gli accessori e i collegamenti "
            "associati. L'operazione non è reversibile."
        )
        confirm = st.text_input(
            f"Scrivi il nome “{bivacco['nome']}” per confermare",
            key=f"del_b_{selected_id}",
        )
        if st.button("Elimina definitivamente", key=f"del_btn_b_{selected_id}"):
            if confirm.strip() == bivacco["nome"]:
                try:
                    queries.delete_bivacco(int(selected_id))
                    flash("Bivacco eliminato.")
                    st.rerun()
                except DatabaseError as exc:
                    _show_db_error(exc)
            else:
                st.error("Il nome inserito non coincide: eliminazione annullata.")


# --------------------------------------------------------------------------
# Parcheggi
# --------------------------------------------------------------------------


def _parcheggio_form(existing: dict[str, Any] | None = None) -> None:
    is_edit = existing is not None
    prefix = f"p_{existing['id']}_" if is_edit else "p_new_"
    current = existing or {}

    with st.form(f"form_parcheggio_{prefix}"):
        nome = st.text_input("Nome *", value=current.get("nome", ""))
        cols = st.columns(2)
        lat = cols[0].text_input(
            "Latitudine *",
            value="" if current.get("lat") is None else str(current["lat"]),
            placeholder="es. 46.1234",
        )
        lon = cols[1].text_input(
            "Longitudine *",
            value="" if current.get("lon") is None else str(current["lon"]),
            placeholder="es. 10.5678",
        )
        posti = st.text_input(
            "Posti auto",
            value="" if current.get("posti_auto") is None else str(current["posti_auto"]),
        )
        descrizione = st.text_area("Descrizione", value=current.get("descrizione") or "")
        submitted = st.form_submit_button(
            "💾 Salva modifiche" if is_edit else "➕ Crea parcheggio", type="primary"
        )

    if submitted:
        payload = {
            "nome": nome,
            "lat": lat,
            "lon": lon,
            "posti_auto": posti,
            "descrizione": descrizione,
        }
        try:
            if is_edit:
                queries.update_parcheggio(int(existing["id"]), payload)
                flash(f"Parcheggio “{nome}” aggiornato.")
            else:
                queries.create_parcheggio(payload)
                flash(f"Parcheggio “{nome}” creato.")
            st.rerun()
        except (DatabaseError, ValueError) as exc:
            _show_db_error(exc)


def render_parcheggi_tab() -> None:
    st.subheader("Parcheggi")
    parcheggi = queries.fetch_parcheggi()

    with st.expander("➕ Nuovo parcheggio", expanded=not parcheggi):
        _parcheggio_form()

    if not parcheggi:
        st.info("Nessun parcheggio presente.")
        return

    labels = {p["id"]: f"{p['nome']} (id {p['id']})" for p in parcheggi}
    selected_id = st.selectbox(
        "Seleziona un parcheggio da modificare",
        options=list(labels),
        format_func=lambda pid: labels[pid],
        key="admin_parcheggio_select",
    )
    parcheggio = next(p for p in parcheggi if p["id"] == selected_id)

    _parcheggio_form(parcheggio)

    with st.expander("🗑️ Elimina parcheggio"):
        st.warning(
            "L'eliminazione rimuove anche i collegamenti con i bivacchi. "
            "L'operazione non è reversibile."
        )
        confirm = st.text_input(
            f"Scrivi il nome “{parcheggio['nome']}” per confermare",
            key=f"del_p_{selected_id}",
        )
        if st.button("Elimina definitivamente", key=f"del_btn_p_{selected_id}"):
            if confirm.strip() == parcheggio["nome"]:
                try:
                    queries.delete_parcheggio(int(selected_id))
                    flash("Parcheggio eliminato.")
                    st.rerun()
                except DatabaseError as exc:
                    _show_db_error(exc)
            else:
                st.error("Il nome inserito non coincide: eliminazione annullata.")


# --------------------------------------------------------------------------
# Accessori
# --------------------------------------------------------------------------


def render_oggetti_tab() -> None:
    st.subheader("Accessori")
    bivacchi = queries.fetch_bivacchi()
    if not bivacchi:
        st.info("Crea prima un bivacco per poter aggiungere accessori.")
        return

    labels = {b["id"]: f"{b['nome']} (id {b['id']})" for b in bivacchi}
    bivacco_id = st.selectbox(
        "Bivacco",
        options=list(labels),
        format_func=lambda bid: labels[bid],
        key="admin_oggetto_bivacco",
    )

    oggetti = queries.oggetti_of_bivacco(int(bivacco_id))
    if oggetti:
        st.dataframe(
            [
                {
                    "Nome": o["nome"],
                    "Quantità": o.get("quantita") if o.get("quantita") is not None else "—",
                    "Categoria": o.get("categoria") or "—",
                    "Note": o.get("note") or "—",
                }
                for o in oggetti
            ],
            hide_index=True,
            width="stretch",
        )
    else:
        st.caption("Nessun accessorio registrato per questo bivacco.")

    with st.form(f"form_oggetto_new_{bivacco_id}"):
        st.markdown("**Aggiungi un accessorio**")
        cols = st.columns(2)
        nome = cols[0].text_input("Nome *")
        quantita = cols[1].text_input("Quantità", value="", placeholder="—")
        categoria = st.text_input("Categoria", placeholder="es. attrezzatura, cibo")
        note = st.text_area("Note")
        submitted = st.form_submit_button("➕ Aggiungi accessorio", type="primary")
    if submitted:
        if queries.is_posti_letto(nome):
            st.warning(
                "«Posti letto» non si aggiunge da qui: l'accessorio si crea da "
                "solo quando compili il campo Posti letto nel form del bivacco."
            )
        else:
            try:
                queries.create_oggetto(
                    {
                        "bivacco_id": bivacco_id,
                        "nome": nome,
                        "quantita": quantita,
                        "categoria": categoria,
                        "note": note,
                    }
                )
                flash(f"Accessorio “{nome}” aggiunto.")
                st.rerun()
            except (DatabaseError, ValueError) as exc:
                _show_db_error(exc)

    if oggetti:
        st.markdown("**Modifica o elimina un accessorio**")
        oggetto_labels = {o["id"]: f"{o['nome']} (id {o['id']})" for o in oggetti}
        oggetto_id = st.selectbox(
            "Accessorio",
            options=list(oggetto_labels),
            format_func=lambda oid: oggetto_labels[oid],
            key=f"admin_oggetto_select_{bivacco_id}",
        )
        oggetto = next(o for o in oggetti if o["id"] == oggetto_id)

        posti_letto = queries.is_posti_letto(oggetto["nome"])
        with st.form(f"form_oggetto_edit_{oggetto_id}"):
            cols = st.columns(2)
            edit_nome = cols[0].text_input(
                "Nome *", value=oggetto["nome"], disabled=posti_letto
            )
            edit_quantita = cols[1].text_input(
                "Quantità",
                value="" if oggetto.get("quantita") is None else str(oggetto["quantita"]),
                placeholder="—",
                disabled=posti_letto,
            )
            if posti_letto:
                cols[1].caption(
                    "Il numero si cambia dal form del bivacco, alla voce "
                    "«Posti letto». Qui puoi modificare la descrizione."
                )
                st.caption(
                    "Nome e quantità sono collegati al campo Posti letto del "
                    "bivacco: si cambiano da lì. Qui restano modificabili la "
                    "categoria e la descrizione."
                )
            edit_categoria = st.text_input(
                "Categoria", value=oggetto.get("categoria") or ""
            )
            edit_note = st.text_area("Note", value=oggetto.get("note") or "")
            saved = st.form_submit_button("💾 Salva modifiche")
        if saved:
            try:
                queries.update_oggetto(
                    int(oggetto_id),
                    {
                        "bivacco_id": bivacco_id,
                        "nome": edit_nome,
                        "quantita": edit_quantita,
                        "categoria": edit_categoria,
                        "note": edit_note,
                    },
                )
                flash("Accessorio aggiornato.")
                st.rerun()
            except (DatabaseError, ValueError) as exc:
                _show_db_error(exc)

        confirm = st.text_input(
            f"Scrivi il nome “{oggetto['nome']}” per confermare l'eliminazione",
            key=f"del_o_{oggetto_id}",
        )
        if st.button("🗑️ Elimina accessorio", key=f"del_btn_o_{oggetto_id}"):
            if confirm.strip() == oggetto["nome"]:
                try:
                    queries.delete_oggetto(int(oggetto_id))
                    flash("Accessorio eliminato.")
                    st.rerun()
                except DatabaseError as exc:
                    _show_db_error(exc)
            else:
                st.error("Il nome inserito non coincide: eliminazione annullata.")


# --------------------------------------------------------------------------
# Sopralluoghi
# --------------------------------------------------------------------------


def _nomi_extra(testo: str) -> list[str]:
    """Divide l'elenco libero di nomi inserito nel form."""
    return [nome.strip() for nome in re.split(r"[,;]", testo) if nome.strip()]


def render_sopralluoghi_tab() -> None:
    st.subheader("Sopralluoghi")
    bivacchi = queries.fetch_bivacchi()
    if not bivacchi:
        st.info("Crea prima un bivacco per poter registrare un sopralluogo.")
        return

    nomi_utenti = {int(u["id"]): str(u["nome"]) for u in queries.fetch_utenti()}
    nomi_bivacco = {int(b["id"]): b["nome"] for b in bivacchi}
    etichette_bivacco = {
        int(b["id"]): f"{b['nome']} (id {b['id']})" for b in bivacchi
    }

    with st.form("form_sopralluogo_new"):
        st.markdown("**Nuovo sopralluogo**")
        colonne = st.columns(2)
        data_sopralluogo = colonne[0].date_input("Data *", value=date.today())
        bivacco_scelto = colonne[1].selectbox(
            "Bivacco *",
            options=list(etichette_bivacco),
            format_func=lambda bid: etichette_bivacco[bid],
        )
        partecipanti = st.multiselect(
            "Partecipanti",
            options=list(nomi_utenti),
            format_func=lambda uid: nomi_utenti[uid],
            placeholder="Scegli i partecipanti",
            help="I nomi restano salvati e si riusano la volta dopo.",
        )
        nuovi_nomi = st.text_input(
            "Aggiungi partecipanti",
            placeholder="nomi separati da virgola, es. Gioele, Fede",
        )
        note = st.text_area("Note")
        creato = st.form_submit_button("➕ Registra sopralluogo", type="primary")

    if creato:
        try:
            nomi = _nomi_extra(nuovi_nomi)
            nuovi = queries.ensure_utenti(nomi) if nomi else {}
            queries.create_sopralluogo(
                {
                    "data": data_sopralluogo,
                    "bivacco_id": bivacco_scelto,
                    "note": note,
                    "utente_ids": list(partecipanti) + list(nuovi.values()),
                }
            )
            flash("Sopralluogo registrato.")
            st.rerun()
        except (DatabaseError, ValueError) as exc:
            _show_db_error(exc)

    sopralluoghi = queries.fetch_sopralluoghi()
    if not sopralluoghi:
        st.caption("Nessun sopralluogo registrato.")
        return

    utenti_per_sopralluogo: dict[int, list[str]] = {}
    for link in queries.fetch_sopralluogo_utenti():
        utenti_per_sopralluogo.setdefault(int(link["sopralluogo_id"]), []).append(
            nomi_utenti.get(int(link["utente_id"]), "utente rimosso")
        )

    st.markdown(f"**Sopralluoghi registrati ({len(sopralluoghi)})**")
    st.dataframe(
        [
            {
                "Data": sopralluoghi_db.data_italiana(riga["data"]),
                "Bivacco": nomi_bivacco.get(int(riga["bivacco_id"]), "—"),
                "Partecipanti": ", ".join(
                    sorted(utenti_per_sopralluogo.get(int(riga["id"]), []))
                )
                or "—",
                "Note": riga.get("note") or "—",
            }
            for riga in sopralluoghi
        ],
        hide_index=True,
        width="stretch",
    )

    etichette_sopralluogo = {
        int(riga["id"]): (
            f"{sopralluoghi_db.data_italiana(riga['data'])} · "
            f"{nomi_bivacco.get(int(riga['bivacco_id']), '—')} (id {riga['id']})"
        )
        for riga in sopralluoghi
    }
    scelto = st.selectbox(
        "Sopralluogo da modificare",
        options=list(etichette_sopralluogo),
        format_func=lambda sid: etichette_sopralluogo[sid],
        key="admin_sopralluogo_select",
    )
    corrente = next(riga for riga in sopralluoghi if int(riga["id"]) == int(scelto))
    nomi_attuali = set(utenti_per_sopralluogo.get(int(scelto), []))
    partecipanti_attuali = [
        uid for uid, nome in nomi_utenti.items() if nome in nomi_attuali
    ]

    with st.form(f"form_sopralluogo_edit_{scelto}"):
        colonne = st.columns(2)
        nuova_data = colonne[0].date_input(
            "Data *",
            value=date.fromisoformat(str(corrente["data"])[:10]),
            key=f"sopr_data_{scelto}",
        )
        opzioni_bivacco = list(etichette_bivacco)
        nuovo_bivacco = colonne[1].selectbox(
            "Bivacco *",
            options=opzioni_bivacco,
            index=opzioni_bivacco.index(int(corrente["bivacco_id"])),
            format_func=lambda bid: etichette_bivacco[bid],
            key=f"sopr_bivacco_{scelto}",
        )
        nuovi_partecipanti = st.multiselect(
            "Partecipanti",
            options=list(nomi_utenti),
            default=partecipanti_attuali,
            format_func=lambda uid: nomi_utenti[uid],
            placeholder="Scegli i partecipanti",
            key=f"sopr_partecipanti_{scelto}",
        )
        aggiunti = st.text_input(
            "Aggiungi partecipanti",
            placeholder="nomi separati da virgola",
            key=f"sopr_aggiunti_{scelto}",
        )
        nuove_note = st.text_area(
            "Note", value=corrente.get("note") or "", key=f"sopr_note_{scelto}"
        )
        salvato = st.form_submit_button("💾 Salva modifiche")
    if salvato:
        try:
            nomi = _nomi_extra(aggiunti)
            nuovi = queries.ensure_utenti(nomi) if nomi else {}
            queries.update_sopralluogo(
                int(scelto),
                {
                    "data": nuova_data,
                    "bivacco_id": nuovo_bivacco,
                    "note": nuove_note,
                    "utente_ids": list(nuovi_partecipanti) + list(nuovi.values()),
                },
            )
            flash("Sopralluogo aggiornato.")
            st.rerun()
        except (DatabaseError, ValueError) as exc:
            _show_db_error(exc)

    with st.expander("🗑️ Elimina sopralluogo"):
        st.warning(
            "L'eliminazione toglie il sopralluogo e i suoi partecipanti. "
            "Gli utenti restano in elenco."
        )
        conferma = st.text_input(
            "Scrivi ELIMINA per confermare", key=f"del_sopr_{scelto}"
        )
        if st.button("Elimina sopralluogo", key=f"del_btn_sopr_{scelto}"):
            if conferma.strip().upper() == "ELIMINA":
                try:
                    queries.delete_sopralluogo(int(scelto))
                    flash("Sopralluogo eliminato.")
                    st.rerun()
                except DatabaseError as exc:
                    _show_db_error(exc)
            else:
                st.error("Scrivi ELIMINA per confermare: eliminazione annullata.")


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------


def main() -> None:
    init_session_state({AUTH_KEY: False, FLASH_KEY: None})

    if not require_login():
        return

    st.title("🛠️ Inserisci / Modifica")
    st.caption("Gestione di bivacchi, parcheggi e accessori.")
    render_flash()

    if st.sidebar.button("Esci"):
        st.session_state[AUTH_KEY] = False
        st.rerun()

    if not connection_banner():
        return

    tabs = st.tabs(
        ["🏔️ Bivacchi", "🅿️ Parcheggi", "🎒 Accessori", "📋 Sopralluoghi"]
    )
    try:
        with tabs[0]:
            render_bivacchi_tab()
        with tabs[1]:
            render_parcheggi_tab()
        with tabs[2]:
            render_oggetti_tab()
        with tabs[3]:
            render_sopralluoghi_tab()
    except DatabaseError as exc:
        _show_db_error(exc)


main()