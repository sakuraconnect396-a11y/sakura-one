begin;

alter table public.training_team_settings drop constraint training_team_settings_team_kind_check,
 add constraint training_team_settings_team_kind_check check(team_kind in ('club','elementary_school','middle_school','high_school','university','company','individual'));
alter table public.wellness_preferences drop constraint wellness_preferences_field_check,
 add constraint wellness_preferences_field_check check(field in ('condition','sleep_hours','sleep_quality','fatigue','soreness','resting_hr','hrv','weight','pain','comment','diary_condition','diary_fatigue','diary_sleep','injury'));

create table public.staff_permissions_040 (
 team_id uuid not null references public.teams(id) on delete cascade,user_id uuid not null references auth.users(id) on delete cascade,
 role text not null check(role in ('director','coach','trainer','manager','admin')),
 dashboard_read boolean not null default false,feedback_read boolean not null default false,
 feedback_create boolean not null default false,feedback_edit boolean not null default false,
 primary key(team_id,user_id),
 check(not (feedback_create or feedback_edit) or feedback_read)
);
create table public.staff_training_groups_040 (
 team_id uuid not null,athlete_id uuid not null,group_name text not null check(length(btrim(group_name)) between 1 and 80),
 primary key(team_id,athlete_id),foreign key(team_id,athlete_id) references public.athletes(team_id,id) on delete cascade
);
alter table public.staff_permissions_040 enable row level security;
alter table public.staff_training_groups_040 enable row level security;
revoke all on public.staff_permissions_040,public.staff_training_groups_040 from public,anon,authenticated;
grant select,insert,delete on public.staff_permissions_040,public.staff_training_groups_040 to authenticated;
grant update(role,dashboard_read,feedback_read,feedback_create,feedback_edit) on public.staff_permissions_040 to authenticated;
grant update(group_name) on public.staff_training_groups_040 to authenticated;
create policy staff_permissions_own_040 on public.staff_permissions_040 for select to authenticated using(user_id=auth.uid());
create policy staff_permissions_manage_040 on public.staff_permissions_040 for all to authenticated using(public.is_team_coach(team_id))
 with check(public.is_team_coach(team_id) and private.wellness_staff_allowed_039(team_id,user_id));
create policy staff_groups_manage_040 on public.staff_training_groups_040 for all to authenticated using(public.is_team_coach(team_id)) with check(public.is_team_coach(team_id));

-- The normal diary API continues to expose non-health columns with the same RLS.
-- Preserve actual prior column grants, including table-wide synthetic fixture grants.
do $$
declare r text; cols text;
begin
 foreach r in array array['authenticated','anon'] loop
  select string_agg(quote_ident(attname),',' order by attnum) into cols
  from pg_catalog.pg_attribute where attrelid='public.training_logs'::regclass and attnum>0 and not attisdropped
   and attname not in ('condition','fatigue','sleep_hours','weight_kg')
   and pg_catalog.has_column_privilege(r,'public.training_logs',attname,'SELECT');
  execute format('revoke select on public.training_logs from %I',r);
  execute format('revoke select(condition,fatigue,sleep_hours,weight_kg) on public.training_logs from %I',r);
  if cols is not null then execute format('grant select(%s) on public.training_logs to %I',cols,r); end if;
 end loop;
end $$;
revoke select on public.training_logs from public;
revoke select(condition,fatigue,sleep_hours,weight_kg) on public.training_logs from public;
revoke select on public.injury_entries,public.wellness_entries from public,anon,authenticated;

-- Extend the consent registry to historical diary and injury data; leave stored values in place.
create or replace function private.wellness_enabled_039(t uuid,a uuid,f text) returns boolean language sql stable security definer set search_path='' as $$
 select f in ('diary_condition','diary_fatigue','diary_sleep','injury') or (
  f=any(coalesce((select s.morning_fields from public.training_team_settings s where s.team_id=t),
   array['condition','sleep_hours','sleep_quality','fatigue','soreness','resting_hr','hrv','pain','comment']))
  and (f<>'weight' or exists(select 1 from public.wellness_age_settings p where p.team_id=t and p.athlete_id=a and p.age_band='adult'))
 )
