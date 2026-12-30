-- Minimal reconstructed live column shape; not a real-data schema copy.
create table public.team_events(
 id uuid primary key,team_id uuid not null references public.teams,title text not null,event_type text not null,
 event_date date not null,end_date date,start_time time,end_time time,location text,notes text,attendance_required boolean not null default true,
 cancelled boolean not null default false,calendar_closure boolean not null default false,calendar_location_id uuid,
 unique(team_id,id),foreign key(team_id,calendar_location_id) references public.team_locations(team_id,id));
create table public.event_attendance(team_id uuid not null,event_id uuid not null,athlete_id uuid not null,status text not null,reason text,
 related_event_id uuid,updated_at timestamptz not null default now(),primary key(team_id,event_id,athlete_id),
 foreign key(team_id,event_id) references public.team_events(team_id,id), foreign key(team_id,athlete_id) references public.athletes(team_id,id),
 foreign key(team_id,related_event_id) references public.team_events(team_id,id));
create table public.makeup_requests(id uuid primary key default gen_random_uuid(),team_id uuid not null,athlete_id uuid not null,source_event_id uuid not null,target_event_id uuid not null,status text not null check(status in ('pending','approved','rejected')));
create table public.training_menus(id uuid primary key,team_id uuid not null references public.teams,training_date date not null,detail text not null,notes text,draft boolean not null default false,unique(team_id,id));
create table public.training_targets(team_id uuid not null,menu_id uuid not null,athlete_id uuid not null,primary key(team_id,menu_id,athlete_id),
 foreign key(team_id,menu_id) references public.training_menus(team_id,id),foreign key(team_id,athlete_id) references public.athletes(team_id,id));
do $$declare t text; begin foreach t in array array['team_events','event_attendance','training_menus','training_targets'] loop
 execute format('alter table public.%I enable row level security',t);
 execute format('grant select,insert,update,delete on public.%I to authenticated',t);
 execute format('create policy fixture_coach_manage on public.%I for all to authenticated using(public.is_team_coach(team_id)) with check(public.is_team_coach(team_id))',t);
end loop; end$$;
create policy fixture_event_member_read on public.team_events for select to authenticated using(public.is_team_member(team_id));
