-- Isolated restore only. Client upload remains disabled.
begin;
do $$ begin
 if current_database() <> 'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true' then
 raise exception 'Isolated restore required'; end if;
end $$;
alter table public.album_media add column upload_state text not null default 'ready'
 check(upload_state in ('pending','ready','failed'));
alter table public.album_media alter column upload_state set default 'pending';
create index album_media_pending_expiry_v1 on public.album_media(created_at) where upload_state='pending';
create policy album_media_ready_guard_v1 on public.album_media as restrictive for select to authenticated
 using(upload_state='ready');
-- Existing storage read policies join album_media and therefore respect this guard.
-- Return only expired reservation metadata to trusted maintenance, never delete
-- storage rows directly: object deletion must use the Storage API.
create function private.expired_album_reservations_v1()
returns table(media_id uuid,object_path text)
language sql stable security definer set search_path='' as $$
 select id,storage_path from public.album_media
 where upload_state='pending' and created_at < now()-interval '24 hours'
 order by created_at,id limit 100
$$;
revoke all on function private.expired_album_reservations_v1() from public,anon,authenticated;
-- Finalization, quotas and Storage API cleanup remain prerequisites for activation.
commit;