$$;

create or replace function public.save_morning_check_039(t uuid,a uuid,d date,entries jsonb,shares jsonb) returns void
language plpgsql security definer set search_path='' as $$
declare item record;
begin
 if not private.development_self_038(t,a) or d is null or jsonb_typeof(entries) is distinct from 'object' or jsonb_typeof(shares) is distinct from 'object' or (entries='{}'::jsonb and shares='{}'::jsonb)
 then raise exception 'Invalid morning check' using errcode='42501'; end if;
 for item in select key,value from pg_catalog.jsonb_each(shares) loop
  if (item.value #>> '{}')<>'private' and not private.wellness_enabled_039(t,a,item.key)
  then raise exception 'Field is disabled' using errcode='42501';end if;
  insert into public.wellness_preferences(team_id,athlete_id,field,scope) values(t,a,item.key,item.value #>> '{}')
  on conflict(team_id,athlete_id,field) do update set scope=excluded.scope;
 end loop;
 for item in select key,value from pg_catalog.jsonb_each(entries) loop
  if item.value='null'::jsonb then
   delete from public.wellness_entries where team_id=t and athlete_id=a and recorded_on=d and field=item.key;
  else
   if not private.wellness_enabled_039(t,a,item.key) or item.key in ('diary_condition','diary_fatigue','diary_sleep','injury')
   then raise exception 'Field is disabled' using errcode='42501';end if;
   insert into public.wellness_entries(team_id,athlete_id,recorded_on,field,numeric_value,text_value)
   values(t,a,d,item.key,case when jsonb_typeof(item.value)='number' then (item.value #>> '{}')::numeric end,
    case when jsonb_typeof(item.value)='string' then item.value #>> '{}' end)
   on conflict(team_id,athlete_id,recorded_on,field) do update
   set numeric_value=excluded.numeric_value,text_value=excluded.text_value;
  end if;
 end loop;
end $$;
revoke insert,update,delete on public.wellness_entries from authenticated;

-- Coach notes contain health information too. Require assignment and the athlete's
-- consent to share the injury item with staff before accepting those notes.
create function public.can_write_injury_note_040(t uuid,a uuid) returns boolean
language sql stable security definer set search_path='' as $$
 select public.is_team_coach(t) and exists(
  select 1 from public.wellness_staff s
  join public.wellness_preferences p on p.team_id=s.team_id and p.athlete_id=s.athlete_id
  join public.athletes x on x.team_id=s.team_id and x.id=s.athlete_id and x.status='active'
  where s.team_id=t and s.athlete_id=a and s.user_id=auth.uid() and p.field='injury' and p.scope in ('staff','both')
 )
$$;
revoke all on function public.can_write_injury_note_040(uuid,uuid) from public,anon,authenticated;
grant execute on function public.can_write_injury_note_040(uuid,uuid) to authenticated;
alter policy injury_add_038 on public.injury_entries with check(
 ((kind='coach' and public.can_write_injury_note_040(team_id,athlete_id)) or
  (kind='athlete' and private.development_self_038(team_id,athlete_id)))
 and (diary_id is null or exists(select 1 from public.training_logs l
  where l.id=diary_id and l.team_id=injury_entries.team_id and l.athlete_id=injury_entries.athlete_id))
);

-- Safe comparisons for the existing diary retry RPC. A secondary account cannot probe a private score.
create function private.training_condition_matches_040(t uuid,a uuid,l uuid,expected int) returns boolean
language sql stable security definer set search_path='' as $$
 select case when private.development_self_038(t,a) then exists(
  select 1 from public.training_logs where id=l and team_id=t and athlete_id=a and condition is not distinct from expected
 ) else expected is null end
$$;
revoke all on function private.training_condition_matches_040(uuid,uuid,uuid,int) from public,anon,authenticated;
grant execute on function private.training_condition_matches_040(uuid,uuid,uuid,int) to authenticated;

create or replace function public.create_training_diary_once_with_scores(p_request_id uuid,p_team_id uuid,p_athlete_id uuid,p_log_date date,p_detail text,p_metrics jsonb,p_scores jsonb)
returns uuid language plpgsql security invoker set search_path=''
as $$
declare existing uuid; m record;
begin
 if auth.uid() is null or p_request_id is null then raise exception 'Invalid request'; end if;
 if not public.is_team_member(p_team_id) or not (public.is_team_coach(p_team_id) or exists(select 1 from public.athletes a where a.team_id=p_team_id and a.id=p_athlete_id and a.user_id=auth.uid() and a.status='active')) then raise exception 'Not authorized'; end if;
 if p_log_date is null or p_detail is null or char_length(btrim(p_detail)) not between 1 and 20000 then raise exception 'Invalid diary'; end if;
 if p_metrics is null or jsonb_typeof(p_metrics)<>'object' then raise exception 'Invalid metrics'; end if;
 if (select count(*) from jsonb_each(p_metrics))>100 then raise exception 'Too many metrics'; end if;
 if p_scores is null or jsonb_typeof(p_scores)<>'object' then raise exception 'Invalid scores'; end if;
 if exists(select 1 from jsonb_each(p_scores) s where case when s.key in ('intensity','condition') then case jsonb_typeof(s.value) when 'null' then false when 'number' then (s.value::text)::numeric not between 1 and 10 or (s.value::text)::numeric<>trunc((s.value::text)::numeric) else true end when s.key='distance_km' then case jsonb_typeof(s.value) when 'null' then false when 'number' then (s.value::text)::numeric not between 0 and 999999 or (s.value::text)::numeric<>round((s.value::text)::numeric,3) else true end else true end) then raise exception 'Invalid scores'; end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_request_id::text,0));
 select id into existing from public.training_logs where id=p_request_id and team_id=p_team_id and athlete_id=p_athlete_id;
 if existing is not null then
  if not exists(select 1 from public.training_logs where id=existing and log_date=p_log_date and detail=btrim(p_detail) and intensity is not distinct from (p_scores->>'intensity')::integer and private.training_condition_matches_040(p_team_id,p_athlete_id,existing,(p_scores->>'condition')::integer) and distance_km is not distinct from (p_scores->>'distance_km')::numeric) or
   (select coalesce(jsonb_object_agg(metric_id::text,value),'{}'::jsonb) from public.training_metric_values where team_id=p_team_id and athlete_id=p_athlete_id and log_id=existing)<>p_metrics then raise exception 'Request identity already used with different data'; end if;
  return existing;
 end if;
 insert into public.training_logs(id,team_id,athlete_id,log_date,detail,intensity,condition,distance_km) values(p_request_id,p_team_id,p_athlete_id,p_log_date,btrim(p_detail),(p_scores->>'intensity')::integer,(p_scores->>'condition')::integer,(p_scores->>'distance_km')::numeric);
 for m in select key,value from jsonb_each(p_metrics) loop
  if jsonb_typeof(m.value)<>'number' or (m.value::text)::numeric<0 or (m.value::text)::numeric<>round((m.value::text)::numeric,3) then raise exception 'Invalid metric'; end if;
  insert into public.training_metric_values(team_id,athlete_id,log_id,metric_id,value) values(p_team_id,p_athlete_id,p_request_id,m.key::uuid,(m.value::text)::numeric);
 end loop;
 return p_request_id;
end;
$$;

create or replace function public.edit_training_diary_with_scores(p_team_id uuid,p_athlete_id uuid,p_log_id uuid,p_log_date date,p_detail text,p_metrics jsonb,p_scores jsonb)
returns uuid language plpgsql security invoker set search_path=''
as $$
declare m record; affected uuid;
begin
 if auth.uid() is null then raise exception 'Authentication required'; end if;
 if p_log_date is null or p_detail is null or char_length(btrim(p_detail)) not between 1 and 20000 then raise exception 'Invalid diary'; end if;
 if p_metrics is null or jsonb_typeof(p_metrics)<>'object' then raise exception 'Invalid metrics'; end if;
 if (select count(*) from jsonb_each(p_metrics))>100 then raise exception 'Too many metrics'; end if;
 if not public.is_team_member(p_team_id) or not exists(select 1 from public.athletes a where a.team_id=p_team_id and a.id=p_athlete_id and a.user_id=auth.uid() and a.status='active') then raise exception 'Not authorized'; end if;
 if p_scores is null or jsonb_typeof(p_scores)<>'object' then raise exception 'Invalid scores'; end if;
 if exists(select 1 from jsonb_each(p_scores) s where case when s.key in ('intensity','condition') then case jsonb_typeof(s.value) when 'null' then false when 'number' then (s.value::text)::numeric not between 1 and 10 or (s.value::text)::numeric<>trunc((s.value::text)::numeric) else true end when s.key='distance_km' then case jsonb_typeof(s.value) when 'null' then false when 'number' then (s.value::text)::numeric not between 0 and 999999 or (s.value::text)::numeric<>round((s.value::text)::numeric,3) else true end else true end) then raise exception 'Invalid scores'; end if;
 update public.training_logs set log_date=p_log_date,detail=btrim(p_detail),intensity=case when p_scores ? 'intensity' then (p_scores->>'intensity')::integer else intensity end,distance_km=case when p_scores ? 'distance_km' then (p_scores->>'distance_km')::numeric else distance_km end
 where team_id=p_team_id and athlete_id=p_athlete_id and id=p_log_id returning id into affected;
 if affected is null then raise exception 'Diary not editable'; end if;
 if p_scores ? 'condition' then
  update public.training_logs set condition=(p_scores->>'condition')::integer where team_id=p_team_id and athlete_id=p_athlete_id and id=p_log_id;
 end if;
 for m in select key,value from jsonb_each(p_metrics) loop
  if jsonb_typeof(m.value)='null' then
   delete from public.training_metric_values where team_id=p_team_id and athlete_id=p_athlete_id and log_id=p_log_id and metric_id=m.key::uuid;
  elsif jsonb_typeof(m.value)='number' then
   if (m.value::text)::numeric<0 then raise exception 'Negative metric'; end if;
   update public.training_metric_values set value=(m.value::text)::numeric
   where team_id=p_team_id and athlete_id=p_athlete_id and log_id=p_log_id and metric_id=m.key::uuid;
   if not found then
    insert into public.training_metric_values(team_id,athlete_id,log_id,metric_id,value)
    values(p_team_id,p_athlete_id,p_log_id,m.key::uuid,(m.value::text)::numeric);
   end if;
  else raise exception 'Invalid metric value';
  end if;
 end loop;
 return affected;
end;
$$;

create function private.prevent_nonowner_diary_health_040() returns trigger language plpgsql set search_path='' as $$
begin
 if current_user not in ('anon','authenticated') or private.development_self_038(new.team_id,new.athlete_id) then return new; end if;
 if tg_op='INSERT' then
  if coalesce(new.condition,new.fatigue,new.sleep_hours,new.weight_kg) is null then return new; end if;
 elsif row(new.condition,new.fatigue,new.sleep_hours,new.weight_kg) is not distinct from row(old.condition,old.fatigue,old.sleep_hours,old.weight_kg) then
  return new;
 end if;
 raise exception 'Only the athlete can change private diary values' using errcode='42501';
end $$;
revoke all on function private.prevent_nonowner_diary_health_040() from public,anon,authenticated;
create trigger prevent_nonowner_diary_health_040 before insert or update of condition,fatigue,sleep_hours,weight_kg on public.training_logs
for each row execute function private.prevent_nonowner_diary_health_040();

create table public.health_access_history_040 (
 id bigint generated always as identity primary key,team_id uuid not null,athlete_id uuid not null,
 reader uuid not null,fields text[] not null,read_at timestamptz not null default clock_timestamp(),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id) on delete cascade
);
alter table public.health_access_history_040 enable row level security;
revoke all on public.health_access_history_040 from public,anon,authenticated;
grant select on public.health_access_history_040 to authenticated;
create policy health_history_owner_040 on public.health_access_history_040 for select to authenticated
 using(private.development_self_038(team_id,athlete_id));
create index health_history_athlete_040 on public.health_access_history_040(team_id,athlete_id,read_at desc);

-- Read through this endpoint only. Audit only fields actually disclosed, never the values or notes.
create function public.read_health_040(t uuid,a uuid,from_date date,through_date date,requested text[]) returns jsonb
language plpgsql security definer set search_path='' as $$
declare allow_fields text[]; owned boolean; result jsonb; viewed text[];
begin
 if auth.uid() is null or t is null or a is null or from_date is null or through_date is null or through_date-from_date not between 0 and 366
   or requested is null or cardinality(requested)>16 or not requested<@array['condition','sleep_hours','sleep_quality','fatigue','soreness','resting_hr','hrv','weight','pain','comment',
   'diary_condition','diary_fatigue','diary_sleep','injury','legacy_weight']::text[]
 then raise exception 'Invalid health request' using errcode='22023';end if;
 owned:=private.development_self_038(t,a);
 select array_agg(f) into allow_fields from unnest(requested) f where owned or (f<>'legacy_weight' and private.wellness_shared_039(t,a,f));
 with values_to_return as (
  select w.field,w.recorded_on as day,null::uuid as id,w.numeric_value as numeric_value,w.text_value as text_value,null::jsonb as entry
  from public.wellness_entries w where w.team_id=t and w.athlete_id=a and w.field=any(allow_fields)
   and w.recorded_on between from_date and through_date
  union all
  select v.field,l.log_date,l.id,v.value,null,null
  from public.training_logs l cross join lateral(values('diary_condition',l.condition::numeric),('diary_fatigue',l.fatigue::numeric),('diary_sleep',l.sleep_hours::numeric),('legacy_weight',l.weight_kg::numeric)) v(field,value)
  where l.team_id=t and l.athlete_id=a and l.log_date between from_date and through_date and v.field=any(allow_fields) and v.value is not null
  union all
  select 'injury',i.occurred_on,i.id,null,null,to_jsonb(i)-'team_id'-'athlete_id'
  from public.injury_entries i where i.team_id=t and i.athlete_id=a and i.occurred_on between from_date and through_date and 'injury'=any(allow_fields)
 )
 select coalesce(jsonb_agg(to_jsonb(v) order by v.day,v.field,v.id),'[]'::jsonb),array_agg(distinct v.field) into result,viewed from values_to_return v;
 if not owned and viewed is not null then
  insert into public.health_access_history_040(team_id,athlete_id,reader,fields) values(t,a,auth.uid(),viewed);
 end if;
 return result;
end $$;
revoke all on function public.read_health_040(uuid,uuid,date,date,text[]) from public,anon,authenticated;
grant execute on function public.read_health_040(uuid,uuid,date,date,text[]) to authenticated;

create function private.staff_capability_040(t uuid,capability text) returns boolean language sql stable security definer set search_path='' as $$
 select coalesce((select case capability when 'dashboard' then p.dashboard_read when 'read' then p.feedback_read
  when 'create' then p.feedback_create when 'edit' then p.feedback_edit else false end
  from public.staff_permissions_040 p where p.team_id=t and p.user_id=auth.uid()),false)
  and private.wellness_staff_allowed_039(t,auth.uid())
$$;
create function private.feedback_staff_040(t uuid,a uuid,capability text) returns boolean language sql stable security definer set search_path='' as $$
 select (private.staff_capability_040(t,capability) or (public.is_team_coach(t) and not exists(select 1 from public.staff_permissions_040 p where p.team_id=t and p.user_id=auth.uid())))
  and exists(select 1 from public.wellness_staff s join public.athletes x on x.team_id=s.team_id and x.id=s.athlete_id and x.status='active'
   where s.team_id=t and s.athlete_id=a and s.user_id=auth.uid())
$$;
revoke all on function private.staff_capability_040(uuid,text),private.feedback_staff_040(uuid,uuid,text) from public,anon,authenticated;
grant execute on function private.staff_capability_040(uuid,text),private.feedback_staff_040(uuid,uuid,text) to authenticated;

create table public.staff_feedback_040 (
 id uuid primary key default gen_random_uuid(),team_id uuid not null,athlete_id uuid not null,
 author uuid not null default auth.uid(),log_id uuid references public.training_logs(id) on delete set null,
 body text not null check(length(btrim(body)) between 1 and 2000),
 created_at timestamptz not null default now(),edited_at timestamptz,
 foreign key(team_id,athlete_id) references public.athletes(team_id,id) on delete cascade
);
create table public.feedback_receipts_040 (
 message_id uuid not null references public.staff_feedback_040(id) on delete cascade,
 reader uuid not null default auth.uid(),read_at timestamptz not null default now(),primary key(message_id,reader)
);
alter table public.staff_feedback_040 enable row level security;
alter table public.feedback_receipts_040 enable row level security;
revoke all on public.staff_feedback_040,public.feedback_receipts_040 from public,anon,authenticated;
grant select on public.staff_feedback_040,public.feedback_receipts_040 to authenticated;
grant insert(team_id,athlete_id,log_id,body),update(body) on public.staff_feedback_040 to authenticated;
grant insert(message_id) on public.feedback_receipts_040 to authenticated;
create policy feedback_read_040 on public.staff_feedback_040 for select to authenticated
 using(private.development_self_038(team_id,athlete_id) or private.feedback_staff_040(team_id,athlete_id,'read'));
create policy feedback_insert_040 on public.staff_feedback_040 for insert to authenticated with check(
 author=auth.uid() and (private.development_self_038(team_id,athlete_id) or private.feedback_staff_040(team_id,athlete_id,'create'))
);
create policy feedback_edit_040 on public.staff_feedback_040 for update to authenticated
 using(author=auth.uid() and (private.development_self_038(team_id,athlete_id) or private.feedback_staff_040(team_id,athlete_id,'edit')));
create policy receipts_read_040 on public.feedback_receipts_040 for select to authenticated
 using(exists(select 1 from public.staff_feedback_040 m where m.id=message_id));
create policy receipts_add_040 on public.feedback_receipts_040 for insert to authenticated with check(
 reader=auth.uid() and exists(select 1 from public.staff_feedback_040 m where m.id=message_id and m.author<>auth.uid())
);
create index feedback_by_athlete_040 on public.staff_feedback_040(team_id,athlete_id,created_at);

create function private.feedback_check_040() returns trigger language plpgsql security definer set search_path='' as $$
begin
 if new.log_id is not null and not exists(select 1 from public.training_logs l where l.id=new.log_id and l.team_id=new.team_id and l.athlete_id=new.athlete_id)
 then raise exception 'Diary is outside this conversation' using errcode='42501';end if;
 if tg_op='UPDATE' and new.body is distinct from old.body then new.edited_at:=now();end if;
 return new;
end $$;
revoke all on function private.feedback_check_040() from public,anon,authenticated;
create trigger feedback_check_040 before insert or update on public.staff_feedback_040 for each row execute function private.feedback_check_040();

create function private.feedback_notify_040() returns trigger language plpgsql security definer set search_path='' as $$
begin
 insert into public.notifications(team_id,user_id,notification_type,title,body,reference_id)
 select distinct new.team_id,r.user_id,'training','指導メッセージが届きました','記録タブの指導履歴をご確認ください。',null::uuid
 from (
  select x.user_id from public.athletes x join public.team_members m on m.team_id=x.team_id and m.user_id=x.user_id
   where x.team_id=new.team_id and x.id=new.athlete_id and x.status='active'
  union
  select s.user_id from public.wellness_staff s
   left join public.staff_permissions_040 p on p.team_id=s.team_id and p.user_id=s.user_id
   where s.team_id=new.team_id and s.athlete_id=new.athlete_id and private.wellness_staff_allowed_039(s.team_id,s.user_id)
   and (p.feedback_read or (p.user_id is null and exists(select 1 from public.team_members m
    where m.team_id=s.team_id and m.user_id=s.user_id and m.role='coach')))
 ) r where r.user_id<>new.author;
 return null;
end $$;
revoke all on function private.feedback_notify_040() from public,anon,authenticated;
create trigger feedback_notify_040 after insert on public.staff_feedback_040 for each row execute function private.feedback_notify_040();

create policy staff_feedback_notice_040 on public.notifications for select to authenticated
 using(user_id=auth.uid() and notification_type='training' and title='指導メッセージが届きました' and private.staff_capability_040(team_id,'read'));

create function private.remove_staff_health_assignment_040() returns trigger language plpgsql set search_path='' as $$
begin
 delete from public.wellness_staff where team_id=old.team_id and user_id=old.user_id;
 return old;
end $$;
revoke all on function private.remove_staff_health_assignment_040() from public,anon,authenticated;
create trigger remove_staff_health_assignment_040 after delete on public.staff_permissions_040
for each row execute function private.remove_staff_health_assignment_040();

create function private.staff_dashboard_access_040(t uuid) returns boolean
language sql stable security definer set search_path='' as $$
 select private.staff_capability_040(t,'dashboard') or (public.is_team_coach(t)
  and not exists(select 1 from public.staff_permissions_040 p where p.team_id=t and p.user_id=auth.uid()))
$$;
revoke all on function private.staff_dashboard_access_040(uuid) from public,anon,authenticated;

create function public.staff_threads_040() returns table(team_id uuid,athlete_id uuid,label text,can_create boolean,can_edit boolean,logs jsonb)
language sql stable security definer set search_path='' as $$
 select s.team_id,s.athlete_id,t.name||' ／ '||a.name,
  private.feedback_staff_040(s.team_id,s.athlete_id,'create'),private.feedback_staff_040(s.team_id,s.athlete_id,'edit'),
  coalesce((select jsonb_agg(to_jsonb(r)) from (
   select l.id,l.log_date,l.session_kind from public.training_logs l
   where l.team_id=s.team_id and l.athlete_id=s.athlete_id order by l.log_date desc,l.id desc limit 30) r),'[]'::jsonb)
 from public.wellness_staff s join public.teams t on t.id=s.team_id
 join public.athletes a on a.team_id=s.team_id and a.id=s.athlete_id and a.status='active'
 where s.user_id=auth.uid() and private.feedback_staff_040(s.team_id,s.athlete_id,'read')
 order by t.name,a.name
$$;
revoke all on function public.staff_threads_040() from public,anon,authenticated;
grant execute on function public.staff_threads_040() to authenticated;

create function public.staff_workspace_040() returns table(team_id uuid,label text)
language sql stable security definer set search_path='' as $$
 select t.id,t.name from public.teams t where auth.uid() is not null
 and private.staff_dashboard_access_040(t.id) order by t.name
$$;
create function public.staff_dashboard_040(t uuid,day date) returns jsonb
language plpgsql security definer set search_path='' as $$
declare payload jsonb;
begin
 if auth.uid() is null or t is null or day is null or not private.staff_dashboard_access_040(t)
 then raise exception 'Dashboard access denied' using errcode='42501';end if;
 select jsonb_build_object(
  'athletes',coalesce((select jsonb_agg(jsonb_build_object('id',x.id,'name',x.name,'event',x.event,'grade',x.grade,'competition_category',x.competition_category,'group_name',g.group_name,
    'locations',coalesce((select jsonb_agg(l.name order by l.name) from public.athlete_locations a join public.team_locations l on l.team_id=a.team_id and l.id=a.location_id where a.team_id=t and a.athlete_id=x.id),'[]'::jsonb),
    'feedback',private.feedback_staff_040(t,x.id,'read'),'feedback_create',private.feedback_staff_040(t,x.id,'create'),'feedback_edit',private.feedback_staff_040(t,x.id,'edit'))) from public.athletes x left join public.staff_training_groups_040 g on g.team_id=x.team_id and g.athlete_id=x.id where x.team_id=t and x.status='active'),'[]'::jsonb),
  'logs',coalesce((select jsonb_agg(jsonb_build_object('id',l.id,'athlete_id',l.athlete_id,'log_date',l.log_date,'duration_minutes',l.duration_minutes,'distance_km',l.distance_km,'intensity',l.intensity,'session_kind',l.session_kind))
   from public.training_logs l where l.team_id=t and exists(select 1 from public.athletes ax where ax.team_id=t and ax.id=l.athlete_id and ax.status='active') and l.log_date between least(day-34,date_trunc('month',day)::date) and day),'[]'::jsonb),
  'records',coalesce((select jsonb_agg(jsonb_build_object('athlete_id',r.athlete_id,'event',r.event,'result_unit',r.result_unit,'result_value',r.result_value,'competition_date',r.competition_date,'wind',r.wind,'official',r.official,'approval_status',r.approval_status))
   from public.competition_records r where r.team_id=t and exists(select 1 from public.athletes ax where ax.team_id=t and ax.id=r.athlete_id and ax.status='active') and r.official and r.approval_status='approved' and r.result_value>0),'[]'::jsonb),
  'goals',coalesce((select jsonb_agg(to_jsonb(g)-'team_id') from public.athlete_goals g where g.team_id=t and exists(select 1 from public.athletes ax where ax.team_id=t and ax.id=g.athlete_id and ax.status='active')),'[]'::jsonb),
  'standards',coalesce((select jsonb_agg(to_jsonb(s)-'team_id') from public.meet_standards s where s.team_id=t),'[]'::jsonb),
  'reviews',coalesce((select jsonb_agg(jsonb_build_object('athlete_id',v.athlete_id,'standard_id',v.standard_id)) from public.standard_reviews v where v.team_id=t and exists(select 1 from public.athletes ax where ax.team_id=t and ax.id=v.athlete_id and ax.status='active')),'[]'::jsonb),
  'meets',coalesce((select jsonb_agg(jsonb_build_object('title',e.title,'event_date',e.event_date) order by e.event_date) from public.team_events e
   where e.team_id=t and not e.cancelled and e.event_type='competition' and e.event_date>=day and e.event_date<=day+366),'[]'::jsonb),
  'health',coalesce((select jsonb_object_agg(x.id,public.read_health_040(t,x.id,day,day,array['condition','fatigue','sleep_hours','sleep_quality','soreness','hrv','resting_hr','pain','comment']))
   from public.athletes x where x.team_id=t and x.status='active' and exists(select 1 from public.wellness_staff s where s.team_id=t and s.athlete_id=x.id and s.user_id=auth.uid())),'{}'::jsonb)
 ) into payload;
 return payload;
end $$;
revoke all on function public.staff_workspace_040(),public.staff_dashboard_040(uuid,date) from public,anon,authenticated;
grant execute on function public.staff_workspace_040(),public.staff_dashboard_040(uuid,date) to authenticated;

commit;
