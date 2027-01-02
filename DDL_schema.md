
-- BIVACCHI
create table bivacchi (
  id bigint generated always as identity primary key,
  nome text not null,
  lat double precision not null check (lat between -90 and 90),
  lon double precision not null check (lon between -180 and 180),
  quota integer,
  posti_letto integer check (posti_letto is null or posti_letto >= 0),
  descrizione text,
  stufa_presente boolean default false,
  link_utile text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- PARCHEGGI
create table parcheggi (
  id bigint generated always as identity primary key,
  nome text not null,
  lat double precision not null check (lat between -90 and 90),
  lon double precision not null check (lon between -180 and 180),
  descrizione text,
  posti_auto integer,
  created_at timestamptz not null default now()
);

-- TABELLA PONTE bivacchi <-> parcheggi (molti-a-molti)
create table bivacco_parcheggio (
  bivacco_id bigint not null references bivacchi(id) on delete cascade,
  parcheggio_id bigint not null references parcheggi(id) on delete cascade,
  sviluppo_km numeric(5,2),
  tempo_percorrenza_min integer,
  dislivello_m integer,
  traccia_gpx text,
  primary key (bivacco_id, parcheggio_id)
);

-- OGGETTI presenti in un bivacco (1 bivacco -> N oggetti)
create table oggetti (
  id bigint generated always as identity primary key,
  bivacco_id bigint not null references bivacchi(id) on delete cascade,
  nome text not null,
  quantita integer default 1,
  categoria text,
  note text,
  created_at timestamptz not null default now()
);

-- Indici sulle foreign key (utili per i join frequenti)
create index idx_bp_parcheggio on bivacco_parcheggio (parcheggio_id);
create index idx_oggetti_bivacco on oggetti (bivacco_id);

-- Trigger per aggiornare updated_at automaticamente
create or replace function set_updated_at()
returns trigger as $$
begin
  new.updated_at = now();
  return new;
end;
$$ language plpgsql;

create trigger trg_bivacchi_updated_at
before update on bivacchi
for each row execute function set_updated_at();