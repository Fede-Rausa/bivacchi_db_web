-- 0002 — Sopralluoghi e partecipanti
-- Creato il 1 gennaio 2027 su richiesta dell'utente.
-- Un sopralluogo riguarda un bivacco e ha uno o piu' partecipanti.
-- RLS non attiva, come il resto del progetto: i permessi sono quelli delle
-- altre tabelle (anon, authenticated, service_role).

create table if not exists public.utenti (
    id bigint generated always as identity primary key,
    nome text not null unique
);

create table if not exists public.sopralluoghi (
    id bigint generated always as identity primary key,
    data date not null,
    bivacco_id bigint not null references public.bivacchi(id) on delete cascade,
    note text,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists public.sopralluogo_utenti (
    sopralluogo_id bigint not null references public.sopralluoghi(id) on delete cascade,
    utente_id bigint not null references public.utenti(id) on delete cascade,
    primary key (sopralluogo_id, utente_id)
);

create index if not exists idx_sopralluoghi_bivacco on public.sopralluoghi (bivacco_id);
create index if not exists idx_sopralluoghi_data on public.sopralluoghi (data desc);
create index if not exists idx_sopralluogo_utenti_utente on public.sopralluogo_utenti (utente_id);

create trigger trg_sopralluoghi_updated_at
before update on public.sopralluoghi
for each row execute function public.set_updated_at();

-- Permessi coerenti con le tabelle esistenti del progetto.
grant select, insert, update, delete, truncate, references, trigger
    on public.utenti, public.sopralluoghi, public.sopralluogo_utenti
    to anon, authenticated, service_role;

grant usage, select
    on all sequences in schema public
    to anon, authenticated, service_role;
