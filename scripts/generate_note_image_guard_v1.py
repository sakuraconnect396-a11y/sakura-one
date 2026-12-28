"""Generate disabled note-image stage for exact beta116. No remote access."""
from pathlib import Path
import re,sys
root=Path(__file__).resolve().parent.parent
catalog=(root/'scripts/note_image_release_catalog_v1.sql').read_text().strip().removesuffix(';')
def body(f):return re.sub(r'(?im)^\s*(begin|commit);\s*$','',(root/'drafts'/f).read_text())
def guard(phase,count,digest):
 return f"""do $image_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\\n' order by component collate "C")) from ({catalog}) s) is distinct from '{count}:{digest}' then raise exception 'Note image catalog mismatch: {phase}';end if;
end $image_guard$;
"""
def make(sentinel=True):
 s="""-- Beta116 exact reduced provider contract + full candidate schema. Initially OFF.
begin;
set local search_path=pg_catalog,public;
set local standard_conforming_strings=on;
set local lock_timeout='5s';
set local statement_timeout='60s';
lock table public.teams,public.team_members,public.athletes,public.parent_links,public.team_notes_052,storage.buckets,storage.objects,auth.sessions in share row exclusive mode;
"""+guard('before',121,'598d462c240bf13c9e101df9731d946b')+"""
do $image_pre$ begin
 if exists(select from storage.buckets) or exists(select from storage.objects) then raise exception 'Existing storage requires new review';end if;
end $image_pre$;
"""+body('team_note_images_v1.sql')+'\n'+body('note_image_edge_v1.sql')+'\n'+guard('after',194,'0b486c9f0008e081d9f9a56f2790fec0')+"""
do $image_post$ begin
 if not exists(select 1 from storage.buckets where id='sakura-note-images-v1' and name=id and public is false and file_size_limit=1048576 and allowed_mime_types=array['image/jpeg']::text[]) or (select count(*) from storage.buckets)<>1 or exists(select from storage.objects) or exists(select from public.team_note_images_v1) or exists(select from private.note_image_edge_gate_v1 where enabled) then raise exception 'Image bucket or gate mismatch';end if;
end $image_post$;
"""
 if sentinel:s+="""
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000000',true);
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-000000000000","role":"authenticated"}',true);
do $image_auth$ begin
 if current_user<>'authenticated' or auth.uid() is distinct from '00000000-0000-0000-0000-000000000000'::uuid or not row_security_active('public.team_note_images_v1'::regclass) or not row_security_active('storage.objects'::regclass) then raise exception 'Image RLS inactive';end if;
 if exists(select id from public.team_note_images_v1) or exists(select 1 from storage.objects where bucket_id='sakura-note-images-v1') then raise exception 'Unrelated actor can read';end if;
 begin perform public.note_image_edge_dispatch_v1('metadata','[]');raise exception 'User RPC accepted';exception when insufficient_privilege then null;end;
 begin perform public.note_image_edge_rate_v1('00000000-0000-0000-0000-000000000000','ready');raise exception 'User rate accepted';exception when insufficient_privilege then null;end;
 begin perform content_sha256 from public.team_note_images_v1 limit 1;raise exception 'User digest accepted';exception when insufficient_privilege then null;end;
end $image_auth$;
reset role;
set local role anon;
select set_config('request.jwt.claim.sub','',true);
select set_config('request.jwt.claims','{"role":"anon"}',true);
do $image_anon$ begin
 if auth.uid() is not null or not row_security_active('storage.objects'::regclass) then raise exception 'Anonymous RLS inactive';end if;
 if exists(select 1 from storage.objects where bucket_id='sakura-note-images-v1') then raise exception 'Anonymous object accepted';end if;
 begin perform id from public.team_note_images_v1 limit 1;raise exception 'Anonymous image accepted';exception when insufficient_privilege then null;end;
 begin perform public.note_image_edge_dispatch_v1('metadata','[]');raise exception 'Anonymous RPC accepted';exception when insufficient_privilege then null;end;
end $image_anon$;
reset role;
set local role service_role;
do $image_off$ begin
 if public.note_image_edge_rate_v1('00000000-0000-0000-0000-000000000000','ready') then raise exception 'Disabled rate accepted';end if;
 begin perform public.note_image_edge_dispatch_v1('session','["00000000-0000-0000-0000-000000000000","00000000-0000-0000-0000-000000000000"]');raise exception 'Disabled image service accepted';exception when insufficient_privilege then null;end;
end $image_off$;
reset role;
"""
 return s+'commit;\n'
if __name__=='__main__':Path(sys.argv[1]).write_text(make())
