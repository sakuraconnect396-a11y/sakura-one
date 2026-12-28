"""Exact gated beta only. Requires verified free plan, deployed Edge JWT+CORS
and image provider metadata contract, isolated full stack tests. No connection."""
from pathlib import Path
import sys
from generate_note_image_guard_v1 import guard
sql="""-- Separate, reversible feature toggle; no real application rows are modified.
begin;
set local search_path=pg_catalog,public;
set local lock_timeout='5s';
set local statement_timeout='30s';
lock table private.note_image_edge_gate_v1,public.team_note_images_v1,storage.buckets,storage.objects in share row exclusive mode;
"""+guard('enable',194,'0b486c9f0008e081d9f9a56f2790fec0')+"""
do $enable$ begin
 if not public.team_note_audience_ready_v1() or not exists(select 1 from storage.buckets where id='sakura-note-images-v1' and name=id and public is false and file_size_limit=1048576 and allowed_mime_types=array['image/jpeg']::text[]) or (select count(*) from storage.buckets)<>1 or exists(select from storage.objects) or exists(select from public.team_note_images_v1) or exists(select from private.note_image_edge_month_v1) or exists(select from private.note_image_edge_actor_day_v1) then raise exception 'Image activation prerequisites changed';end if;
 if exists(select from public.team_members where user_id='00000000-0000-0000-0000-000000000000'::uuid) then raise exception 'Synthetic actor collision';end if;
 update private.note_image_edge_gate_v1 set enabled=true where singleton and not enabled;
 if not found then raise exception 'Image gate not OFF';end if;
end $enable$;
set local role service_role;
do $image_probe$
declare z uuid:='00000000-0000-0000-0000-000000000000';
begin
 if public.note_image_edge_rate_v1(z,'ready') then raise exception 'Nonmember rate accepted';end if;
 if public.note_image_edge_dispatch_v1('session',jsonb_build_array(z,z)) is distinct from '[{"result":false}]'::jsonb then raise exception 'No-session actor accepted';end if;
 begin perform public.note_image_edge_dispatch_v1('reserve',jsonb_build_array(z,z,z,1,128));raise exception 'No-member reservation accepted';exception when insufficient_privilege then null;end;
end $image_probe$;
reset role;
do $image_no_write$ begin
 if exists(select from public.team_note_images_v1) or exists(select from storage.objects) or exists(select from private.note_image_edge_month_v1) or exists(select from private.note_image_edge_actor_day_v1) then raise exception 'Activation created app data';end if;
end $image_no_write$;
commit;
"""
Path(sys.argv[1]).write_text(sql)
