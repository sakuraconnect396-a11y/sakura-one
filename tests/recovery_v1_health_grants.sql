-- Table-wide SELECT must not override protected column revocations after upgrade.
do $$
declare actor text; field text;
begin
  foreach actor in array array['anon','authenticated'] loop
    foreach field in array array['condition','fatigue','sleep_hours','weight_kg'] loop
      if has_column_privilege(actor,'public.training_logs',field,'SELECT') then
        raise exception 'Direct health read still available: % / %', actor,field;
      end if;
    end loop;
  end loop;
  foreach field in array array['id','detail','location_id','environment','session_kind'] loop
    if not has_column_privilege('authenticated','public.training_logs',field,'SELECT')
       or has_column_privilege('anon','public.training_logs',field,'SELECT') then
      raise exception 'Unexpected diary access: %',field;
    end if;
  end loop;
end $$;
