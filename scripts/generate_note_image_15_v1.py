"""Generate just three CREATE OR REPLACE function bodies; preserve grants and storage quotas."""
from pathlib import Path
import sys,re
from generate_note_image_guard_v1 import guard
root=Path(__file__).resolve().parent.parent
def function(file,name,old,new):
    s=(root/'drafts'/file).read_text()
    a=s.index('create function '+name+'(')
    b=s.index('end $$;',a)+len('end $$;')
    body=s[a:b]
    assert body.count(old)==1,name
    return body.replace('create function ','create or replace function ',1).replace(old,new)
def functions():
    return '\n'.join([
        function('team_note_images_v1.sql','private.reserve_note_image_v1','note_count>=3','note_count>=15'),
        function('team_note_images_v1.sql','private.note_image_capacity_v1','greatest(0,3-note_count)','greatest(0,15-note_count)'),
        function('note_image_edge_v1.sql','public.note_image_edge_rate_v1','a.uploads+up>10','a.uploads+up>20')])+'\n'
def make(after,sentinel=True):
    sql="""begin;
set local search_path=pg_catalog,public;
set local lock_timeout='5s';
set local statement_timeout='30s';
lock table private.note_image_edge_gate_v1,public.team_note_images_v1,public.team_notes_052,public.team_members,storage.buckets,storage.objects in share row exclusive mode;
"""+guard('before',194,'0b486c9f0008e081d9f9a56f2790fec0')+"""
do $image_pre$ begin
 if not exists(select 1 from private.note_image_edge_gate_v1 where singleton and enabled) then raise exception 'Image gate not enabled'; end if;
 if exists(select 1 from public.team_members where user_id='00000000-0000-0000-0000-000000000000'::uuid) then raise exception 'Synthetic actor collision';end if;
end $image_pre$;
"""+functions()+guard('after',194,after)
    if sentinel:sql+="""
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000000',true);
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-000000000000","role":"authenticated"}',true);
do $image_auth$ begin
 if current_user<>'authenticated' or auth.uid() is distinct from '00000000-0000-0000-0000-000000000000'::uuid or not row_security_active('public.team_note_images_v1'::regclass) or not row_security_active('storage.objects'::regclass) then raise exception 'Image RLS inactive';end if;
 if exists(select id from public.team_note_images_v1) or exists(select 1 from storage.objects where bucket_id='sakura-note-images-v1') then raise exception 'Unrelated actor can read';end if;
 begin perform public.note_image_edge_dispatch_v1('metadata','[]');raise exception 'User RPC accepted';exception when insufficient_privilege then null;end;
 begin perform public.note_image_edge_rate_v1('00000000-0000-0000-0000-000000000000','ready');raise exception 'User rate accepted';exception when insufficient_privilege then null;end;
end $image_auth$;
reset role;
set local role service_role;
do $probe$ declare z uuid:='00000000-0000-0000-0000-000000000000';begin
 if public.note_image_edge_rate_v1(z,'upload') then raise exception 'Nonmember rate accepted';end if;
 begin perform public.note_image_edge_dispatch_v1('capacity',jsonb_build_array(z,z,z));raise exception 'Nonmember capacity accepted';exception when insufficient_privilege then null;end;
end $probe$;
reset role;
"""
    return sql+'commit;\n'
if __name__=='__main__':Path(sys.argv[2]).write_text(make(sys.argv[1]))
