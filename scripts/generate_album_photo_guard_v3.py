"""Generate the reviewed beta-only, default-OFF migration; never apply automatically."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
DEPENDENCY='43:fbb8b98d12e9d9db87035a6a8a0a3340'
EXIT='371:30da79c1292ff48991ebb5f1d2350668'
BEFORE='0:d41d8cd98f00b204e9800998ecf8427e'
AFTER='72:8a55b09e0e00f2150bca3823918b5afe'
CATALOGS={'dependencies':'album_photo_dependency_catalog_v3.sql','existing':'reviewed_exit_release_catalog_v1.sql','album':'album_photo_release_catalog_v3.sql'}
def expression(name):
 sql=(ROOT/'scripts'/CATALOGS[name]).read_text().strip().removesuffix(';')
 return "select count(*)::text||':'||md5(coalesce(string_agg(component||':'||md5(contract::text),E'\\n' order by component collate \"C\"),'')) from ("+sql+"\n) q"
def guard(stage,album):
 return "do $album_guard$ begin\n"+''.join(f" if ({expression(k)}) is distinct from '{v}' then raise exception 'Album {stage} {k} mismatch';end if;\n" for k,v in [('dependencies',DEPENDENCY),('existing',EXIT),('album',album)])+"end $album_guard$;\n"
def sentinel(role):
 actor='00000000-0000-0000-0000-000000000000'
 call=f"public.album_photo_dispatch_v3('ready','{actor}','{actor}','{actor}',null,'{{}}')"
 if role=='service_role':
  return f"""set local role service_role;
do $album_service$ begin
 if not has_function_privilege(current_user,'public.album_photo_dispatch_v3(text,uuid,uuid,uuid,uuid,jsonb)','execute') then raise exception 'Album service dispatch missing';end if;
 begin perform {call};raise exception 'Disabled album accepted';exception when insufficient_privilege then null;end;
 begin perform id from private.album_photo_media_v3 limit 1;raise exception 'Direct service table access accepted';exception when insufficient_privilege then null;end;
end $album_service$;
reset role;
"""
 return f"""set local role {role};
do $album_client$ begin
 if not row_security_active(current_setting('sakura.album_storage_oid')::oid) or not row_security_active(current_setting('sakura.album_media_oid')::oid) then raise exception 'Album RLS inactive';end if;
 if has_function_privilege(current_user,'public.album_photo_dispatch_v3(text,uuid,uuid,uuid,uuid,jsonb)','execute') then raise exception 'Client album dispatch privilege';end if;
 begin perform {call};raise exception 'Client album dispatch accepted';exception when insufficient_privilege then null;end;
 begin perform id from private.album_photo_media_v3 limit 1;raise exception 'Client album table accepted';exception when insufficient_privilege then null;end;
end $album_client$;
reset role;
"""
def make():
 draft=(ROOT/'drafts/album_photo_beta_live_candidate_v3.sql').read_text()
 # Preserve the independently tested function bodies byte-for-byte.
 body=draft.split("insert into storage.buckets",1)[1].removesuffix('commit;\n')
 body="insert into storage.buckets"+body
 assert 'sakura.isolated_beta_fixture' not in body
 return """-- Beta project ueyiqauadzsghsvwchhj ONLY. New private album v3, initially OFF.
-- Do not use on production, do not retry if guard mismatches.
begin;
set local search_path=pg_catalog,public;
set local standard_conforming_strings=on;
set local lock_timeout='5s';
set local statement_timeout='60s';
lock table public.teams,public.team_members,public.athletes,public.parent_links,public.team_note_images_v1,auth.sessions,storage.buckets,storage.objects in share row exclusive mode;
"""+guard('before',BEFORE)+"""do $album_pre$ begin
 if to_regclass('public.team_albums') is not null or to_regclass('public.album_media') is not null or
    (select count(*) from storage.buckets)<>1 or not exists(select 1 from storage.buckets where id='sakura-note-images-v1') or
    exists(select 1 from storage.objects where bucket_id='sakura-album-photos-v3')
 then raise exception 'Existing album or unexpected bucket requires review';end if;
end $album_pre$;
"""+body+"\n-- ALBUM_AFTER_GUARD\n"+guard('after',AFTER)+"""do $album_post$ begin
 if (select count(*) from private.album_photo_gate_v3)<>1 or exists(select from private.album_photo_gate_v3 where enabled) or
 exists(select from private.album_photo_albums_v3) or exists(select from private.album_photo_media_v3) or
 exists(select from private.album_photo_month_v3) or exists(select from private.album_photo_actor_day_v3) or
 (select count(*) from storage.buckets)<>2 or exists(select from storage.objects where bucket_id='sakura-album-photos-v3')
 then raise exception 'New album must be empty and OFF';end if;
end $album_post$;
"""+"""select set_config('sakura.album_storage_oid','storage.objects'::regclass::oid::text,true);
select set_config('sakura.album_media_oid','private.album_photo_media_v3'::regclass::oid::text,true);
"""+sentinel('authenticated')+sentinel('anon')+sentinel('service_role')+"commit;\n"
if __name__=='__main__':Path(sys.argv[1]).write_text(make())
