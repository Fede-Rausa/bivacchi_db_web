-- 0005 — Posti letto: l'automatismo tocca solo la quantita'
-- Creato il 1 gennaio 2027 su richiesta dell'utente: l'accessorio "Posti letto"
-- ha una quantita' e una descrizione; l'automatismo deve cambiare solo la
-- quantita', la descrizione resta sempre quella scritta dall'utente.
--
-- Rispetto alla 0004:
--   * colonna svuotata (null): non si elimina piu' l'accessorio. La riga resta
--     com'era, con la sua quantita' e la sua nota.
--   * l'aggiornamento cambia solo quantita; la nota non viene mai toccata,
--     nemmeno quando e' la nota automatica "Posti letto: N".
--   * l'accessorio creato dal trigger nasce senza nota.
--
-- La colonna resta il valore di riferimento: posti_letto >= 0 crea o aggiorna
-- l'accessorio con quantita = posti_letto.

create or replace function public.sync_posti_letto_accessorio()
returns trigger
language plpgsql
as $$
declare
  v_nome constant text := 'Posti letto';
  v_righe integer;
begin
  -- Se il valore non e' cambiato non c'e' niente da allineare.
  if tg_op = 'UPDATE' and new.posti_letto is not distinct from old.posti_letto then
    return null;
  end if;

  -- Colonna svuotata: l'accessorio resta com'e' (quantita' e nota intatte).
  if new.posti_letto is null then
    return null;
  end if;

  -- Colonna valorizzata: aggiorna la sola quantita' dell'accessorio esistente.
  update public.oggetti
     set quantita = new.posti_letto
   where bivacco_id = new.id
     and lower(btrim(nome)) = lower(v_nome);

  get diagnostics v_righe = row_count;

  -- Nessun accessorio "Posti letto": lo crea, senza inventare una nota.
  if v_righe = 0 then
    insert into public.oggetti (bivacco_id, nome, quantita, categoria)
    values (new.id, v_nome, new.posti_letto, v_nome);
  end if;

  return null;
end;
$$;

comment on function public.sync_posti_letto_accessorio() is
    'Allinea la quantita'' dell''accessorio "Posti letto" di oggetti a bivacchi.posti_letto. La nota non viene toccata e l''accessorio non viene mai eliminato.';
