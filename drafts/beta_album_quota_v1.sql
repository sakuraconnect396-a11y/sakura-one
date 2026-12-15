-- Isolated rehearsal only. Limits are provisional, not provider billing guarantees.
begin;
do $$ begin
 if current_database() <> 'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true' then
 raise exception 'Isolated restore required'; end if;
end $$;
create function private.guard_album_quota_v1()
returns trigger language plpgsql security definer set search_path='' as $$
declare total_bytes numeric; team_bytes numeric;
begin
 -- Serialize reservations globally, including concurrent teams.
 perform pg_catalog.pg_advisory_xact_lock(741852,1);
 select coalesce(sum(file_size),0),coalesce(sum(file_size) filter(where team_id=new.team_id),0)
 into total_bytes,team_bytes from public.album_media;
 if new.file_size is null or new.file_size<=0 or new.file_size>52428800 then
 raise exception 'Invalid file size' using errcode='22023'; end if;
 if total_bytes+new.file_size>524288000 or team_bytes+new.file_size>104857600 then
 raise exception 'Album storage quota exceeded' using errcode='23514'; end if;
 return new;
end $$;
revoke all on function private.guard_album_quota_v1() from public,anon,authenticated;
create trigger album_quota_insert_v1 before insert on public.album_media
for each row execute function private.guard_album_quota_v1();
-- All states count until verified object cleanup. No direct client updates granted.
-- Actual storage usage, orphan objects, transaction isolation and concurrent
-- reservations require integration tests before activation.
commit;
