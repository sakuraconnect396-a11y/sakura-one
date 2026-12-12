begin;

create table public.training_team_settings (
 team_id uuid primary key references public.teams(id) on delete cascade,
 team_kind text not null default 'club' check(team_kind in ('club','middle_school','high_school','university','company','individual')),
 show_fees boolean not null default true, show_guardians boolean not null default true,
 morning_fields text[] not null default array['condition','sleep_hours','sleep_quality','fatigue','soreness','resting_hr','hrv','pain','comment']
 check(morning_fields <@ array['condition','sleep_hours','sleep_quality','fatigue','soreness','resting_hr','hrv','weight','pain','comment']::text[])
);

create table public.wellness_age_settings (
 team_id uuid not null,athlete_id uuid not null,
 age_band text not null check(age_band in ('unknown','minor','adult')),
 primary key(team_id,athlete_id),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id) on delete cascade
);

create table public.wellness_staff (
 team_id uuid not null,athlete_id uuid not null,user_id uuid not null references auth.users(id) on delete cascade,
 primary key(team_id,athlete_id,user_id),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id) on delete cascade
);

create table public.wellness_preferences (
 team_id uuid not null,athlete_id uuid not null,field text not null,
 scope text not null check(scope in ('private','staff','guardian','both')),
 primary key(team_id,athlete_id,field),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id) on delete cascade,
 check(field in ('condition','sleep_hours','sleep_quality','fatigue','soreness','resting_hr','hrv','weight','pain','comment')),
 check(field<>'weight' or scope in ('private','staff'))
);

create table public.wellness_entries (
 team_id uuid not null,athlete_id uuid not null,recorded_on date not null,field text not null,
 numeric_value numeric(8,2),text_value text,
 primary key(team_id,athlete_id,recorded_on,field),
 foreign key(team_id,athlete_id,field) references public.wellness_preferences(team_id,athlete_id,field) on delete restrict,
 check(case field
  when 'condition' then numeric_value between 1 and 5 and numeric_value=trunc(numeric_value) and text_value is null
  when 'sleep_quality' then numeric_value between 1 and 5 and numeric_value=trunc(numeric_value) and text_value is null
  when 'sleep_hours' then numeric_value between 0 and 24 and text_value is null
  when 'fatigue' then numeric_value between 0 and 10 and numeric_value=trunc(numeric_value) and text_value is null
  when 'soreness' then numeric_value between 0 and 10 and numeric_value=trunc(numeric_value) and text_value is null
  when 'resting_hr' then numeric_value between 1 and 300 and text_value is null
  when 'hrv' then numeric_value between 0 and 999 and text_value is null
  when 'weight' then numeric_value between 1 and 500 and text_value is null
  when 'pain' then numeric_value is null and length(btrim(text_value)) between 1 and 500
  when 'comment' then numeric_value is null and length(btrim(text_value)) between 1 and 1000
  else false end is true)
);

alter table public.training_team_settings enable row level security;
alter table public.wellness_age_settings enable row level security;
alter table public.wellness_staff enable row level security;
alter table public.wellness_preferences enable row level security;
alter table public.wellness_entries enable row level security;
revoke all on public.training_team_settings,public.wellness_age_settings,public.wellness_staff,public.wellness_preferences,public.wellness_entries from public,anon,authenticated;
grant select,insert on public.training_team_settings,public.wellness_age_settings,public.wellness_staff,public.wellness_preferences,public.wellness_entries to authenticated;
grant update(team_kind,show_fees,show_guardians,morning_fields) on public.training_team_settings to authenticated;
grant update(age_band) on public.wellness_age_settings to authenticated;
grant update(scope) on public.wellness_preferences to authenticated;
grant update(numeric_value,text_value) on public.wellness_entries to authenticated;
grant delete on public.wellness_staff,public.wellness_entries to authenticated;

-- A regular athlete or guardian account cannot be designated as staff within that team.
create function private.wellness_staff_allowed_039(t uuid,u uuid) returns boolean
language sql stable security definer set search_path='' as $$
 select not exists(select 1 from public.team_members m where m.user_id=u and m.role in ('athlete','parent'))
 or exists(select 1 from public.team_members m where m.team_id=t and m.user_id=u and m.role='coach')
$$;
revoke all on function private.wellness_staff_allowed_039(uuid,uuid) from public,anon,authenticated;
grant execute on function private.wellness_staff_allowed_039(uuid,uuid) to authenticated;

