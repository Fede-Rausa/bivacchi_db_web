# Schema database — Bivacchi Dashboard

Database: PostgreSQL su Supabase. Le entità sono `bivacchi`, `parcheggi` e
`oggetti`, con `bivacco_parcheggio` come tabella ponte molti-a-molti.
I sopralluoghi sono in `sopralluoghi`, con `utenti` e `sopralluogo_utenti` per i
partecipanti (molti-a-molti).

## Diagramma ER

```mermaid
erDiagram
    BIVACCHI ||--o{ OGGETTI : contiene
    BIVACCHI ||--o{ BIVACCO_PARCHEGGIO : collegato
    PARCHEGGI ||--o{ BIVACCO_PARCHEGGIO : collegato
    BIVACCHI ||--o{ SOPRALLUOGHI : visitato
    SOPRALLUOGHI ||--o{ SOPRALLUOGO_UTENTI : ha
    UTENTI ||--o{ SOPRALLUOGO_UTENTI : partecipa

    BIVACCHI {
        bigint id PK
        text nome
        double lat
        double lon
        int quota
        int posti_letto
        text descrizione
        boolean stufa_presente
        text link_utile
        timestamptz created_at
        timestamptz updated_at
    }
    PARCHEGGI {
        bigint id PK
        text nome
        double lat
        double lon
        text descrizione
        int posti_auto
        timestamptz created_at
    }
    BIVACCO_PARCHEGGIO {
        bigint bivacco_id FK
        bigint parcheggio_id FK
        numeric distanza_km
        int tempo_percorrenza_min
    }
    OGGETTI {
        bigint id PK
        bigint bivacco_id FK
        text nome
        int quantita
        text categoria
        text note
    }
    SOPRALLUOGHI {
        bigint id PK
        date data
        bigint bivacco_id FK
        text note
        timestamptz created_at
        timestamptz updated_at
    }
    UTENTI {
        bigint id PK
        text nome
    }
    SOPRALLUOGO_UTENTI {
        bigint sopralluogo_id FK
        bigint utente_id FK
    }
```

## Note di design

- Le chiavi primarie sono `bigint generated always as identity`.
- La chiave primaria composta di `bivacco_parcheggio` è
  `(bivacco_id, parcheggio_id)`.
- `oggetti` è in relazione uno-a-molti con `bivacchi`; ogni oggetto appartiene
  a un solo bivacco.
- `stufa_presente` resta un booleano su `bivacchi` per consentire filtri
  semplici.
- `posti_letto` è un intero nullable su `bivacchi` (vincolo `>= 0` quando
  presente): è un attributo del bivacco. Gli accessori della tabella `oggetti`
  chiamati «Posti letto» sono una cosa separata e restano invariati.
- Le coordinate sono colonne `double precision` (`lat` e `lon`); non
  introdurre PostGIS senza richiesta esplicita.
- Per `bivacchi`, `nome`, `lat` e `lon` sono obbligatori. Gli altri campi
  sono nullable, salvo default o vincoli descritti sotto.

## DDL

```sql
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

create table parcheggi (
  id bigint generated always as identity primary key,
  nome text not null,
  lat double precision not null check (lat between -90 and 90),
  lon double precision not null check (lon between -180 and 180),
  descrizione text,
  posti_auto integer,
  created_at timestamptz not null default now()
);

create table bivacco_parcheggio (
  bivacco_id bigint not null references bivacchi(id) on delete cascade,
  parcheggio_id bigint not null references parcheggi(id) on delete cascade,
  distanza_km numeric(5,2),
  tempo_percorrenza_min integer,
  primary key (bivacco_id, parcheggio_id)
);

create table oggetti (
  id bigint generated always as identity primary key,
  bivacco_id bigint not null references bivacchi(id) on delete cascade,
  nome text not null,
  quantita integer default 1,
  categoria text,
  note text,
  created_at timestamptz not null default now()
);

create index idx_bp_parcheggio on bivacco_parcheggio (parcheggio_id);
create index idx_oggetti_bivacco on oggetti (bivacco_id);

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
```

## Sopralluoghi

Un sopralluogo ha una data, un bivacco e zero o più partecipanti; i partecipanti
sono righe di `utenti` riusate nel tempo (nome unico). `sopralluogo_utenti` è la
tabella ponte con chiave primaria `(sopralluogo_id, utente_id)`.

```sql
create table utenti (
  id bigint generated always as identity primary key,
  nome text not null unique
);

create table sopralluoghi (
  id bigint generated always as identity primary key,
  data date not null,
  bivacco_id bigint not null references bivacchi(id) on delete cascade,
  note text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table sopralluogo_utenti (
  sopralluogo_id bigint not null references sopralluoghi(id) on delete cascade,
  utente_id bigint not null references utenti(id) on delete cascade,
  primary key (sopralluogo_id, utente_id)
);

create index idx_sopralluoghi_bivacco on sopralluoghi (bivacco_id);
create index idx_sopralluoghi_data on sopralluoghi (data desc);
create index idx_sopralluogo_utenti_utente on sopralluogo_utenti (utente_id);
```

Le migrazioni sono in `supabase/migrations/` (`0001_schema_iniziale.sql` per lo
schema esistente, `0002_sopralluoghi.sql` per queste tre tabelle,
`0003_posti_letto.sql` per la colonna `bivacchi.posti_letto`).

## Sicurezza e RLS

L'app Streamlit accede a Supabase dal server usando il client configurato in
`db/supabase_client.py`. Non esporre mai credenziali privilegiate al browser.
Le chiavi privilegiate bypassano le policy RLS: conserva la protezione della
pagina di modifica e non usare tali chiavi in codice client.

Se in futuro si abilita l'accesso diretto con una chiave pubblica, abilita
RLS e definisci policy minime per le operazioni richieste. Non aggiungere
policy pubbliche di scrittura senza una richiesta e una valutazione
esplicite.
