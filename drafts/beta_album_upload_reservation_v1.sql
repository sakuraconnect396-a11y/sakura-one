-- Isolated rehearsal only. Does not open storage write policies.
begin;
do $$ begin
 if current_database() <> 'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true' then
 raise exception 'Isolated restore required'; end if;
end $$;
create function public.reserve_album_upload_v1(p_team uuid,p_album uuid,p_type text,p_name text,p_size bigint)
returns jsonb language plpgsql security definer set search_path='' as $$
declare v_id uuid := gen_random_uuid(); v_path text;
begin
 if auth.uid() is null or not coalesce(public.can_upload_album_media(p_team,p_album),false)
 then raise exception 'Access denied' using errcode='42501'; end if;
 if p_type is null or p_type not in ('photo','video') or p_name is null
 or length(btrim(p_name)) not between 1 and 255 or p_size is null or p_size <= 0
 or p_size > 20971520 then raise exception 'Invalid media metadata' using errcode='22023'; end if;
 v_path := p_team::text||'/'||p_album::text||'/'||v_id::text;
 insert into public.album_media(id,team_id,album_id,media_type,storage_path,file_name,file_size,uploaded_by)
 values(v_id,p_team,p_album,p_type,v_path,p_name,p_size,auth.uid());
 return jsonb_build_object('id',v_id,'path',v_path);
end $$;
revoke all on function public.reserve_album_upload_v1(uuid,uuid,text,text,bigint) from public,anon,authenticated;
-- Deliberately not executable by clients until pending-state visibility,
-- actual object size/type validation, quotas and cleanup are implemented.
commit;
