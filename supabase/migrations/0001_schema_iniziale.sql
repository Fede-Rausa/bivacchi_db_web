-- 0001 — Schema iniziale del progetto bivacchi_db
-- Ricostruito dal dump del 1 gennaio 2027 (pg_dump 17.12), schema public.
-- Tabelle: bivacchi, parcheggi, bivacco_parcheggio, oggetti.
-- RLS non attiva, come deciso dall'utente; i permessi sono quelli del progetto.
-- Non eseguire su un database che ha gia' queste tabelle.

CREATE FUNCTION public.set_updated_at() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
begin
  new.updated_at = now();
  return new;
end;
$$;





CREATE TABLE public.bivacchi (
    id bigint NOT NULL,
    nome text NOT NULL,
    lat double precision NOT NULL,
    lon double precision NOT NULL,
    quota integer,
    descrizione text,
    stufa_presente boolean DEFAULT false,
    link_utile text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT bivacchi_lat_check CHECK (((lat >= ('-90'::integer)::double precision) AND (lat <= (90)::double precision))),
    CONSTRAINT bivacchi_lon_check CHECK (((lon >= ('-180'::integer)::double precision) AND (lon <= (180)::double precision)))
);



ALTER TABLE public.bivacchi ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.bivacchi_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);



CREATE TABLE public.bivacco_parcheggio (
    bivacco_id bigint NOT NULL,
    parcheggio_id bigint NOT NULL,
    distanza_km numeric(5,2),
    tempo_percorrenza_min integer
);



CREATE TABLE public.oggetti (
    id bigint NOT NULL,
    bivacco_id bigint NOT NULL,
    nome text NOT NULL,
    quantita integer DEFAULT 1,
    categoria text,
    note text,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);



ALTER TABLE public.oggetti ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.oggetti_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);



CREATE TABLE public.parcheggi (
    id bigint NOT NULL,
    nome text NOT NULL,
    lat double precision NOT NULL,
    lon double precision NOT NULL,
    descrizione text,
    posti_auto integer,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT parcheggi_lat_check CHECK (((lat >= ('-90'::integer)::double precision) AND (lat <= (90)::double precision))),
    CONSTRAINT parcheggi_lon_check CHECK (((lon >= ('-180'::integer)::double precision) AND (lon <= (180)::double precision)))
);



ALTER TABLE public.parcheggi ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.parcheggi_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);



ALTER TABLE ONLY public.bivacchi
    ADD CONSTRAINT bivacchi_pkey PRIMARY KEY (id);



ALTER TABLE ONLY public.bivacco_parcheggio
    ADD CONSTRAINT bivacco_parcheggio_pkey PRIMARY KEY (bivacco_id, parcheggio_id);



ALTER TABLE ONLY public.oggetti
    ADD CONSTRAINT oggetti_pkey PRIMARY KEY (id);



ALTER TABLE ONLY public.parcheggi
    ADD CONSTRAINT parcheggi_pkey PRIMARY KEY (id);



CREATE INDEX idx_bp_parcheggio ON public.bivacco_parcheggio USING btree (parcheggio_id);



CREATE INDEX idx_oggetti_bivacco ON public.oggetti USING btree (bivacco_id);



CREATE TRIGGER trg_bivacchi_updated_at BEFORE UPDATE ON public.bivacchi FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();



ALTER TABLE ONLY public.bivacco_parcheggio
    ADD CONSTRAINT bivacco_parcheggio_bivacco_id_fkey FOREIGN KEY (bivacco_id) REFERENCES public.bivacchi(id) ON DELETE CASCADE;



ALTER TABLE ONLY public.bivacco_parcheggio
    ADD CONSTRAINT bivacco_parcheggio_parcheggio_id_fkey FOREIGN KEY (parcheggio_id) REFERENCES public.parcheggi(id) ON DELETE CASCADE;



ALTER TABLE ONLY public.oggetti
    ADD CONSTRAINT oggetti_bivacco_id_fkey FOREIGN KEY (bivacco_id) REFERENCES public.bivacchi(id) ON DELETE CASCADE;
