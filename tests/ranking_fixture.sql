-- Isolated synthetic database; never production.
create role anon;
create role authenticated;
create schema auth;
grant usage on schema auth to authenticated,anon;
create function auth.uid() returns uuid language sql stable as $$select nullif(current_setting('request.jwt.claim.sub',true),'')::uuid$$;
create table public.teams(id uuid primary key);
create table public.team_members(team_id uuid,user_id uuid,role text,primary key(team_id,user_id,role));
create table public.athletes(team_id uuid,id uuid,user_id uuid,status text,name text,grade text,primary key(team_id,id));
create table public.parent_links(team_id uuid,athlete_id uuid,parent_user_id uuid);
create table public.training_logs(team_id uuid,athlete_id uuid,log_date date,distance_km numeric);
create function public.is_team_member(t uuid) returns boolean language sql security definer set search_path='' as $$select exists(select 1 from public.team_members m where m.team_id=t and m.user_id=auth.uid())$$;
create function public.is_team_coach(t uuid) returns boolean language sql security definer set search_path='' as $$select exists(select 1 from public.team_members m where m.team_id=t and m.user_id=auth.uid() and m.role='coach')$$;
create function public.can_manage_attendance(t uuid,a uuid) returns boolean language sql security definer set search_path='' as $$select public.is_team_member(t) and exists(select 1 from public.athletes x where x.team_id=t and x.id=a and x.status='active' and (x.user_id=auth.uid() or exists(select 1 from public.parent_links l where l.team_id=t and l.athlete_id=a and l.parent_user_id=auth.uid())))$$;
create table public.competition_records(
 id uuid primary key default gen_random_uuid(),team_id uuid,athlete_id uuid,event text,
 result_value numeric,result_unit text,competition_date date,approval_status text,official boolean
);
