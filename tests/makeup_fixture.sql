-- Disposable PostgreSQL only; never run against production.
create role anon;
create role authenticated;
create schema auth;
create table auth.users(id uuid primary key);
create function auth.uid() returns uuid language sql stable as $$select nullif(current_setting('request.jwt.claim.sub',true),'')::uuid$$;
grant usage on schema auth to authenticated,anon;
create table public.team_members(team_id uuid,user_id uuid,role text,primary key(team_id,user_id,role));
create table public.athletes(team_id uuid,id uuid,user_id uuid,status text,primary key(team_id,id));
create table public.parent_links(team_id uuid,athlete_id uuid,parent_user_id uuid);
create table public.team_events(team_id uuid,id uuid,event_type text,cancelled boolean,attendance_required boolean,event_date date,primary key(team_id,id));
create table public.event_attendance(team_id uuid,event_id uuid,athlete_id uuid,status text,updated_by uuid,primary key(team_id,event_id,athlete_id));
create table public.notifications(team_id uuid,user_id uuid,notification_type text,title text,body text,reference_id uuid);
create function public.is_team_coach(t uuid) returns boolean language sql security definer set search_path='' as $$select exists(select 1 from public.team_members where team_id=t and user_id=auth.uid() and role='coach')$$;
create function public.can_manage_attendance(t uuid,a uuid) returns boolean language sql security definer set search_path='' as $$select exists(select 1 from public.athletes x where x.team_id=t and x.id=a and x.status='active' and (x.user_id=auth.uid() or exists(select 1 from public.parent_links l where l.team_id=t and l.athlete_id=a and l.parent_user_id=auth.uid())) and exists(select 1 from public.team_members m where m.team_id=t and m.user_id=auth.uid()))$$;
