-- Isolated candidate. Do not apply until guarded live catalog/backup review.
-- Existing BEFORE INSERT trigger remains; no RLS policy, history or role changes.
begin;
create function public.training_metric_event_keys_v2(event_text text)
returns text[] language plpgsql immutable security invoker set search_path=''
as $$ 
declare known constant jsonb:='{"100":"100m","1000":"1000m","10000":"10000m","10000m":"10000m","10000mw":"10000mW","1000m":"1000m","100m":"100m","100mh":"100mH","10km":"10km","10km競歩":"10km競歩","110mh":"110mH","150":"150m","1500":"1500m","1500m":"1500m","150m":"150m","200":"200m","2000":"2000m","2000m":"2000m","2000msc":"2000mSC","200m":"200m","20km競歩":"20km競歩","300":"300m","3000":"3000m","3000m":"3000m","3000msc":"3000mSC","3000mw":"3000mW","300m":"300m","300mh":"300mH","35km競歩":"35km競歩","400":"400m","400m":"400m","400mh":"400mH","4x100m":"4×100mR","4x100mr":"4×100mR","4x200m":"4×200mR","4x200mr":"4×200mR","4x400m":"4×400mR","4x400mr":"4×400mR","4x800m":"4×800mR","4x800mr":"4×800mR","4×100m":"4×100mR","4×100mr":"4×100mR","4×200m":"4×200mR","4×200mr":"4×200mR","4×400m":"4×400mR","4×400mr":"4×400mR","4×800m":"4×800mR","4×800mr":"4×800mR","50":"50m","5000":"5000m","5000m":"5000m","5000mw":"5000mW","50km競歩":"50km競歩","50m":"50m","5km":"5km","60":"60m","600":"600m","600m":"600m","60m":"60m","60mh":"60mH","80":"80m","800":"800m","800m":"800m","80m":"80m","80mh":"80mH","やり投":"やり投","やり投げ":"やり投","クロスカントリー":"クロスカントリー","コンバインドa":"コンバインドA","コンバインドb":"コンバインドB","ジャベリックスロー":"ジャベリックスロー","ジャベリックボール投":"ジャベリックボール投","ソフトボール投":"ソフトボール投","ハンマー投":"ハンマー投","ハンマー投げ":"ハンマー投","ハーフ":"ハーフマラソン","ハーフマラソン":"ハーフマラソン","ハーフマラソン競歩":"ハーフマラソン競歩","フルマラソン":"マラソン","マラソン":"マラソン","マラソン競歩":"マラソン競歩","ロードレース":"ロードレース","七種競技":"七種競技","三段跳":"三段跳","三段跳び":"三段跳","三種競技":"三種競技","五種競技":"五種競技","八種競技":"八種競技","円盤投":"円盤投","円盤投げ":"円盤投","十種競技":"十種競技","四種競技":"四種競技","棒高跳":"棒高跳","棒高跳び":"棒高跳","男女混合4x100m":"男女混合4×100mR","男女混合4x100mr":"男女混合4×100mR","男女混合4x400m":"男女混合4×400mR","男女混合4x400mr":"男女混合4×400mR","男女混合4×100m":"男女混合4×100mR","男女混合4×100mr":"男女混合4×100mR","男女混合4×400m":"男女混合4×400mR","男女混合4×400mr":"男女混合4×400mR","砲丸投":"砲丸投","砲丸投げ":"砲丸投","競歩":"競歩","走り幅跳び":"走幅跳","走り高跳び":"走高跳","走幅跳":"走幅跳","走幅跳び":"走幅跳","走高跳":"走高跳","走高跳び":"走高跳","駅伝":"駅伝"}'::jsonb;
 raw text:=btrim(normalize(coalesce(event_text,''),NFKC));piece text;bit text;compact text;canon text;
 bits text[];parsed text[];result text[]:='{}';all_known boolean;
begin
 if char_length(raw)>1000 or raw='' then return result;end if;
 for piece in select regexp_replace(x,'^[[:space:]]+|[[:space:]]+$','','g') from regexp_split_to_table(raw,E'[、,;/|\n]+') x loop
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
   compact:=regexp_replace(compact,'^([0-9]+(m(h|sc|w)?)?)[.。]+$','\1');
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
