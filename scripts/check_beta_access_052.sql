-- Read-only catalog check. Run after candidate shape is present. Never reads team data.
-- Passing is not a substitute for authenticated role and cross-team behavior tests.
with protected_tables(name,mode) as (values
  ('private.team_polls_052','private'),
  ('private.team_ballots_052','private'),
  ('private.team_messages_052','private'),
  ('private.chat_dispatch_v1','private'),
  ('private.legacy_chat_readonly_v1','private'),
  ('private.chat_dispatch_recipients_v1','private'),
  ('private.attendance_history_v1','private'),
  ('private.reflection_assignment_managers_052','private'),
  ('private.reflection_deadlines_052','private'),
  ('private.reflection_reminder_history_052','private'),
  ('public.reflection_records_052','read'),
  ('public.reflection_feedback_052','read'),
  ('public.monthly_fees','fees'),
  ('public.team_notes_052','notes')
), protected_functions(name,client_callable) as (values
  ('public.confirm_monthly_fees(uuid,uuid[])',true),
  ('public.save_training_session_039(uuid,uuid,uuid,date,text,jsonb,jsonb,uuid,jsonb,text,integer,boolean)',true),
  ('private.save_diary_fatigue_v1(uuid,uuid,uuid,integer,boolean)',true),
  ('public.cancel_fee_confirmation(uuid,uuid)',true),
  ('public.read_attendance_history_v1(uuid,uuid,uuid,bigint)',true),
  ('private.log_attendance_history_v1()',false),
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
  ('public.preview_chat_dispatch_v1(uuid,text,uuid)',true),
  ('public.send_chat_dispatch_v1(uuid,uuid,text,uuid,text,text,boolean)',true),
  ('public.reply_chat_dispatch_v1(uuid,uuid,uuid,text)',true),
  ('public.list_chat_targets_v1(uuid,text,uuid)',true),
  ('public.preview_chat_group_v1(uuid,uuid)',true),
  ('public.reply_chat_group_v1(uuid,uuid,uuid,text,text)',true),
  ('public.withdraw_chat_group_reply_v1(uuid,uuid)',true),
  ('private.chat_group_scope_v1(uuid,uuid,uuid)',false),
  ('private.guard_legacy_team_chat_v1()',false),
  ('private.assert_legacy_chat_writable_v1(uuid)',false),
  ('private.set_legacy_chat_readonly_v1(uuid,boolean)',false),
  ('private.chat_group_recipients_v1(uuid,uuid,uuid)',false),
  ('public.list_chat_dispatch_v1(uuid,timestamptz,uuid)',true),
  ('private.chat_dispatch_target_v1(uuid,text,uuid,uuid)',false),
  ('private.chat_dispatch_recipients_v1(uuid,text,uuid,uuid)',false),
  ('private.check_chat_dispatch_scope_v1(uuid,text,uuid)',false),
  ('private.chat_dispatch_contact_label_v1(uuid,uuid,text)',false),
  ('private.generate_reflection_reminders_052(date)',false),
  ('private.reflection_assignment_manager_052(uuid)',false),
  ('private.team_message_role_052(uuid,uuid)',false),
  ('public.bump_team_note_revision_052()',false),
  ('public.recheck_team_note_coach_052()',false),
  ('private.team_poll_access_052(uuid,uuid)',false)
), table_evidence as (
  select t.name,case
    when c.oid is null then 'missing_table'
    when not c.relrowsecurity then 'row_security_disabled'
    when has_any_column_privilege('anon',c.oid,'SELECT,INSERT,UPDATE,REFERENCES')
      or has_table_privilege('anon',c.oid,'DELETE,TRUNCATE,TRIGGER') then 'anonymous_table_grant'
    when has_table_privilege('authenticated',c.oid,'DELETE,TRUNCATE,TRIGGER')
      or has_any_column_privilege('authenticated',c.oid,'REFERENCES')
      or t.mode in ('private','read','fees') and has_any_column_privilege('authenticated',c.oid,'INSERT,UPDATE')
      or t.mode='private' and has_any_column_privilege('authenticated',c.oid,'SELECT')
      then 'unexpected_client_table_grant'
    -- The family view uses column grants, including its team and athlete filters.
    when t.mode='fees' and exists (
      select 1 from unnest(array['team_id','athlete_id','billing_month','amount',
        'payment_method','due_date','payment_status']) as required(col)
      where not exists (
        select 1 from pg_catalog.pg_attribute a
        where a.attrelid=c.oid and a.attname=required.col and not a.attisdropped
          and has_column_privilege('authenticated',c.oid,a.attnum,'SELECT')
      )
    ) then 'missing_client_read_grant'
    when t.mode in ('read','notes') and not has_table_privilege('authenticated',c.oid,'SELECT')
      then 'missing_client_read_grant'
  end as issue
  from protected_tables t
  left join pg_class c on c.oid=to_regclass(t.name) and c.relkind in ('r','p')
), function_evidence as (
  select f.name,case
    when p.oid is null then 'missing_function'
    when has_function_privilege('anon',p.oid,'EXECUTE') then 'anonymous_function_grant'
    when has_function_privilege('authenticated',p.oid,'EXECUTE WITH GRANT OPTION')
      then 'unexpected_client_grant_option'
    when has_function_privilege('authenticated',p.oid,'EXECUTE') is distinct from f.client_callable
      then 'unexpected_client_function_grant'
  end as issue
  from protected_functions f left join pg_proc p on p.oid=to_regprocedure(f.name)
), note_triggers(name,kind) as (values
  -- pg_trigger.tgtype: row=1, before=2, insert=4, update=16.
  ('bump_team_note_revision_052',1+2+16),
  ('recheck_team_note_coach_052',1+4+16)
), failures as (
  select n.name,'missing_or_inactive_note_trigger' as issue
  from note_triggers n where not exists (
    select 1 from pg_catalog.pg_trigger t
    where t.tgrelid=to_regclass('public.team_notes_052') and t.tgname=n.name
      and t.tgfoid=to_regprocedure('public.'||n.name||'()')
      and t.tgenabled in ('O','A') and t.tgtype=n.kind
      and t.tgqual is null and t.tgattr::text='' and not t.tgdeferrable
  )
  union all
  select 'legacy_team_readonly_v1','missing_or_inactive_legacy_chat_trigger'
  where not exists (
    select 1 from pg_catalog.pg_trigger g where g.tgrelid=to_regclass('private.team_messages_052')
     and g.tgfoid=to_regprocedure('private.guard_legacy_team_chat_v1()') and g.tgname='legacy_team_readonly_v1'
     and g.tgenabled in ('O','A') and g.tgtype=31 and g.tgqual is null and g.tgattr::text=''
  )
  union all
  select 'attendance_history_v1','missing_or_inactive_attendance_trigger'
  where not exists (
    select 1 from pg_catalog.pg_trigger t where t.tgrelid=to_regclass('public.event_attendance')
      and t.tgname='attendance_history_v1' and t.tgfoid=to_regprocedure('private.log_attendance_history_v1()')
      and t.tgenabled in ('O','A') and t.tgtype=17 and t.tgqual is null and not t.tgdeferrable
      and (select array_agg(a.attname::text order by a.attname)
        from pg_catalog.pg_attribute a where a.attrelid=t.tgrelid and a.attnum=any(t.tgattr))
        =array['reason','status']
  )
  union all
  select 'public.training_logs.' || field,
    case when a.attnum is null then 'missing_health_column'
         when field='fatigue' then 'unexpected_client_fatigue_read_grant'
         else 'unexpected_client_health_read_grant' end
  from (values ('condition'),('fatigue'),('sleep_hours'),('weight_kg')) protected(field)
  left join pg_catalog.pg_attribute a
    on a.attrelid=to_regclass('public.training_logs') and a.attname=field and not a.attisdropped
  where a.attnum is null
     or has_column_privilege('anon',a.attrelid,a.attnum,'SELECT')
     or has_column_privilege('authenticated',a.attrelid,a.attnum,'SELECT')
  union all
  select name,issue from table_evidence where issue is not null
  union all
  select name,issue from function_evidence where issue is not null
)
select jsonb_build_object(
  'state',case when count(*)=0 then 'candidate_access_expected' else 'blocked' end,
  'issues',coalesce(jsonb_agg(jsonb_build_object('name',name,'issue',issue) order by name),'[]')
) as access_gate from failures;
