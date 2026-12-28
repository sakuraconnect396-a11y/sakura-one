"""Beta-only legacy ranking protection, isolated candidate; never auto-apply."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CAT=(ROOT/'scripts/historical_records_release_catalog_v1.sql').read_text().strip().removesuffix(';')
BEFORE='157:f864e6e33ff1e6876955ddb75bc4bdf1'
AFTER='157:03261ac8b8e00b64371256f7da321461'
def guard(phase,expected):
 return f"""do $legacy_rank_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\\n' order by component collate "C")) from ({CAT}) s) is distinct from '{expected}' then raise exception 'Legacy ranking catalog mismatch: {phase}';end if;
end $legacy_rank_guard$;
"""
def candidate(after=AFTER):
 if after!=AFTER:raise ValueError('Unexpected legacy-only catalog')
 import re
 body=re.sub(r'(?im)^\s*(begin|commit);\s*$','',(ROOT/'drafts/protect_historical_competition_rankings.sql').read_text())
 return """-- Beta-only candidate. Exact catalog and an independent current-session check required before deployment.
begin;
set local search_path=pg_catalog,public;
set local lock_timeout='5s';
set local statement_timeout='60s';
lock table public.teams,public.team_members,public.athletes,public.parent_links,public.competition_records in share row exclusive mode;
"""+guard('before',BEFORE)+body+guard('after',after)+"""
-- A nonexistent synthetic identity must never be able to call either path.
do $owner$ begin
 if exists(select from public.team_members where user_id='00000000-0000-0000-0000-000000000000') then raise exception 'Synthetic identity collision'; end if;
end $owner$;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000000',true);
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-000000000000","role":"authenticated"}',true);
do $auth$ declare historical boolean;begin
 if current_user<>'authenticated' then raise exception 'Wrong caller role';end if;
 foreach historical in array array[false,true] loop
  begin perform public.get_team_rankings('00000000-0000-0000-0000-000000000000',historical);raise exception 'Unassigned caller accepted';exception when insufficient_privilege then null;end;
 end loop;
end $auth$;
reset role;
set local role anon;
do $anon$ begin
 if current_user<>'anon' or has_function_privilege(current_user,'public.get_team_rankings(uuid,boolean)','execute') then raise exception 'Anonymous legacy ranking access';end if;
end $anon$;
reset role;
commit;
"""
if __name__=='__main__':Path(sys.argv[2]).write_text(candidate(sys.argv[1]))
