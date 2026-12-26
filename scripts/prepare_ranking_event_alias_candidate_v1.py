"""Generate a review-only candidate + exact reverse SQL from archived ranked RPCs.
Never apply to a connected DB. Existing public API signatures and grants unchanged.
"""
from pathlib import Path
import re,sys

ROOT=Path(__file__).resolve().parents[1]
SOURCE=(ROOT/'drafts/team_ranking_visibility_v1.sql').read_text()
def original(name):
    return re.search(r"create function private\."+name+r"\(.*?end \$\$;", SOURCE,re.S).group(0).replace('create function','create or replace function',1)
rows=original('ranking_read_rows_v1')
options=original('ranking_event_options_v1')
def replace_once(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
# Source list matches the ten groups of beta160 and beta191's known unit sets.
meter=['走幅跳','三段跳','走高跳','棒高跳','砲丸投','円盤投','ハンマー投','やり投','ジャベリックスロー','ジャベリックボール投','ソフトボール投']
point=['四種競技','七種競技','八種競技','十種競技','コンバインドA','コンバインドB','三種競技','五種競技']
seconds=['100m','200m','400m','800m','1500m','3000m','5000m','10000m','100mH','110mH','400mH','2000mSC','3000mSC','4×100mR','4×400mR','男女混合4×100mR','男女混合4×400mR','5km','10km','ハーフマラソン','マラソン','ロードレース','駅伝','クロスカントリー','3000mW','5000mW','10000mW','10km競歩','ハーフマラソン競歩','マラソン競歩','50km競歩','競歩','50m','60m','80m','150m','300m','600m','1000m','2000m','60mH','80mH','300mH','4×200mR']
def values(a): return ','.join("'"+x+"'" for x in a)
helper=r"""create function private.ranking_event_group_192(raw text, un text)
returns text language plpgsql immutable strict security invoker set search_path='' as $$
declare n text; c text; m text[]; expected text;
begin
 -- NFKC and ASCII case folding are only used for the explicit known list.
 -- Unknown labels (including whitespace and malformed multi-event strings)
 -- retain their exact stored value instead of creating a new equivalence.
 n:=pg_catalog.normalize(pg_catalog.btrim(raw,U&'\0009\000A\000B\000C\000D\0020\00A0\1680\2000\2001\2002\2003\2004\2005\2006\2007\2008\2009\200A\2028\2029\202F\205F\3000\FEFF'),'NFKC');
 m:=pg_catalog.regexp_match(n COLLATE "C",'^(\d+)[[:space:]]*km(競歩)?$','i');
 if m is not null then n:=m[1]||'km'||coalesce(m[2],'');end if;
 n:=pg_catalog.regexp_replace(n COLLATE "C",'^(\d+[[:space:]]*(m[[:space:]]*(h|sc|w)?)?)[.。]+$','\1','i');
 c:=n;
 m:=pg_catalog.regexp_match(n COLLATE "C",'^(\d+)[[:space:]]*m[[:space:]]*(h|sc|w)?$','i');
 if m is not null then c:=m[1]||'m'||pg_catalog.upper(coalesce(m[2],''));end if;
 if n COLLATE "C" ~ '^\d+$' then c:=n||'m';end if;
 m:=pg_catalog.regexp_match(c COLLATE "C",'^4[[:space:]]*[xX×][[:space:]]*(\d+)[[:space:]]*m[[:space:]]*r?$','i');
 if m is not null then c:='4×'||m[1]||'mR';end if;
 c:=case c when '走り幅跳び' then '走幅跳' when '走幅跳び' then '走幅跳'
 when '走り高跳び' then '走高跳' when '走高跳び' then '走高跳'
 when '三段跳び' then '三段跳' when '棒高跳び' then '棒高跳'
 when '砲丸投げ' then '砲丸投' when '円盤投げ' then '円盤投'
 when 'ハンマー投げ' then 'ハンマー投' when 'やり投げ' then 'やり投'
 when 'ハーフ' then 'ハーフマラソン' when 'フルマラソン' then 'マラソン' else c end;
 expected:=case when c in (METERS) then 'meters' when c in (POINTS) then 'points'
 when c in (SECONDS) then 'seconds' else null end;
 if expected=un then return c;end if;
 return raw;
end $$;
revoke all on function private.ranking_event_group_192(text,text) from public,anon,authenticated;
""".replace('METERS',values(meter)).replace('POINTS',values(point)).replace('SECONDS',values(seconds))
r=replace_once(rows,'and r.event=ev and r.result_unit=un','and private.ranking_event_group_192(r.event,r.result_unit)=private.ranking_event_group_192(ev,un) and r.result_unit=un')
o=replace_once(options,'select r.event,r.result_unit from','select private.ranking_event_group_192(r.event,r.result_unit) as grouped_event,r.result_unit from')
o=replace_once(o,'group by r.event,r.result_unit having count(distinct a.id)>=3 order by r.event,r.result_unit;','group by grouped_event,r.result_unit having count(distinct a.id)>=3 order by grouped_event,r.result_unit;')
# Observed live beta function hashes. Guard all helper functions used by the
# existing two ranking endpoints, including the public wrappers.
expected={
'private.ranking_read_rows_v1(uuid,text,date,date,text,text,uuid)':'1ebd1a2701d4a6b665abe7eb26bc3463',
'private.ranking_event_options_v1(uuid,date,date)':'69116cbaac9337102af81e565232ae68',
'public.ranking_read_rows_v1(uuid,text,date,date,text,text,uuid)':'5597860f8f8f107ef31a08c0a3b80e5b',
'public.ranking_event_options_v1(uuid,date,date)':'65aa6801c3cdae91251706f59abbbd4f',
'private.ranking_active_athlete_v1(uuid)':'a9264b841a505969600f403cbab68064',
'private.ranking_consent_ok_v1(uuid,uuid,text)':'5c424013dc1079de35d6cc233f76eb90',
'private.ranking_enabled_v1(uuid,text)':'03bc4a5a7784bf39f17877bd0b0be08e',
'private.ranking_grade_valid_v1(text)':'e06467faf3c2bc3e6fc7be372c01d41b'
}
guard="do $alias_guard$ begin\n"
for fn,md in expected.items():
    guard+=f" if md5(pg_get_functiondef(to_regprocedure('{fn}'))) is distinct from '{md}' then raise exception 'Ranking alias baseline mismatch: {fn}';end if;\n"
for fn in list(expected)[:4]:
    guard+=f" if has_function_privilege('anon','{fn}','execute') or not has_function_privilege('authenticated','{fn}','execute') then raise exception 'Ranking RPC ACL mismatch';end if;\n"
guard+=" if to_regprocedure('private.ranking_event_group_192(text,text)') is not null then raise exception 'Ranking alias already exists';end if;\nend $alias_guard$;\n"
candidate_hashes={
'private.ranking_event_group_192(text,text)':'f365185d7df05666d283a3f8363ca646',
'private.ranking_event_options_v1(uuid,date,date)':'97e611b001923d7527175f6ad38b3dad',
'private.ranking_read_rows_v1(uuid,text,date,date,text,text,uuid)':'8c4e8e6aaaac4b096658ab19ea58f451',
}
def require_hashes(hashes):
    return ''.join(f" if md5(pg_get_functiondef(to_regprocedure('{fn}'))) is distinct from '{md}' then raise exception 'Ranking alias definition mismatch: {fn}';end if;\n" for fn,md in hashes.items())
after="do $alias_guard$ begin\n"+require_hashes(candidate_hashes)+""" if has_function_privilege('anon','private.ranking_event_group_192(text,text)','execute') or has_function_privilege('authenticated','private.ranking_event_group_192(text,text)','execute') then raise exception 'Alias helper must not be exposed';end if;
end $alias_guard$;
"""
reverse_guard="do $alias_guard$ begin\n"+require_hashes(candidate_hashes)+"end $alias_guard$;\n"
reverse_after="do $alias_guard$ begin\n"+require_hashes(expected)+"end $alias_guard$;\n"
out=Path(sys.argv[1])
out.write_text('-- REVIEW ONLY / NOT APPLIED / require owner-verified recovery and release checks.\nbegin;\n'+guard+helper+r+'\n'+o+'\n'+after+'commit;\n')
out.with_name(out.stem+'_reverse_review.sql').write_text('-- REVIEW ONLY: reverse after independently verifying exact installed candidate.\nbegin;\n'+reverse_guard+rows+'\n'+options+'\ndrop function private.ranking_event_group_192(text,text);\n'+reverse_after+'commit;\n')
