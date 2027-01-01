-- 0004 — Posti letto: la colonna comanda, l'accessorio segue
-- Creato il 1 gennaio 2027 su richiesta dell'utente.
--
-- bivacchi.posti_letto e' il valore di riferimento. Ogni volta che viene
-- inserito o modificato, la riga "Posti letto" della tabella oggetti viene
-- creata, aggiornata o eliminata di conseguenza:
--   posti_letto = null  -> nessuna riga "Posti letto" per quel bivacco
--   posti_letto >= 0    -> una sola riga "Posti letto" con quantita = posti_letto
--
-- La nota esistente dell'accessorio non viene toccata, tranne quando e' la
-- nota generata da questo stesso trigger ("Posti letto: N"), che viene
-- riallineata al nuovo valore.
--
-- Allineamento iniziale (una tantum, eseguito sul database il 1 gennaio 2027
-- prima di applicare questa migrazione): per ogni bivacco con un accessorio
-- "Posti letto", la sua quantita e' stata copiata in bivacchi.posti_letto.
-- Su un database gia' allineato questa migrazione non tocca i dati.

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

  -- Colonna svuotata: l'accessorio non ha piu' ragione di esistere.
  if new.posti_letto is null then
    delete from public.oggetti
     where bivacco_id = new.id
       and lower(btrim(nome)) = lower(v_nome);
    return null;
  end if;

  -- Colonna valorizzata: aggiorna la quantita' dell'accessorio esistente.
  update public.oggetti
     set quantita = new.posti_letto,
         note = case
                  when note = v_nome || ': ' || quantita
                    then v_nome || ': ' || new.posti_letto
                  else note
                end
   where bivacco_id = new.id
     and lower(btrim(nome)) = lower(v_nome);

  get diagnostics v_righe = row_count;

  -- Nessun accessorio "Posti letto": lo crea.
  if v_righe = 0 then
    insert into public.oggetti (bivacco_id, nome, quantita, categoria, note)
    values (
      new.id,
      v_nome,
      new.posti_letto,
      v_nome,
      v_nome || ': ' || new.posti_letto
    );
  end if;

  return null;
end;
$$;

comment on function public.sync_posti_letto_accessorio() is
    'Allinea l''accessorio "Posti letto" di oggetti a bivacchi.posti_letto: la colonna comanda, l''accessorio segue.';

drop trigger if exists trg_bivacchi_posti_letto on public.bivacchi;

create trigger trg_bivacchi_posti_letto
after insert or update of posti_letto on public.bivacchi
for each row execute function public.sync_posti_letto_accessorio();
