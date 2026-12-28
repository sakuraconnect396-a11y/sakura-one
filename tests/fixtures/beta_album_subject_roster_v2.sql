-- Disposable enlarged roster fixture; match composite team-member key.
do $$ begin
 if current_database()<>'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true' then raise exception 'Isolated restore required';end if;
end $$;
alter table public.team_members drop constraint team_members_pkey;
alter table public.team_members add primary key(team_id,user_id,role);
create table public.athletes(team_id uuid not null references public.teams(id),id uuid not null,user_id uuid references auth.users(id),status text not null,name text not null,primary key(team_id,id));
create table public.parent_links(team_id uuid not null,athlete_id uuid not null,parent_user_id uuid not null references auth.users(id),primary key(team_id,athlete_id,parent_user_id),foreign key(team_id,athlete_id) references public.athletes(team_id,id));
alter table public.athletes enable row level security;
alter table public.parent_links enable row level security;
revoke all on public.athletes,public.parent_links from public,anon,authenticated;
