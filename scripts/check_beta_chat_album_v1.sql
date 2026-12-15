-- Catalog only. No application rows, no DDL or DML.
with required(kind,name,present) as (
 select 'table',n,to_regclass('public.'||n) is not null
 from unnest(array['chat_rooms','chat_room_members','chat_messages','team_albums','album_media']) n
 union all
 select 'function',n,to_regprocedure('public.'||n) is not null
 from unnest(array['can_access_chat(uuid,uuid)','can_upload_album_media(uuid,uuid)','can_delete_album_media(text)']) n
 union all
 select 'rls',n,exists(select 1 from pg_class c where c.oid=to_regclass('public.'||n) and c.relrowsecurity)
 from unnest(array['chat_rooms','chat_room_members','chat_messages','team_albums','album_media']) n
 union all
 select 'bucket','sakura-albums',exists(select 1 from storage.buckets where id='sakura-albums' and public=false)
), summary as (
 select count(*) filter(where present) as found,count(*) as total,
 coalesce(jsonb_agg(jsonb_build_object('kind',kind,'name',name) order by kind,name) filter(where not present),'[]'::jsonb) as missing
 from required
)
select jsonb_build_object('status',case when found=total then 'structure_present_requires_access_tests' when found=0 then 'absent' else 'partial_stop' end,'found',found,'total',total,'missing',missing) from summary;
