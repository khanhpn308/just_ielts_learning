-- Candidate: atomic execution of a previously registered, explicitly authorized
-- P06.5 manifest. Install in disposable validation only, not hosted production.
-- Existing request_v1 remains the sole authorization, projection and receipt authority.
create function ielts_p065_private.execute_atomic_v1(scope jsonb, reference jsonb)
returns jsonb language plpgsql volatile security invoker
set search_path = pg_catalog, pg_temp
as $fn$
declare
  state jsonb;
  result jsonb;
  total integer;
  idx integer;
  previously_saved boolean := false;
  mode text;
begin
  if reference is null or jsonb_typeof(reference) <> 'object'
     or reference - array['session_id','manifest_id','manifest_digest'] <> '{}'::jsonb
     or not (reference ?& array['session_id','manifest_id','manifest_digest'])
     or reference->>'manifest_digest' !~ '^[0-9a-f]{64}$'
     or octet_length(reference::text)>4096 then
    return '{"status":"NOT_SAVED","code":"INVALID_ATOMIC_REFERENCE","write_performed":false}';
  end if;
  -- This read acquires the same owner lock as the existing writer, held through
  -- this SQL transaction. No direct table privileges or new identity inputs.
  state := ielts_p065_private.request_v1(scope,'read',reference);
  mode := state->>'mode';
  total := (state->>'total_chunks')::integer;
  if state->>'status' = 'DENIED' then
    return '{"status":"DENIED","write_performed":false}';
  end if;
  if mode is null or mode not in ('manual','session_end','pause_save')
      or total is null or total < 1 or total > 64 then
    return '{"status":"NOT_SAVED","code":"ATOMIC_MANIFEST_UNAVAILABLE","write_performed":false}';
  end if;
  if coalesce((state->>'fully_saved')::boolean,false) then
    previously_saved := true;
  elsif (state->>'committed_chunks')::integer is distinct from 0 then
    -- Never absorb an old committed prefix into a new atomic completion claim.
    return '{"status":"PENDING","code":"LEGACY_PREFIX_REQUIRES_RECONCILIATION","write_performed":false}';
  else
    -- The exception block creates a subtransaction. A non-success return from
    -- any existing chunk executor MUST abort every new chunk and receipt.
    begin
      for idx in 0..total-1 loop
        if state->>'code' is distinct from 'NEXT_CHUNK_REQUIRED'
           or (state->>'committed_chunks')::integer is distinct from idx
           or state->>'next_chunk_digest' is null then
          raise exception using errcode='P05A1',message='ATOMIC_ROLLBACK';
        end if;
        result := ielts_p065_private.request_v1(scope,'execute',reference||jsonb_build_object(
          'chunk',idx,'chunk_digest',state->>'next_chunk_digest'));
        if result->>'status' is distinct from 'COMMITTED'
           or (result->>'chunk')::integer is distinct from idx
           or jsonb_typeof(result->'receipts') is distinct from 'array'
           or jsonb_array_length(result->'receipts')=0 then
          raise exception using errcode='P05A1',message='ATOMIC_ROLLBACK';
        end if;
        state := ielts_p065_private.request_v1(scope,'read',reference);
        if (state->>'committed_chunks')::integer is distinct from idx+1 then
          raise exception using errcode='P05A1',message='ATOMIC_ROLLBACK';
        end if;
      end loop;
      if not coalesce((state->>'fully_saved')::boolean,false)
         or jsonb_typeof(state->'receipts') is distinct from 'array'
         or jsonb_array_length(state->'receipts')<>total
         or state->'pending_event_ids' is distinct from '[]'::jsonb
         or (mode='session_end' and state->>'status' is distinct from 'CLOSED_VERIFIED')
         or (mode='manual' and state->>'code' is distinct from 'OBSERVATIONS_VERIFIED')
         or (mode='pause_save' and (state->'checkpoint'->>'status' is distinct from 'paused'
           or state->>'code' is distinct from 'BATCHES_VERIFIED')) then
        raise exception using errcode='P05A1',message='ATOMIC_ROLLBACK';
      end if;
      set constraints all immediate;
    exception when sqlstate 'P05A1' or integrity_constraint_violation or data_exception
       or lock_not_available or serialization_failure or deadlock_detected then
      return '{"status":"NOT_SAVED","code":"ATOMIC_ROLLED_BACK","write_performed":false}';
    end;
  end if;
  -- Existing complete manifest must still pass authoritative verification.
  if jsonb_typeof(state->'receipts') is distinct from 'array'
     or jsonb_array_length(state->'receipts')<>total
     or state->'pending_event_ids' is distinct from '[]'::jsonb
     or (mode='session_end' and state->>'status' is distinct from 'CLOSED_VERIFIED')
     or (mode='manual' and state->>'code' is distinct from 'OBSERVATIONS_VERIFIED')
     or (mode='pause_save' and (state->'checkpoint'->>'status' is distinct from 'paused'
       or state->>'code' is distinct from 'BATCHES_VERIFIED')) then
    return '{"status":"PENDING","code":"ATOMIC_RECEIPTS_UNAVAILABLE","write_performed":false}';
  end if;
  return state||jsonb_build_object('engine_status',state->>'status','status','ATOMIC_SAVE_VERIFIED',
    'write_performed',not previously_saved,'already_saved',previously_saved);
end
$fn$;
revoke all on function ielts_p065_private.execute_atomic_v1(jsonb,jsonb) from public,anon,authenticated,service_role;
grant execute on function ielts_p065_private.execute_atomic_v1(jsonb,jsonb) to ielts_p064_save;
