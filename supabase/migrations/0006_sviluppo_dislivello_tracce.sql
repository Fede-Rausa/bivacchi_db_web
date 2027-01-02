-- 0006 — Collegamenti: sviluppo, dislivello e traccia GPX
-- Creato il 2 gennaio 2027 su richiesta dell'utente: nella tabella dei
-- collegamenti bivacco-parcheggio la distanza diventa "Sviluppo (km)" e si
-- aggiungono il dislivello e il contenuto della traccia GPX del sentiero.
--
-- ATTENZIONE all'ordine: la rinomina rompe il codice vecchio, che legge
-- ancora distanza_km. Va applicata insieme al deploy del codice aggiornato
-- (stesso merge), non prima. Le due colonne nuove sono additive e innocue.

alter table public.bivacco_parcheggio
    rename column distanza_km to sviluppo_km;

alter table public.bivacco_parcheggio
    add column dislivello_m integer,
    add column traccia_gpx text;

alter table public.bivacco_parcheggio
    add constraint bivacco_parcheggio_dislivello_m_check
    check (dislivello_m is null or dislivello_m >= 0);

comment on column public.bivacco_parcheggio.sviluppo_km is
    'Sviluppo del sentiero parcheggio -> bivacco, in km.';
comment on column public.bivacco_parcheggio.dislivello_m is
    'Dislivello positivo cumulato del sentiero, in metri.';
comment on column public.bivacco_parcheggio.traccia_gpx is
    'Contenuto testuale del file GPX del sentiero, con la quota di ogni punto.';
