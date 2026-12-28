-- REVIEW ONLY / NOT APPLIED / require owner-verified recovery and release checks.
begin;
do $alias_guard$ begin
 if md5(pg_get_functiondef(to_regprocedure('private.ranking_read_rows_v1(uuid,text,date,date,text,text,uuid)'))) is distinct from '1ebd1a2701d4a6b665abe7eb26bc3463' then raise exception 'Ranking alias baseline mismatch: private.ranking_read_rows_v1(uuid,text,date,date,text,text,uuid)';end if;
 if md5(pg_get_functiondef(to_regprocedure('private.ranking_event_options_v1(uuid,date,date)'))) is distinct from '69116cbaac9337102af81e565232ae68' then raise exception 'Ranking alias baseline mismatch: private.ranking_event_options_v1(uuid,date,date)';end if;
 if md5(pg_get_functiondef(to_regprocedure('public.ranking_read_rows_v1(uuid,text,date,date,text,text,uuid)'))) is distinct from '5597860f8f8f107ef31a08c0a3b80e5b' then raise exception 'Ranking alias baseline mismatch: public.ranking_read_rows_v1(uuid,text,date,date,text,text,uuid)';end if;
 if md5(pg_get_functiondef(to_regprocedure('public.ranking_event_options_v1(uuid,date,date)'))) is distinct from '65aa6801c3cdae91251706f59abbbd4f' then raise exception 'Ranking alias baseline mismatch: public.ranking_event_options_v1(uuid,date,date)';end if;
 if md5(pg_get_functiondef(to_regprocedure('private.ranking_active_athlete_v1(uuid)'))) is distinct from 'a9264b841a505969600f403cbab68064' then raise exception 'Ranking alias baseline mismatch: private.ranking_active_athlete_v1(uuid)';end if;
 if md5(pg_get_functiondef(to_regprocedure('private.ranking_consent_ok_v1(uuid,uuid,text)'))) is distinct from '5c424013dc1079de35d6cc233f76eb90' then raise exception 'Ranking alias baseline mismatch: private.ranking_consent_ok_v1(uuid,uuid,text)';end if;
 if md5(pg_get_functiondef(to_regprocedure('private.ranking_enabled_v1(uuid,text)'))) is distinct from '03bc4a5a7784bf39f17877bd0b0be08e' then raise exception 'Ranking alias baseline mismatch: private.ranking_enabled_v1(uuid,text)';end if;
 if md5(pg_get_functiondef(to_regprocedure('private.ranking_grade_valid_v1(text)'))) is distinct from 'e06467faf3c2bc3e6fc7be372c01d41b' then raise exception 'Ranking alias baseline mismatch: private.ranking_grade_valid_v1(text)';end if;
 if has_function_privilege('anon','private.ranking_read_rows_v1(uuid,text,date,date,text,text,uuid)','execute') or not has_function_privilege('authenticated','private.ranking_read_rows_v1(uuid,text,date,date,text,text,uuid)','execute') then raise exception 'Ranking RPC ACL mismatch';end if;
 if has_function_privilege('anon','private.ranking_event_options_v1(uuid,date,date)','execute') or not has_function_privilege('authenticated','private.ranking_event_options_v1(uuid,date,date)','execute') then raise exception 'Ranking RPC ACL mismatch';end if;
 if has_function_privilege('anon','public.ranking_read_rows_v1(uuid,text,date,date,text,text,uuid)','execute') or not has_function_privilege('authenticated','public.ranking_read_rows_v1(uuid,text,date,date,text,text,uuid)','execute') then raise exception 'Ranking RPC ACL mismatch';end if;
 if has_function_privilege('anon','public.ranking_event_options_v1(uuid,date,date)','execute') or not has_function_privilege('authenticated','public.ranking_event_options_v1(uuid,date,date)','execute') then raise exception 'Ranking RPC ACL mismatch';end if;
 if to_regprocedure('private.ranking_event_group_192(text,text)') is not null then raise exception 'Ranking alias already exists';end if;
end $alias_guard$;
create function private.ranking_event_group_192(raw text, un text)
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
 expected:=case when c in ('走幅跳','三段跳','走高跳','棒高跳','砲丸投','円盤投','ハンマー投','やり投','ジャベリックスロー','ジャベリックボール投','ソフトボール投') then 'meters' when c in ('四種競技','七種競技','八種競技','十種競技','コンバインドA','コンバインドB','三種競技','五種競技') then 'points'
 when c in ('100m','200m','400m','800m','1500m','3000m','5000m','10000m','100mH','110mH','400mH','2000mSC','3000mSC','4×100mR','4×400mR','男女混合4×100mR','男女混合4×400mR','5km','10km','ハーフマラソン','マラソン','ロードレース','駅伝','クロスカントリー','3000mW','5000mW','10000mW','10km競歩','ハーフマラソン競歩','マラソン競歩','50km競歩','競歩','50m','60m','80m','150m','300m','600m','1000m','2000m','60mH','80mH','300mH','4×200mR') then 'seconds' else null end;
 if expected=un then return c;end if;
 return raw;
