"""Generate exact beta115 audience-only guarded SQL. No remote connection."""
from pathlib import Path
import re,sys
root=Path(__file__).resolve().parent.parent
catalog=(root/'scripts/note_audience_release_catalog_v1.sql').read_text().strip().removesuffix(';')
body=re.sub(r'(?im)^\s*(begin|commit);\s*$','',(root/'drafts/team_note_audience_v1.sql').read_text())
def guard(phase,count,digest):
 return f"""do $note_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\\n' order by component collate "C")) from ({catalog}) s) is distinct from '{count}:{digest}' then raise exception 'Note audience catalog mismatch: {phase}';end if;
end $note_guard$;
"""
def make(sentinel=True):
 s="""-- Exact, independently replayed beta115 catalog. Non-destructive audience migration only.
begin;
set local search_path=pg_catalog,public;
set local standard_conforming_strings=on;
set local lock_timeout='5s';
set local statement_timeout='60s';
lock table public.teams,public.team_members,public.athletes,public.parent_links,public.team_notes_052 in share row exclusive mode;
"""+guard('before',101,'92eb6b99a87d8867b06afa3701ec6f98')+body+'\n'+guard('after',105,'44f069e7caae52c05f8a1cdf72e15415')
 if sentinel:
  s+="""
-- No real user or note is used; check old audience defaults and a nonexistent role.
do $note_existing$ begin
 if exists(select from public.team_notes_052 where audience is distinct from 'all') then raise exception 'Existing notes not shared';end if;
 if exists(select from public.team_members where user_id='00000000-0000-0000-0000-000000000000'::uuid) then raise exception 'Synthetic actor collision';end if;
end $note_existing$;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000000',true);
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-000000000000","role":"authenticated"}',true);
do $note_auth$ begin
 if current_user<>'authenticated' or auth.uid() is distinct from '00000000-0000-0000-0000-000000000000'::uuid then raise exception 'Unexpected note actor';end if;
 if not row_security_active('public.team_notes_052'::regclass) then raise exception 'Note RLS inactive';end if;
 if not public.team_note_audience_ready_v1() then raise exception 'Note audience not ready';end if;
 if exists(select from public.team_notes_052) then raise exception 'Unrelated actor can read notes';end if;
end $note_auth$;
reset role;
set local role anon;
select set_config('request.jwt.claim.sub','',true);
select set_config('request.jwt.claims','{"role":"anon"}',true);
do $note_anon$ begin
 if auth.uid() is not null or current_user<>'anon' then raise exception 'Anonymous identity not empty';end if;
 begin perform public.team_note_audience_ready_v1();raise exception 'Anonymous readiness accepted';exception when insufficient_privilege then null;end;
 begin perform 1 from public.team_notes_052 limit 1;raise exception 'Anonymous note read accepted';exception when insufficient_privilege then null;end;
end $note_anon$;
reset role;
"""
 return s+'commit;\n'
if __name__=='__main__':
 Path(sys.argv[1]).write_text(make())
