-- Disposable actual-shape subset; location- and athlete-related keys are team-qualified.
create table public.team_locations(id uuid primary key,team_id uuid not null references public.teams,name text not null,is_active boolean not null default true,unique(team_id,id));
create table public.athletes(id uuid primary key,team_id uuid not null references public.teams,name text not null,grade text,event text,status text not null,unique(team_id,id));
create table public.athlete_locations(team_id uuid not null,athlete_id uuid not null,location_id uuid not null,primary key(team_id,athlete_id,location_id),foreign key(team_id,athlete_id) references public.athletes(team_id,id),foreign key(team_id,location_id) references public.team_locations(team_id,id));
DO $$DECLARE t text; BEGIN FOREACH t IN ARRAY ARRAY['team_locations','athletes','athlete_locations'] LOOP
 EXECUTE format('alter table public.%I enable row level security',t);
 EXECUTE format('grant select on public.%I to authenticated',t);
 EXECUTE format('create policy fixture_coach_select on public.%I for select to authenticated using(public.is_team_coach(team_id))',t);
END LOOP; END$$;
insert into auth.users(id,email,email_confirmed_at) select
 ('00000000-0000-4000-8000-'||lpad(n::text,12,'0'))::uuid,'scoped-'||n::text||'@example.invalid',now() from generate_series(301,315) n;
-- Actual-shape session identifiers; no real tokens, email or account.
create table auth.sessions(id uuid primary key,user_id uuid not null references auth.users,not_after timestamptz);
create function auth.jwt() returns jsonb language sql stable as $$select coalesce(nullif(current_setting('request.jwt.claims',true),'')::jsonb,'{}'::jsonb)$$;
insert into auth.sessions(id,user_id) select id,id from auth.users;
