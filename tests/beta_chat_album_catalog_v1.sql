-- Run after staged chat/album drafts on disposable upgraded_restore only.
do $$
declare n text;
begin
 if current_database() <> 'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true' then raise exception 'Isolated restore required'; end if;
 foreach n in array array['chat_rooms','chat_room_members','chat_messages','team_albums','album_media'] loop
 if not exists(select 1 from pg_class where oid=to_regclass('public.'||n) and relrowsecurity) then raise exception 'Missing RLS: %',n; end if;
 if has_table_privilege('anon','public.'||n,'SELECT') then raise exception 'Anonymous read: %',n; end if;
 if not has_table_privilege('authenticated','public.'||n,'SELECT') then raise exception 'Missing authenticated read: %',n; end if;
 end loop;
 if not exists(select 1 from storage.buckets where id='sakura-albums' and not public) then raise exception 'Private bucket missing'; end if;
 foreach n in array array['public.reserve_album_upload_v1(uuid,uuid,text,text,bigint)','private.finalize_album_upload_v1(uuid,uuid)','private.request_album_delete_v1(uuid)','private.release_album_quota_v1(uuid)'] loop
 if to_regprocedure(n) is null then raise exception 'Missing function: %',n; end if;
 if has_function_privilege('anon',n,'EXECUTE') or has_function_privilege('authenticated',n,'EXECUTE') then raise exception 'Premature client activation: %',n; end if;
 end loop;
 if not exists(select 1 from pg_trigger where tgrelid='public.album_media'::regclass and tgname='album_quota_insert_v1' and tgenabled='O') then raise exception 'Quota trigger missing'; end if;
 if not exists(select 1 from pg_policies where schemaname='public' and tablename='album_media' and policyname='album_media_ready_guard_v1' and permissive='RESTRICTIVE') then raise exception 'Pending media guard missing'; end if;
 foreach n in array array['sakura_album_read_guard_v1','sakura_album_insert_guard_v1','sakura_album_update_guard_v1','sakura_album_delete_guard_v1'] loop
 if not exists(select 1 from pg_policies where schemaname='storage' and tablename='objects' and policyname=n and permissive='RESTRICTIVE') then raise exception 'Missing storage guard: %',n; end if;
 end loop;
 raise notice 'PASS: chat/album catalog assertions';
end $$;
