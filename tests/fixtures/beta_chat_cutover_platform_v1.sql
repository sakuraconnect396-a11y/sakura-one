-- Minimal scoped chat target schema in the disposable legacy room test only.
begin;
do $$ begin
 if current_database()<>'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true'
 then raise exception 'Isolated restore required'; end if;
end $$;
create table public.athletes(team_id uuid,id uuid,user_id uuid,status text,name text);
create table public.parent_links(team_id uuid,athlete_id uuid,parent_user_id uuid);
create table public.team_locations(team_id uuid,id uuid,name text,is_active boolean);
create table public.athlete_locations(team_id uuid,athlete_id uuid,location_id uuid);
commit;
