-- Extend the diary fixture for combined schema compatibility; synthetic only.
alter table public.athletes add column grade text;
-- Match production's column-level access rather than granting future columns implicitly.
revoke select,insert on public.training_logs from authenticated;
grant select(id,team_id,athlete_id,log_date,detail,times,distance_km,intensity,condition),insert(id,team_id,athlete_id,log_date,detail,times,distance_km,intensity,condition) on public.training_logs to authenticated;
revoke select on public.athletes from authenticated;
grant select(id,team_id,user_id,status,name,event,grade) on public.athletes to authenticated;

create table auth.users(id uuid primary key);
-- Constraints observed in the production catalog; user identities below are fabricated.
insert into auth.users(id)
select ('10000000-0000-0000-0000-' || lpad(i::text,12,'0'))::uuid
from generate_series(1,5) i;
insert into auth.users(id) values
 ('62000000-0000-0000-0000-000000000001'),
 ('62000000-0000-0000-0000-000000000002'),
 ('62000000-0000-0000-0000-000000000003'),
 ('62000000-0000-0000-0000-000000000004');
alter table public.team_members add foreign key (team_id) references public.teams(id),
 add foreign key (user_id) references auth.users(id);
alter table public.athletes add foreign key (team_id) references public.teams(id),
 add foreign key (user_id) references auth.users(id),
 add unique (team_id,user_id);
create table public.team_events(team_id uuid,id uuid,event_type text,cancelled boolean,attendance_required boolean,event_date date,primary key(team_id,id));
create table public.event_attendance(team_id uuid,event_id uuid,athlete_id uuid,status text,updated_by uuid,primary key(team_id,event_id,athlete_id));
alter table public.team_events drop constraint team_events_pkey,
 add primary key(id),add unique(team_id,id),add foreign key(team_id) references public.teams(id);
alter table public.event_attendance
 add column related_event_id uuid,
 add foreign key (team_id,event_id) references public.team_events(team_id,id) on delete cascade,
 add foreign key (team_id,related_event_id) references public.team_events(team_id,id),
 add foreign key (team_id,athlete_id) references public.athletes(team_id,id),
 add foreign key (updated_by) references auth.users(id);
create table public.notifications(team_id uuid,user_id uuid,notification_type text,title text,body text,reference_id uuid);
create function public.can_manage_attendance(t uuid,a uuid) returns boolean language sql security definer set search_path='' as $$select public.is_team_member(t) and exists(select 1 from public.athletes x where x.team_id=t and x.id=a and x.status='active' and (x.user_id=auth.uid() or exists(select 1 from public.parent_links l where l.team_id=t and l.athlete_id=a and l.parent_user_id=auth.uid())))$$;
create table public.competition_records(
 id uuid primary key default gen_random_uuid(),team_id uuid,athlete_id uuid,event text,
 result_value numeric,result_unit text,competition_date date,approval_status text,official boolean
);
