-- Rehearsal only, after writes and worker delivery have stopped. Caller owns transaction.
-- Freeze the newly exposed RPCs, without touching prior data, routines or RLS.
do $guard$
declare
  source315 text := current_setting('sakura.fixture315', true);
  item record;
  fn regprocedure;
  a boolean;
  m boolean;
  expected int;
begin
  if source315 is null or source315 not in ('production','beta')
     or to_regclass('auth.identities') is not null or to_regclass('auth.instances') is not null
     or (select string_agg(attname,',' order by attnum) from pg_attribute
         where attrelid=to_regclass('storage.objects') and attnum>0 and not attisdropped)
         is distinct from 'id,bucket_id,name,metadata,version'
     or to_regclass('pg_temp.freeze315') is null or current_user <> 'postgres'
     then raise exception 'disposable fixture required'; end if;
  expected := case when source315='production' then 89 else 27 end;
  if (select count(*) from pg_temp.freeze315) <> expected then raise exception 'scope drift'; end if;
  for item in select * from pg_temp.freeze315 order by rpc loop
    select p.oid::regprocedure,has_function_privilege('authenticated',p.oid,'execute'),
      has_function_privilege('anon',p.oid,'execute')
      into strict fn,m,a from pg_proc p
      where p.pronamespace='public'::regnamespace and p.proname=item.rpc and p.prokind='f';
    if (m or a) and (not m or a is distinct from item.anonymous) then raise exception 'unexpected access'; end if;
    if m or a then
      execute format('revoke execute on function %s from public,authenticated,anon restrict',fn);
    end if;
    if has_function_privilege('authenticated',fn,'execute') or has_function_privilege('anon',fn,'execute')
      then raise exception 'inherited grant remains'; end if;
  end loop;
end
$guard$;
