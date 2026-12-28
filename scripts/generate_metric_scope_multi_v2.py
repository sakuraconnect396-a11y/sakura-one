"""Generate paired conservative SQL and browser matching. No live migration.
Only whole legacy value, explicit separators, or all-known dot/space-separated
competition tokens can match. Unknown decimal distances retain exact text.
"""
import json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
# Current beta163 profile presets + explicitly retained old race-walk/relay names.
EVENTS=("100m 200m 400m 800m 1500m 3000m 5000m 10000m 100mH 110mH 400mH 2000mSC 3000mSC "
"4×100mR 4×400mR 男女混合4×100mR 男女混合4×400mR 走幅跳 三段跳 走高跳 棒高跳 砲丸投 円盤投 ハンマー投 やり投 ジャベリックスロー ジャベリックボール投 "
"四種競技 七種競技 八種競技 十種競技 コンバインドA コンバインドB 5km 10km ハーフマラソン マラソン ロードレース 駅伝 クロスカントリー "
"3000mW 5000mW 10000mW 10km競歩 ハーフマラソン競歩 マラソン競歩 50km競歩 競歩 "
"50m 60m 80m 150m 300m 600m 1000m 2000m 60mH 80mH 300mH 4×200mR ソフトボール投 三種競技 五種競技 4×800mR 20km競歩 35km競歩").split()
MAPPING={v.lower():v for v in EVENTS}
for v in EVENTS:
 if re.fullmatch(r'\d+m',v):MAPPING[v[:-1]]=v
 if re.fullmatch(r'(男女混合)?4×\d+mR',v):
  for op in ('x','×'):
   for suf in ('r',''):MAPPING[v.lower().replace('×',op).removesuffix('r')+suf]=v
MAPPING.update({'走り幅跳び':'走幅跳','走幅跳び':'走幅跳','走り高跳び':'走高跳','走高跳び':'走高跳','三段跳び':'三段跳','棒高跳び':'棒高跳','砲丸投げ':'砲丸投','円盤投げ':'円盤投','ハンマー投げ':'ハンマー投','やり投げ':'やり投','ハーフ':'ハーフマラソン','フルマラソン':'マラソン'})
def js():
 m=json.dumps(MAPPING,ensure_ascii=False,separators=(',',':'),sort_keys=True)
 return f"""// Paired with public.training_metric_scope_matches_v2; don't enable client alone.
const known={m};
const trim=x=>String(x??'').normalize('NFKC').trim();
function canonical(value){{const s=trim(value).toLowerCase().replace(/\\s+/gu,'').replace(/^([0-9]+(?:m(?:h|sc|w)?)?)[.。]+$/i,'$1');return Object.hasOwn(known,s)?known[s]:null}}
export function metricEventKeysV2(value){{
 const raw=trim(value),out=new Set();if(!raw||[...raw].length>1000)return [];
 for(const part of raw.split(/[、,;\\/|\\n]+/u)){{const piece=part.trim();if(!piece)continue;
  const bits=piece.split(/[\\s.。・]+/u).filter(Boolean),parsed=bits.map(canonical);
  if(bits.length>1&&parsed.every(Boolean)&&(!/[.。]/u.test(piece)||parsed.every(x=>/^\d+m(?:H|SC|W)?$/u.test(x))))for(const x of parsed)out.add(x);else out.add(canonical(piece)??piece);
 }}return [...out];
}}
export function metricMatchesEventV2(scope,event){{
 if(!Array.isArray(scope))return false;if(scope.length===0)return true;if(scope.length>100)return false;
 if(scope.includes(String(event??'').trim()))return true;
 const keys=new Set(metricEventKeysV2(event));return scope.some(value=>typeof value==='string'&&metricEventKeysV2(value).some(x=>keys.has(x)));
}}
"""
def sql():
 m=json.dumps(MAPPING,ensure_ascii=False,separators=(',',':'),sort_keys=True).replace("'","''")
 return """-- Isolated candidate. Do not apply until guarded live catalog/backup review.
-- Existing BEFORE INSERT trigger remains; no RLS policy, history or role changes.
begin;
create function public.training_metric_event_keys_v2(event_text text)
returns text[] language plpgsql immutable security invoker set search_path=''
as $$ 
declare known constant jsonb:='"""+m+"""'::jsonb;
 raw text:=btrim(normalize(coalesce(event_text,''),NFKC));piece text;bit text;compact text;canon text;
 bits text[];parsed text[];result text[]:='{}';all_known boolean;
begin
 if char_length(raw)>1000 or raw='' then return result;end if;
 for piece in select regexp_replace(x,'^[[:space:]]+|[[:space:]]+$','','g') from regexp_split_to_table(raw,E'[、,;/|\\n]+') x loop
  if piece='' then continue;end if;
  bits:=array(select x from unnest(regexp_split_to_array(piece,'[[:space:].。・]+')) x where x<>'');
  parsed:='{}';all_known:=cardinality(bits)>1;
  if all_known then
   foreach bit in array bits loop
    compact:=regexp_replace(lower(bit),'[[:space:]]+','','g');canon:=known->>compact;
    if canon is null or (piece ~ '[.。]' and canon !~ '^[0-9]+m(H|SC|W)?$') then all_known:=false;exit;end if;
    parsed:=array_append(parsed,canon);
   end loop;
  end if;
  if all_known then result:=result||parsed;
  else
   compact:=regexp_replace(lower(piece),'[[:space:]]+','','g');
   compact:=regexp_replace(compact,'^([0-9]+(m(h|sc|w)?)?)[.。]+$','\\1');
   result:=array_append(result,coalesce(known->>compact,piece));
  end if;
 end loop;
 return array(select distinct x from unnest(result) x order by x);
end;
$$;
revoke all on function public.training_metric_event_keys_v2(text) from public,anon,authenticated,service_role;
grant execute on function public.training_metric_event_keys_v2(text) to authenticated,service_role;
create function public.training_metric_scope_matches_v2(event_text text,scope_values text[])
returns boolean language plpgsql immutable security invoker set search_path=''
as $$
declare keys text[];v text;
begin
 if scope_values is null or cardinality(scope_values)>100 then return false;end if;
 if cardinality(scope_values)=0 then return true;end if;
 if btrim(coalesce(event_text,''))=any(scope_values) then return true;end if;
 keys:=public.training_metric_event_keys_v2(event_text);
 foreach v in array scope_values loop
  if keys&&public.training_metric_event_keys_v2(v) then return true;end if;
 end loop;
 return false;
end;
$$;
revoke all on function public.training_metric_scope_matches_v2(text,text[]) from public,anon,authenticated,service_role;
grant execute on function public.training_metric_scope_matches_v2(text,text[]) to authenticated,service_role;
create or replace function public.validate_training_metric_event_scope()
returns trigger language plpgsql security invoker set search_path=''
as $$
begin
 if not exists(
  select 1 from public.training_metric_definitions m
  join public.athletes a on a.team_id=m.team_id
  where m.team_id=new.team_id and m.id=new.metric_id and a.id=new.athlete_id
  and m.active and public.training_metric_scope_matches_v2(a.event,m.event_scope)
 ) then raise exception 'Metric is not available for this athlete event';end if;
 return new;
end;
$$;
-- CREATE OR REPLACE preserves existing function owner/ACL and trigger binding.
commit;
"""
if __name__=='__main__':
 (ROOT/'drafts/metric-scope-multi-v2.mjs').write_text(js())
 (ROOT/'drafts/metric_scope_multi_candidate_v2.sql').write_text(sql())
