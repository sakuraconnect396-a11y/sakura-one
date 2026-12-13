-- Access probes and revocations are rolled back even on the isolated restored copy.
begin;
create function pg_temp.reflection_recovery_history() returns jsonb language sql as $$
 select public.reflection_history_052('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001')
$$;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$begin
 if (select array_agg(x->>'status' order by x->>'status') from jsonb_array_elements(pg_temp.reflection_recovery_history()) x)
     is distinct from array['memo','submitted']
  or exists(select 1 from public.reflection_records_052 where status='draft')
  or not exists(select 1 from public.reflection_feedback_052 where body='Synthetic coach comment')
 then raise exception 'Restored coach visibility changed'; end if;
 if not public.reflection_assignment_save_052('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',auth.uid(),false)
 then raise exception 'Restored assignment could not be removed'; end if;
 if pg_temp.reflection_recovery_history() is distinct from '[]'::jsonb
 then raise exception 'Restored assignment removal did not revoke access'; end if;
end$$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$begin
 if (select array_agg(x->>'status') from jsonb_array_elements(pg_temp.reflection_recovery_history()) x)
    is distinct from array['submitted']
 then raise exception 'Restored parent can no longer see exactly the shared submission'; end if;
end$$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
do $$begin
 if not exists(select 1 from public.reflection_records_052 where status='draft')
    or public.reflection_deadline_load_052('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','monthly','2026-11')->>'dueOn' is distinct from '2026-11-30'
 then raise exception 'Restored athlete lost draft or deadline'; end if;
 perform public.reflection_privacy_save_052('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',false,false,false,false);
end$$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$begin
 if pg_temp.reflection_recovery_history() is distinct from '[]'::jsonb then
  raise exception 'Restored parent consent revocation did not take effect'; end if;
end$$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$begin
 if pg_temp.reflection_recovery_history() is distinct from '[]'::jsonb or exists(select 1 from public.reflection_records_052)
 then raise exception 'Restored reflection data crossed team boundaries'; end if;
end$$;
set local role anon;
do $$begin
 if has_table_privilege(current_user,'public.reflection_records_052','SELECT')
    or has_function_privilege(current_user,'public.reflection_history_052(uuid,uuid)','EXECUTE')
 then raise exception 'Restored anonymous privileges widened'; end if;
end$$;
reset role;
do $$begin
 if private.generate_reflection_reminders_052('2026-12-01')<>0 then
  raise exception 'Restored reminder lost deduplication'; end if;
 if (select count(*) from public.notifications where title='振り返りが未提出です')<>1 then
  raise exception 'Restored reminder count changed'; end if;
end$$;
rollback;
