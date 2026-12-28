"""Prepare a guarded enable/disable switch for the already-applied album schema.
Never execute automatically. Requires owner-backed activation readiness.
"""
from pathlib import Path
import sys
from generate_album_photo_guard_v3 import guard,AFTER
def make(enable):
 mode='enable' if enable else 'disable'
 # Lock only new table plus storage metadata and existing dep tables.
 s="""-- Beta ueyiqauadzsghsvwchhj only; no new migration/replay.
begin;
set local search_path=pg_catalog,public;
set local lock_timeout='5s';
set local statement_timeout='60s';
lock table private.album_photo_gate_v3,private.album_photo_albums_v3,private.album_photo_media_v3,private.album_photo_month_v3,private.album_photo_actor_day_v3,storage.buckets,storage.objects in share row exclusive mode;
"""+guard(mode+'-before',AFTER)
 if enable:
  s+="""
-- Initial activation only; do not re-enable after any previous use with this file.
-- The reviewed actual beta core and fresh backup/restore are separate release gates.
do $album_enable$ begin
 if (select count(*) from private.album_photo_gate_v3)<>1 or
 not exists(select 1 from private.album_photo_gate_v3 where singleton and not enabled) or
 exists(select 1 from private.album_photo_albums_v3) or exists(select 1 from private.album_photo_media_v3) or
 exists(select 1 from private.album_photo_month_v3) or exists(select 1 from private.album_photo_actor_day_v3) or
 exists(select 1 from storage.objects where bucket_id='sakura-album-photos-v3')
 then raise exception 'Album activation is not initial/empty; independent review required';end if;
 update private.album_photo_gate_v3 set enabled=true where singleton and not enabled;
 if not found then raise exception 'Album activation changed concurrently';end if;
end $album_enable$;
"""
 else:
  s+="""
-- Emergency stop. Do NOT delete photos, metadata, reservations, or tombstones.
do $album_disable$ begin
 if (select count(*) from private.album_photo_gate_v3)<>1 or not exists(select 1 from private.album_photo_gate_v3 where singleton)
 then raise exception 'Album gate mismatch';end if;
 update private.album_photo_gate_v3 set enabled=false where singleton and enabled;
end $album_disable$;
"""
 s+=guard(mode+'-after',AFTER)+f"""do $album_gate_check$ begin
 if not exists(select 1 from private.album_photo_gate_v3 where singleton and enabled is {str(enable).lower()}) then raise exception 'Album final gate mismatch';end if;
 if has_function_privilege('anon','public.album_photo_dispatch_v3(text,uuid,uuid,uuid,uuid,jsonb)','execute') or
 has_function_privilege('authenticated','public.album_photo_dispatch_v3(text,uuid,uuid,uuid,uuid,jsonb)','execute') or
 not has_function_privilege('service_role','public.album_photo_dispatch_v3(text,uuid,uuid,uuid,uuid,jsonb)','execute')
 then raise exception 'Album dispatch ACL drift';end if;
end $album_gate_check$;
-- Even enabled, no session/actor/team is authorized by the gate alone.
set local role service_role;
do $album_gate_sentinel$ begin
 begin perform public.album_photo_dispatch_v3('ready','00000000-0000-0000-0000-000000000000',null,'00000000-0000-0000-0000-000000000000',null,'{{}}');
 raise exception 'Sessionless album accepted';exception when insufficient_privilege then null;end;
end $album_gate_sentinel$;
reset role;
commit;
"""
 return s
if __name__=='__main__':
 assert sys.argv[1] in ('enable','disable')
 Path(sys.argv[2]).write_text(make(sys.argv[1]=='enable'))
