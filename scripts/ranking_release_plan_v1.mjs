// Offline guarded candidate generator; no database connectivity.
import {readFileSync,writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {digest,catalogMap} from './fee_release_plan_v1.mjs';
const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
export const catalogSql=read('scripts/ranking_release_catalog_v1.sql').trim().replace(/;$/,'');
const gate=read('scripts/check_beta_ranking_visibility_v1.sql').trim().replace(/;$/,'');
const raw=read('drafts/team_ranking_visibility_v1.sql');
const body=raw.slice(raw.indexOf('\nbegin;')+7,raw.lastIndexOf('\ncommit;')).trim();
if(!body.startsWith('create schema')||/^\s*(begin|commit);\s*$/im.test(body))throw Error('Invalid transaction boundary');
const legacy=['function:public.shared_distance_ranking(uuid, date, date, text, text, uuid)','function:private.shared_distance_ranking(uuid, date, date, text, text, uuid)'];
const bases=['teams','team_members','athletes','parent_links','competition_records','training_logs','training_metric_definitions','training_metric_values','team_locations','training_ranking_preferences'];
const publicNames=['ranking_read_settings_v1','ranking_set_visibility_v1','ranking_own_consent_v1','ranking_read_rows_v1','ranking_consent_settings_v1','ranking_event_options_v1'];
const helperNames=['ranking_active_athlete_v1','ranking_key_valid_v1','ranking_coach_v1','ranking_enabled_v1','ranking_consent_ok_v1','ranking_reset_member_v1','ranking_reset_link_v1','ranking_reset_athlete_v1','ranking_grade_valid_v1'];
const allowedNew=k=>/^(relation|column|constraint|index|policy):public\.team_ranking_(visibility|consent)_v1(?:$|\.)/.test(k)||
 /^trigger:public\.(team_members|parent_links|athletes)\.ranking_visibility_.*_v1$/.test(k)||
 [...publicNames,...helperNames].some(n=>k.startsWith('function:private.'+n+'('))||
 publicNames.some(n=>k.startsWith('function:public.'+n+'('));
export function guardTransition(beforeRows,afterRows){
 const before=catalogMap(beforeRows),after=catalogMap(afterRows);
 // An independent reviewed native reference is required. Do not use the
 // live catalog itself as its own proof of correctness.
 for(const t of bases)if(!before['relation:public.'+t]?.rls)throw Error('Missing RLS baseline '+t);
 for(const role of ['anon','authenticated'])if(before['role:'+role]?.bypass_rls!==false||before['role:'+role]?.superuser!==false)throw Error('Unsafe app role');
 if(before['schema:private']?.authenticated_usage!==true||before['schema:private']?.authenticated_create!==false||before['schema:private']?.anon_create!==false)throw Error('Private schema contract');
 for(const k of Object.keys(before)){
  if(allowedNew(k))throw Error('Partial or already installed '+k);
  if(!Object.hasOwn(after,k))throw Error('Would remove existing '+k);
  if(legacy.includes(k)){
   const a=before[k],b=after[k];
   if(!a.authenticated_execute||a.anon_execute||a.public_execute||b.authenticated_execute||b.anon_execute||b.public_execute)throw Error('Legacy grant contract '+k);
   const stripped={...a,authenticated_execute:false,acl:a.acl.filter(r=>r[0]!=='authenticated')};
   if(digest(stripped)!==digest(b))throw Error('Unexpected legacy changes '+k);
  }else if(digest(before[k])!==digest(after[k]))throw Error('Unexpected existing changes '+k);
 }
 for(const k of legacy)if(!before[k]||!after[k])throw Error('Missing known legacy signature');
 for(const k of Object.keys(after))if(!Object.hasOwn(before,k)&&!allowedNew(k))throw Error('Unexpected added '+k);
 for(const name of ['visibility','consent']){
  const r=after['relation:public.team_ranking_'+name+'_v1'];
  if(!r?.rls||Object.values(r.grants).some(bits=>bits.some(Boolean)))throw Error('Unsafe ranking relation '+name);
 }
 for(const ns of ['public','private'])for(const n of publicNames){
  const matches=Object.keys(after).filter(k=>k.startsWith('function:'+ns+'.'+n+'('));
  if(matches.length!==1)throw Error('Missing or overloaded API '+n);
  const contract=after[matches[0]];
  if(contract.anon_execute||contract.public_execute||!contract.authenticated_execute)throw Error('Unsafe RPC grant '+n);
 }
 for(const n of helperNames){
  const matches=Object.keys(after).filter(k=>k.startsWith('function:private.'+n+'('));
  if(matches.length!==1)throw Error('Missing/overloaded helper '+n);
  if(after[matches[0]].anon_execute||after[matches[0]].public_execute||after[matches[0]].authenticated_execute)throw Error('Helper exposed '+n);
 }
 return {before,after};
}
const literal=v=>"'"+v.replaceAll("'","''")+"'";
function assertion(snapshot,label){
 const value=JSON.stringify(snapshot);
 if(value.includes('$ranking_catalog_guard$'))throw Error('Invalid guard delimiter');
 return `do $ranking_catalog_guard$ begin
 if (select jsonb_object_agg(component,contract) from (${catalogSql}) snapshot)
 is distinct from ${literal(value)}::jsonb then
 raise exception 'Ranking catalog mismatch: ${label}' using errcode='55000';
 end if;
end $ranking_catalog_guard$;`;
}
export function guardedPlan(current,reviewedBefore,reviewedAfter){
 guardTransition(reviewedBefore,reviewedAfter);
 const target=catalogMap(current),before=catalogMap(reviewedBefore),after=catalogMap(reviewedAfter);
 if(digest(target)===digest(after))return {state:'already_complete',sql:null};
 if(digest(target)!==digest(before))return {state:'different_or_partial',differences:[...new Set([...Object.keys(target),...Object.keys(before)])].filter(k=>!Object.hasOwn(target,k)||!Object.hasOwn(before,k)||digest(target[k])!==digest(before[k])).sort(),sql:null};
 return {state:'known_baseline',sql:`-- Candidate only. Needs current restored backup, approved target, native reference and Auth tests.
begin;
set local search_path=pg_catalog,public;
set local standard_conforming_strings=on;
set local lock_timeout='5s';
set local statement_timeout='60s';
lock table ${bases.map(t=>'public.'+t).join(', ')} in share row exclusive mode;
${assertion(before,'before')}
${body}
${assertion(after,'after')}
do $gate$ begin
 if exists(select 1 from (${gate}) checks where result<>'ok') then raise exception 'Ranking gate failed' using errcode='55000';end if;
end $gate$;
commit;
`};
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
 const [actual,before,after,out]=process.argv.slice(2);
 if(actual==='--catalog-sql'){console.log(`begin read only; set local search_path=pg_catalog,public; select jsonb_agg(jsonb_build_object('component',component,'contract',contract) order by component collate "C") from (${catalogSql}) snapshot; commit;`);process.exit(0);}
 if(!actual||!before||!after)throw Error('Usage: node scripts/ranking_release_plan_v1.mjs <actual.json> <native-reference-before.json> <native-reference-after.json> [candidate.sql]');
 const plan=guardedPlan(...[actual,before,after].map(p=>JSON.parse(readFileSync(p,'utf8'))));
 console.log(JSON.stringify({state:plan.state,differences:plan.differences},null,2));
 if(out&&plan.sql)writeFileSync(out,plan.sql,{flag:'wx'});
 if(plan.state==='different_or_partial')process.exitCode=2;
}