end $$;
revoke all on function private.ranking_event_group_192(text,text) from public,anon,authenticated;
create or replace function private.ranking_read_rows_v1(t uuid,k text,d1 date,d2 date,ev text,un text,loc uuid)
returns table("position" bigint,display_name text,result_value numeric,result_unit text,grade text,category text,result_date date,total_count bigint)
language plpgsql stable security definer set search_path='' as $$
begin
 if not private.ranking_active_athlete_v1(t) or not private.ranking_enabled_v1(t,k) then raise exception 'Access denied' using errcode='42501'; end if;
 if d1 is null or d2 is null or not isfinite(d1) or not isfinite(d2) or d2-d1 not between 0 and 365 then raise exception 'Invalid dates' using errcode='22023'; end if;
 if loc is not null and (k='competition' or not exists(select 1 from public.team_locations l where l.team_id=t and l.id=loc)) then raise exception 'Invalid location' using errcode='22023'; end if;
 if k='competition' then
  if ev is null or length(ev)>120 or un is null or un not in ('seconds','meters','points') then raise exception 'Invalid event' using errcode='22023'; end if;
  return query with candidates as (
   select a.id,a.name,a.grade,a.competition_category,r.result_value,r.competition_date,
    row_number() over(partition by a.id order by case when un='seconds' then r.result_value else -r.result_value end,r.competition_date,r.id) as choice
   from public.athletes a join public.competition_records r on r.team_id=a.team_id and r.athlete_id=a.id
   where a.team_id=t and a.status='active' and private.ranking_consent_ok_v1(t,a.id,k)
    and a.competition_category in ('male','female') and private.ranking_grade_valid_v1(a.grade)
    and private.ranking_event_group_192(r.event,r.result_unit)=private.ranking_event_group_192(ev,un) and r.result_unit=un and r.official and r.approval_status='approved'
    and r.result_value>0 and r.result_value::text not in ('NaN','Infinity','-Infinity') and isfinite(r.competition_date)
    and r.competition_date between d1 and d2 and (r.wind is null or (r.wind::text not in ('NaN','Infinity','-Infinity') and r.wind<=2))
   ), best as (select * from candidates where choice=1)
   select rank() over(order by case when un='seconds' then b.result_value else -b.result_value end),b.name,b.result_value,un,b.grade,b.competition_category,b.competition_date,count(*) over()
   from best b where (select count(*) from best)>=3 order by 1,b.name,b.id;
 else
  return query with totals as (
   select a.id,a.name,a.grade,a.competition_category,
   round(sum(case when k='distance' then l.distance_km else v.value end),2) as total
   from public.athletes a join public.training_logs l on l.team_id=a.team_id and l.athlete_id=a.id
   left join public.training_metric_values v on k<>'distance' and v.team_id=l.team_id and v.athlete_id=l.athlete_id and v.log_id=l.id and 'metric:'||v.metric_id::text=k
   where a.team_id=t and a.status='active' and private.ranking_consent_ok_v1(t,a.id,k)
    and l.log_date between d1 and d2 and (loc is null or l.location_id=loc) and (case when k='distance' then l.distance_km else v.value end)::text not in ('NaN','Infinity','-Infinity')
    and (case when k='distance' then l.distance_km else v.value end)>=0
   group by a.id,a.name,a.grade,a.competition_category
  )
  select rank() over(order by z.total desc),z.name,z.total,case when k='distance' then 'km' else (select m.unit from public.training_metric_definitions m where m.team_id=t and 'metric:'||m.id::text=k) end,
   case when private.ranking_grade_valid_v1(z.grade) then z.grade else null end,case when z.competition_category in ('male','female') then z.competition_category else null end,null::date,count(*) over()
  from totals z where z.total>0 and (select count(*) from totals tt where tt.total>0)>=3 order by 1,z.name,z.id;
 end if;
end $$;
create or replace function private.ranking_event_options_v1(t uuid,d1 date,d2 date)
returns table(event text,result_unit text)
language plpgsql stable security definer set search_path='' as $$
begin
 if not private.ranking_active_athlete_v1(t) or not private.ranking_enabled_v1(t,'competition') then raise exception 'Access denied' using errcode='42501';end if;
 if d1 is null or d2 is null or not isfinite(d1) or not isfinite(d2) or d2-d1 not between 0 and 365 then raise exception 'Invalid dates' using errcode='22023';end if;
 return query select private.ranking_event_group_192(r.event,r.result_unit) as grouped_event,r.result_unit from public.competition_records r join public.athletes a on a.team_id=r.team_id and a.id=r.athlete_id
 where r.team_id=t and a.status='active' and private.ranking_consent_ok_v1(t,a.id,'competition')
 and a.competition_category in ('male','female') and private.ranking_grade_valid_v1(a.grade)
 and r.result_unit in ('seconds','meters','points') and r.official and r.approval_status='approved' and r.result_value>0 and r.result_value::text not in ('NaN','Infinity','-Infinity')
 and isfinite(r.competition_date) and r.competition_date between d1 and d2
 and (r.wind is null or (r.wind::text not in ('NaN','Infinity','-Infinity') and r.wind<=2))
 group by grouped_event,r.result_unit having count(distinct a.id)>=3 order by grouped_event,r.result_unit;
end $$;
do $alias_guard$ begin
 if md5(pg_get_functiondef(to_regprocedure('private.ranking_event_group_192(text,text)'))) is distinct from 'f365185d7df05666d283a3f8363ca646' then raise exception 'Ranking alias definition mismatch: private.ranking_event_group_192(text,text)';end if;
 if md5(pg_get_functiondef(to_regprocedure('private.ranking_event_options_v1(uuid,date,date)'))) is distinct from '97e611b001923d7527175f6ad38b3dad' then raise exception 'Ranking alias definition mismatch: private.ranking_event_options_v1(uuid,date,date)';end if;
 if md5(pg_get_functiondef(to_regprocedure('private.ranking_read_rows_v1(uuid,text,date,date,text,text,uuid)'))) is distinct from '8c4e8e6aaaac4b096658ab19ea58f451' then raise exception 'Ranking alias definition mismatch: private.ranking_read_rows_v1(uuid,text,date,date,text,text,uuid)';end if;
 if has_function_privilege('anon','private.ranking_event_group_192(text,text)','execute') or has_function_privilege('authenticated','private.ranking_event_group_192(text,text)','execute') then raise exception 'Alias helper must not be exposed';end if;
end $alias_guard$;
commit;
