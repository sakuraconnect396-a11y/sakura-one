-- Isolated development only. Do not register the production scheduler here.
begin;
create table private.reflection_deadlines_052 (
 team_id uuid not null references public.teams(id) on delete cascade,
 period text not null check(period in ('monthly','annual','competition','camp')),
 target_key text not null,
 due_on date,
 remind boolean not null default false check(not remind or due_on is not null),
 primary key(team_id,period,target_key)
);
create table private.reflection_reminder_history_052 (
 team_id uuid not null,
 period text not null,
 target_key text not null,
 athlete_id uuid not null,
 created_at timestamptz not null default now(),
 primary key(team_id,period,target_key,athlete_id),
 foreign key(team_id,period,target_key) references private.reflection_deadlines_052(team_id,period,target_key) on delete cascade,
 foreign key(team_id,athlete_id) references public.athletes(team_id,id) on delete cascade
);
alter table private.reflection_deadlines_052 enable row level security;
alter table private.reflection_reminder_history_052 enable row level security;
revoke all on private.reflection_deadlines_052,private.reflection_reminder_history_052 from public,anon,authenticated;
create index reflection_due_reminders_052 on private.reflection_deadlines_052(due_on) where remind;

create function private.reflection_deadline_target_052(t uuid,a uuid,p text,k text)
returns boolean language plpgsql stable security invoker set search_path='' as $$
begin
 if p='monthly' then return coalesce(k~'^[1-9][0-9]{3}-(0[1-9]|1[0-2])$',false); end if;
 if p='annual' then return coalesce(k~'^[1-9][0-9]{3}$',false); end if;
 if p is null or p not in ('competition','camp') or k is null or k!~'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' then return false; end if;
 return exists(select 1 from public.team_events e where e.team_id=t and e.id=k::uuid and e.event_type=p and not e.cancelled
  and (a is null or exists(select 1 from public.event_attendance ea where ea.team_id=e.team_id and ea.event_id=e.id and ea.athlete_id=a)));
end $$;

create function private.reflection_deadline_enabled_052(t uuid,p text)
returns boolean language sql stable security invoker set search_path='' as $$
 select coalesce((select x.enabled and x.submission_mode='submission' from public.reflection_templates_052 x
 where x.team_id=t and x.period=p order by x.version desc limit 1),false)
$$;

create function public.reflection_deadline_load_052(p_team uuid,p_athlete uuid,p_period text,p_target text)
returns jsonb language plpgsql stable security definer set search_path='' as $$
declare d private.reflection_deadlines_052;
begin
 if auth.uid() is null or (case when p_athlete is null then public.is_team_coach(p_team) is not true
  else private.development_self_038(p_team,p_athlete) is not true end) then raise exception 'Access denied' using errcode='42501'; end if;
 if not private.reflection_deadline_target_052(p_team,p_athlete,p_period,p_target)
    or not private.reflection_deadline_enabled_052(p_team,p_period) then return null; end if;
 if p_athlete is not null and exists(select 1 from public.reflection_records_052 r where r.team_id=p_team
  and r.athlete_id=p_athlete and r.period=p_period and r.target_key=p_target and r.status='memo') then return null; end if;
 select * into d from private.reflection_deadlines_052 where team_id=p_team and period=p_period and target_key=p_target;
 if not found or d.due_on is null then return null; end if;
 return jsonb_build_object('dueOn',d.due_on,'remind',d.remind,'overdue',(now() at time zone 'Asia/Tokyo')::date>d.due_on);
end $$;

create function public.reflection_deadline_save_052(p_team uuid,p_period text,p_target text,p_due date,p_remind boolean)
returns boolean language plpgsql security definer set search_path='' as $$
begin
 if auth.uid() is null or public.is_team_coach(p_team) is not true then raise exception 'Access denied' using errcode='42501'; end if;
 if p_remind is null or (p_remind and p_due is null) or (p_due is not null and not isfinite(p_due)) then
  raise exception 'Invalid deadline' using errcode='22023'; end if;
 perform pg_advisory_xact_lock(hashtextextended(p_team::text||':'||p_period||':'||p_target,52));
 if not private.reflection_deadline_target_052(p_team,null,p_period,p_target)
    or not private.reflection_deadline_enabled_052(p_team,p_period) then
  raise exception 'Submission is not available' using errcode='22023'; end if;
 insert into private.reflection_deadlines_052(team_id,period,target_key,due_on,remind)
 values(p_team,p_period,p_target,p_due,p_remind)
 on conflict(team_id,period,target_key) do update set due_on=excluded.due_on,remind=excluded.remind;
 return true;
end $$;

-- Run by the database scheduler, not via the REST API. Each target is deduplicated per athlete.
create function private.generate_reflection_reminders_052(p_today date default (now() at time zone 'Asia/Tokyo')::date)
returns integer language plpgsql security invoker set search_path='' as $$
declare d private.reflection_deadlines_052; n int; total int:=0;
begin
 if p_today is null or not isfinite(p_today) then raise exception 'Invalid day' using errcode='22023'; end if;
 for d in select * from private.reflection_deadlines_052 where remind and due_on<p_today order by team_id,period,target_key loop
  perform pg_advisory_xact_lock(hashtextextended(d.team_id::text||':'||d.period||':'||d.target_key,52));
  if not private.reflection_deadline_enabled_052(d.team_id,d.period) or not exists(
   select 1 from private.reflection_deadlines_052 q where q.team_id=d.team_id and q.period=d.period and q.target_key=d.target_key
   and q.remind and q.due_on<p_today
  ) then continue; end if;
  with eligible as materialized (
   select a.id,a.user_id from public.athletes a where a.team_id=d.team_id and a.status='active' and a.user_id is not null
    and exists(select 1 from public.team_members m where m.team_id=a.team_id and m.user_id=a.user_id and m.role='athlete')
    and private.reflection_deadline_target_052(d.team_id,a.id,d.period,d.target_key)
    and not exists(select 1 from public.reflection_records_052 r where r.team_id=d.team_id and r.athlete_id=a.id
     and r.period=d.period and r.target_key=d.target_key and r.status in ('submitted','memo'))
  ), inserted as (
   insert into private.reflection_reminder_history_052(team_id,period,target_key,athlete_id)
   select d.team_id,d.period,d.target_key,e.id from eligible e on conflict do nothing returning athlete_id
  )
  insert into public.notifications(team_id,user_id,notification_type,title,body)
  select distinct d.team_id,e.user_id,'system','振り返りが未提出です','アプリの「記録」タブから提出状況をご確認ください。'
  from inserted i join eligible e on e.id=i.athlete_id;
  get diagnostics n=row_count;total:=total+n;
 end loop;
 return total;
end $$;

revoke all on function private.reflection_deadline_target_052(uuid,uuid,text,text),
 private.reflection_deadline_enabled_052(uuid,text),private.generate_reflection_reminders_052(date) from public,anon,authenticated;
revoke all on function public.reflection_deadline_load_052(uuid,uuid,text,text),
 public.reflection_deadline_save_052(uuid,text,text,date,boolean) from public,anon,authenticated;
grant execute on function public.reflection_deadline_load_052(uuid,uuid,text,text),
 public.reflection_deadline_save_052(uuid,text,text,date,boolean) to authenticated;
commit;
