begin;
create role authenticated;
create table public.team_members(team_id uuid,user_id uuid references auth.users,role text,unique(team_id,user_id,role));
create table public.athletes(id uuid primary key,team_id uuid,status text,user_id uuid references auth.users);
create table public.parent_links(team_id uuid,athlete_id uuid references public.athletes,parent_user_id uuid references auth.users,unique(team_id,athlete_id,parent_user_id));
create table public.team_invites(id uuid primary key,code uuid unique,team_id uuid,athlete_id uuid references public.athletes,role text,used_at timestamptz,used_by uuid,revoked_at timestamptz,expires_at timestamptz);
insert into public.athletes values(gen_random_uuid(),gen_random_uuid(),'active',null);
insert into public.team_members select team_id, :'coach', 'coach' from public.athletes;
insert into public.team_invites select gen_random_uuid(),gen_random_uuid(),team_id,id,r,null,null,null,now()+interval '1 day' from public.athletes cross join unnest(array['athlete','parent']) r;
select code as athlete_code from team_invites where role='athlete' \gset
select code as parent_code from team_invites where role='parent' \gset
