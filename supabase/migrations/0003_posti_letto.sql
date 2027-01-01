-- 0003 — Posti letto dei bivacchi
-- Creato il 1 gennaio 2027 su richiesta dell'utente.
-- Il numero di posti letto e' un attributo del bivacco.
-- Gli accessori chiamati "Posti letto" nella tabella oggetti restano una cosa
-- separata: questa migrazione non li tocca.

alter table public.bivacchi
    add column if not exists posti_letto integer;

alter table public.bivacchi
    drop constraint if exists bivacchi_posti_letto_check;

alter table public.bivacchi
    add constraint bivacchi_posti_letto_check
    check (posti_letto is null or posti_letto >= 0);

comment on column public.bivacchi.posti_letto is
    'Numero di posti letto dichiarati per il bivacco (null = non indicato).';