create policy settings_read_039 on public.training_team_settings for select to authenticated using(public.is_team_member(team_id));
create policy settings_manage_039 on public.training_team_settings for all to authenticated using(public.is_team_coach(team_id)) with check(public.is_team_coach(team_id));
create policy age_read_039 on public.wellness_age_settings for select to authenticated using(private.development_self_038(team_id,athlete_id));
create policy age_manage_039 on public.wellness_age_settings for all to authenticated using(public.is_team_coach(team_id)) with check(public.is_team_coach(team_id));
create policy staff_own_039 on public.wellness_staff for select to authenticated using(user_id=auth.uid());
create policy staff_manage_039 on public.wellness_staff for all to authenticated using(public.is_team_coach(team_id))
 with check(public.is_team_coach(team_id) and private.wellness_staff_allowed_039(team_id,user_id));

create function private.wellness_enabled_039(t uuid,a uuid,f text) returns boolean language sql stable security definer set search_path='' as $$
 select f=any(coalesce((select s.morning_fields from public.training_team_settings s where s.team_id=t),
   array['condition','sleep_hours','sleep_quality','fatigue','soreness','resting_hr','hrv','pain','comment']))
 and (f<>'weight' or exists(select 1 from public.wellness_age_settings p where p.team_id=t and p.athlete_id=a and p.age_band='adult'))
$$;
create function private.wellness_shared_039(t uuid,a uuid,f text) returns boolean language sql stable security definer set search_path='' as $$
 select auth.uid() is not null and private.wellness_enabled_039(t,a,f) and exists(
  select 1 from public.wellness_preferences p join public.athletes x on x.team_id=p.team_id and x.id=p.athlete_id and x.status='active'
  where p.team_id=t and p.athlete_id=a and p.field=f and (
    (p.scope in ('staff','both') and private.wellness_staff_allowed_039(t,auth.uid()) and exists(select 1 from public.wellness_staff s where s.team_id=t and s.athlete_id=a and s.user_id=auth.uid()))
    or
    (f<>'weight' and p.scope in ('guardian','both') and public.is_team_member(t)
     and exists(select 1 from public.wellness_age_settings age where age.team_id=t and age.athlete_id=a and age.age_band='minor')
     and exists(select 1 from public.parent_links l where l.team_id=t and l.athlete_id=a and l.parent_user_id=auth.uid())
     and exists(select 1 from public.team_members m where m.team_id=t and m.user_id=auth.uid() and m.role='parent')
     and coalesce((select s.show_guardians from public.training_team_settings s where s.team_id=t),true))
  )
 )
$$;
revoke all on function private.wellness_enabled_039(uuid,uuid,text),private.wellness_shared_039(uuid,uuid,text) from public,anon,authenticated;
grant execute on function private.wellness_enabled_039(uuid,uuid,text),private.wellness_shared_039(uuid,uuid,text) to authenticated;

create policy preference_own_039 on public.wellness_preferences for all to authenticated
 using(private.development_self_038(team_id,athlete_id))
 with check(private.development_self_038(team_id,athlete_id) and (scope='private' or private.wellness_enabled_039(team_id,athlete_id,field)));
create policy wellness_read_039 on public.wellness_entries for select to authenticated
 using(private.development_self_038(team_id,athlete_id) or private.wellness_shared_039(team_id,athlete_id,field));
create policy wellness_write_039 on public.wellness_entries for all to authenticated
 using(private.development_self_038(team_id,athlete_id))
 with check(private.development_self_038(team_id,athlete_id) and private.wellness_enabled_039(team_id,athlete_id,field));

