-- Catalog metadata only. No app rows, secrets, connection or mutation.
with checks(stage,kind,object_name,expected_type) as (values
 ('base','table','public.teams',null),
 ('base','table','public.team_members',null),
 ('base','table','public.parent_links',null),
 ('base','table','public.athletes',null),
 ('base','table','public.training_logs',null),
 ('base','table','public.competition_records',null),
 ('base','table','public.monthly_fees',null),
 ('base','table','public.event_attendance',null),
 ('base','column','public.event_attendance.updated_at','timestamp with time zone'),
 ('base','table','public.team_events',null),
 ('base','table','public.team_locations',null),
 ('base','table','public.notifications',null),
 ('base','table','public.staff_permissions_040',null),
 ('base','table','public.health_access_history_040',null),
 ('base','column','auth.users.raw_user_meta_data','jsonb'),
 ('base','column','public.athletes.competition_category','text'),
 ('base','column','public.monthly_fees.paid_at','timestamp with time zone'),
 ('base','column','public.training_logs.location_id','uuid'),
 ('base','column','public.training_logs.environment','jsonb'),
 ('base','column','public.training_logs.session_kind','text'),
 ('base','column','public.training_logs.fatigue','integer'),
 ('base','function','public.is_team_coach(uuid)',null),
 ('base','function','public.is_team_member(uuid)',null),
 ('base','function','public.read_health_040(uuid,uuid,date,date,text[])',null),
 ('candidate','function','private.save_diary_fatigue_v1(uuid,uuid,uuid,integer,boolean)',null),
 ('candidate','table','private.attendance_history_v1',null),
 ('candidate','function','public.read_attendance_history_v1(uuid,uuid,uuid,bigint)',null),
 ('candidate','table','public.organization_modules_041',null),
 ('candidate','table','public.club_trial_links_042',null),
 ('candidate','table','private.club_membership_history_043',null),
 ('candidate','table','public.club_inventory_044',null),
 ('candidate','table','public.staff_operations_045',null),
 ('candidate','function','public.team_annual_report_046(uuid,integer)',null),
 ('candidate','function','public.school_activity_report_047(uuid,integer)',null),
 ('candidate','function','public.competitive_team_report_048(uuid,integer)',null),
 ('candidate','table','public.trip_plans_049',null),
 ('candidate','table','public.reflection_templates_052',null),
 ('candidate','table','public.reflection_records_052',null),
 ('candidate','table','private.reflection_assignment_managers_052',null),
 ('candidate','table','public.team_notes_052',null),
 ('candidate','table','private.team_polls_052',null),
 ('candidate','table','private.team_ballots_052',null),
 ('candidate','table','private.team_messages_052',null),
 ('candidate','table','private.chat_dispatch_v1',null),
 ('candidate','table','private.legacy_chat_readonly_v1',null),
 ('candidate','table','private.chat_dispatch_recipients_v1',null),
 ('candidate','function','public.send_chat_dispatch_v1(uuid,uuid,text,uuid,text,text,boolean)',null),
 ('candidate','function','public.reflection_load_052(uuid,uuid,text,text)',null)
), evidence as (
 select stage,object_name,
  case kind when 'table' then to_regclass(object_name) is not null
            when 'function' then to_regprocedure(object_name) is not null
            else false end as present,
  case kind
  when 'table' then exists (
    select 1 from pg_class c where c.oid=to_regclass(object_name) and c.relkind in ('r','p') and c.relrowsecurity)
  when 'function' then to_regprocedure(object_name) is not null
  when 'column' then exists (
    select 1 from information_schema.columns c where
     c.table_schema=split_part(object_name,'.',1) and c.table_name=split_part(object_name,'.',2)
     and c.column_name=split_part(object_name,'.',3) and c.data_type=expected_type)
 end as passed
 from checks
), totals as (
 select count(*) filter (where stage='base' and not passed) as missing_base,
        count(*) filter (where stage='candidate' and passed) as installed,
        count(*) filter (where stage='candidate' and present) as found_candidates,
        count(*) filter (where stage='candidate') as total,
        coalesce(jsonb_agg(object_name order by object_name) filter (where stage='base' and not passed),'[]') as missing_items,
        coalesce(jsonb_agg(object_name order by object_name) filter (where stage='candidate' and not passed),'[]') as absent_items
 from evidence
)
select jsonb_build_object(
 'state', case when missing_base>0 then 'base_missing_or_unprotected'
         when found_candidates=0 then 'baseline_040'
         when installed=total then 'candidate_markers_present'
         else 'partial_or_different' end,
 'missingBase',missing_items,
 'missingCandidate',absent_items
) as schema_gate
from totals;
