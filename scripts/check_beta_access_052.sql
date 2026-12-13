-- Read-only catalog check. Run after candidate shape is present. Never reads team data.
-- Passing is not a substitute for authenticated role and cross-team behavior tests.
with protected_tables(name,mode) as (values
  ('private.team_polls_052','private'),
  ('private.team_ballots_052','private'),
  ('private.team_messages_052','private'),
  ('private.reflection_assignment_managers_052','private'),
  ('private.reflection_deadlines_052','private'),
  ('private.reflection_reminder_history_052','private'),
  ('public.reflection_records_052','read'),
  ('public.reflection_feedback_052','read'),
  ('public.team_notes_052','notes')
), protected_functions(name,client_callable) as (values
  ('public.reflection_load_052(uuid,uuid,text,text)',true),
  ('public.reflection_save_052(uuid,uuid,text,text,jsonb,boolean,bigint)',true),
  ('public.reflection_history_052(uuid,uuid)',true),
  ('public.reflection_privacy_save_052(uuid,uuid,boolean,boolean,boolean,boolean)',true),
  ('public.reflection_assignment_save_052(uuid,uuid,uuid,boolean)',true),
  ('public.reflection_deadline_save_052(uuid,text,text,date,boolean)',true),
  ('public.preview_training_venue_ranking_052(uuid,uuid,uuid[],date,date,uuid)',true),
  ('public.team_poll_list_052(uuid,timestamptz,uuid)',true),
  ('public.team_poll_create_052(uuid,text,text[],boolean,timestamptz)',true),
  ('public.team_poll_vote_052(uuid,uuid,integer[])',true),
  ('public.team_poll_close_052(uuid,uuid)',true),
  ('public.team_messages_list_052(uuid,timestamptz,uuid)',true),
  ('public.team_messages_write_052(uuid,uuid,text,text,text,integer)',true),
  ('private.generate_reflection_reminders_052(date)',false),
  ('private.reflection_assignment_manager_052(uuid)',false),
  ('private.team_poll_access_052(uuid,uuid)',false)
), table_evidence as (
  select t.name,case
    when c.oid is null then 'missing_table'
    when not c.relrowsecurity then 'row_security_disabled'
    when has_any_column_privilege('anon',c.oid,'SELECT,INSERT,UPDATE,REFERENCES')
      or has_table_privilege('anon',c.oid,'DELETE,TRUNCATE,TRIGGER') then 'anonymous_table_grant'
    when has_table_privilege('authenticated',c.oid,'DELETE,TRUNCATE,TRIGGER')
      or has_any_column_privilege('authenticated',c.oid,'REFERENCES')
      or t.mode in ('private','read') and has_any_column_privilege('authenticated',c.oid,'INSERT,UPDATE')
      or t.mode='private' and has_any_column_privilege('authenticated',c.oid,'SELECT')
      then 'unexpected_client_table_grant'
    when t.mode in ('read','notes') and not has_table_privilege('authenticated',c.oid,'SELECT')
      then 'missing_client_read_grant'
  end as issue
  from protected_tables t
  left join pg_class c on c.oid=to_regclass(t.name) and c.relkind in ('r','p')
), function_evidence as (
  select f.name,case
    when p.oid is null then 'missing_function'
    when has_function_privilege('anon',p.oid,'EXECUTE') then 'anonymous_function_grant'
    when has_function_privilege('authenticated',p.oid,'EXECUTE') is distinct from f.client_callable
      then 'unexpected_client_function_grant'
  end as issue
  from protected_functions f left join pg_proc p on p.oid=to_regprocedure(f.name)
), failures as (
  select name,issue from table_evidence where issue is not null
  union all
  select name,issue from function_evidence where issue is not null
)
select jsonb_build_object(
  'state',case when count(*)=0 then 'candidate_access_expected' else 'blocked' end,
  'issues',coalesce(jsonb_agg(jsonb_build_object('name',name,'issue',issue) order by name),'[]')
) as access_gate from failures;