-- One request per morning. Omitted fields are preserved, explicit null clears a field.
create function public.save_morning_check_039(t uuid,a uuid,d date,entries jsonb,shares jsonb) returns void
language plpgsql security invoker set search_path='' as $$
declare item record;
begin
 if not private.development_self_038(t,a) or d is null or jsonb_typeof(entries) is distinct from 'object' or jsonb_typeof(shares) is distinct from 'object' or (entries='{}'::jsonb and shares='{}'::jsonb)
 then raise exception 'Invalid morning check' using errcode='42501'; end if;
 for item in select key,value from pg_catalog.jsonb_each(shares) loop
  insert into public.wellness_preferences(team_id,athlete_id,field,scope) values(t,a,item.key,item.value #>> '{}')
  on conflict(team_id,athlete_id,field) do update set scope=excluded.scope;
 end loop;
 for item in select key,value from pg_catalog.jsonb_each(entries) loop
  if item.value='null'::jsonb then
   delete from public.wellness_entries where team_id=t and athlete_id=a and recorded_on=d and field=item.key;
  else
   insert into public.wellness_entries(team_id,athlete_id,recorded_on,field,numeric_value,text_value)
   values(t,a,d,item.key,case when jsonb_typeof(item.value)='number' then (item.value #>> '{}')::numeric end,
    case when jsonb_typeof(item.value)='string' then item.value #>> '{}' end)
   on conflict(team_id,athlete_id,recorded_on,field) do update
   set numeric_value=excluded.numeric_value,text_value=excluded.text_value;
  end if;
 end loop;
end $$;
revoke all on function public.save_morning_check_039(uuid,uuid,date,jsonb,jsonb) from public,anon,authenticated;
grant execute on function public.save_morning_check_039(uuid,uuid,date,jsonb,jsonb) to authenticated;

-- Only a named assignee can ask for their current roster. Session data still uses its own RLS.
create function public.my_wellness_assignments_039() returns table(team_id uuid,athlete_id uuid,label text)
language sql stable security definer set search_path='' as $$
 select s.team_id,s.athlete_id,t.name||' ／ '||a.name
 from public.wellness_staff s join public.teams t on t.id=s.team_id
 join public.athletes a on a.team_id=s.team_id and a.id=s.athlete_id and a.status='active'
 where s.user_id=auth.uid() and private.wellness_staff_allowed_039(s.team_id,s.user_id) and exists(select 1 from public.wellness_preferences p where p.team_id=s.team_id
  and p.athlete_id=s.athlete_id and p.scope in ('staff','both') and private.wellness_enabled_039(p.team_id,p.athlete_id,p.field))
 order by t.name,a.name
$$;
revoke all on function public.my_wellness_assignments_039() from public,anon,authenticated;
grant execute on function public.my_wellness_assignments_039() to authenticated;

alter table public.training_logs add column session_kind text,
 add check(session_kind in ('early','morning','afternoon','evening','other','rest'));
grant select(session_kind),update(session_kind) on public.training_logs to authenticated;
-- duration_minutes exists in production and remains the source of truth.

create function public.save_training_session_039(
 p_request_id uuid,p_team_id uuid,p_athlete_id uuid,p_log_date date,p_detail text,p_metrics jsonb,p_scores jsonb,
 p_location_id uuid,p_environment jsonb,p_session_kind text,p_duration int,p_edit boolean
) returns uuid language plpgsql security invoker set search_path='' as $$
declare existing public.training_logs%rowtype; saved uuid; had_row boolean;
begin
 if p_edit is null or not private.development_self_038(p_team_id,p_athlete_id)
 then raise exception 'Only the athlete can save a session' using errcode='42501'; end if;
 if p_duration<0 or p_duration>1440 or (p_session_kind='rest' and
  (p_duration is distinct from 0 or coalesce((p_scores->>'distance_km')::numeric,0)<>0 or p_scores->>'intensity' is not null))
 then raise exception 'Invalid training duration or rest entry' using errcode='22023'; end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_request_id::text,0));
 -- Avoid table-wide SELECT privileges. Some legacy columns are deliberately inaccessible.
 select session_kind,duration_minutes into existing.session_kind,existing.duration_minutes
 from public.training_logs where id=p_request_id and team_id=p_team_id and athlete_id=p_athlete_id;
 had_row:=found;
 if p_edit then
  saved:=public.edit_training_diary_with_environment(p_team_id,p_athlete_id,p_request_id,p_log_date,p_detail,p_metrics,p_scores,p_location_id,p_environment);
 else
  saved:=public.create_training_diary_with_environment(p_request_id,p_team_id,p_athlete_id,p_log_date,p_detail,p_metrics,p_scores,p_location_id,p_environment);
 end if;
 if had_row and not p_edit then
  if existing.session_kind is distinct from p_session_kind or existing.duration_minutes is distinct from p_duration
  then raise exception 'Request identity already used with a different session'; end if;
 else
  update public.training_logs set session_kind=p_session_kind,duration_minutes=p_duration
  where id=saved and team_id=p_team_id and athlete_id=p_athlete_id;
  if not found then raise exception 'Session save failed'; end if;
 end if;
 return saved;
end $$;
revoke all on function public.save_training_session_039(uuid,uuid,uuid,date,text,jsonb,jsonb,uuid,jsonb,text,int,boolean) from public,anon,authenticated;
grant execute on function public.save_training_session_039(uuid,uuid,uuid,date,text,jsonb,jsonb,uuid,jsonb,text,int,boolean) to authenticated;

commit;
