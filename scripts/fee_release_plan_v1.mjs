// Offline planner for reviewed catalog exports. No database connection or credentials.
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
const root=new URL('../',import.meta.url);
const read=path=>readFileSync(new URL(path,root),'utf8');
export const catalogSql=read('scripts/fee_release_catalog_v1.sql').trim().replace(/;$/,'');
export const stages=['weekly_attendance_090','sibling_fee_settings_v1','sibling_fee_issue_v1','sibling_fee_enrollment_v1','sibling_fee_course_price_v1','sibling_fee_deadlines_v1','sibling_fee_preview_breakdown_v1','fee_receipt_expected_v1','family_course_age_v1'];
// Reference stages are exact catalog snapshots, not a list of names granting authority.
// The already deployed weekly/settings/issue base is required. Do not recreate it.
export const minStage=3;
const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
export const digest=v=>createHash('sha256').update(canonical(v)).digest('hex');
export function catalogMap(rows){
 if(!Array.isArray(rows)||!rows.length)throw Error('Catalog snapshot missing');
 const result=Object.create(null);
 for(const {component,contract} of rows){
  if(typeof component!=='string'||!contract||typeof contract!=='object'||Array.isArray(contract)||Object.hasOwn(result,component))throw Error('Invalid or duplicate catalog component');
  result[component]=contract;
 }
 return result;
}
export function classify(current,reference){
 const cur=catalogMap(current);
 if(!Array.isArray(reference)||reference.length!==stages.length+1||
    reference.some((r,i)=>r?.stage!==i))throw Error('Reference must contain every ordered, reviewed stage');
 const matches=reference.filter(x=>digest(catalogMap(x.rows))===digest(cur));
 if(matches.length===1){
  const matched=matches[0];
  return {state:matched.stage<minStage?'base_not_ready':matched.stage===stages.length?'already_complete':'known_prefix',stage:matched.stage,remaining:stages.slice(matched.stage)};
 }
 const changes=ref=>{const target=catalogMap(ref.rows);return [...new Set([...Object.keys(target),...Object.keys(cur)])].sort().filter(k=>!Object.hasOwn(target,k)||!Object.hasOwn(cur,k)||digest(target[k])!==digest(cur[k]));};
 const closest=reference.map(r=>({stage:r.stage,differences:changes(r)})).sort((a,b)=>a.differences.length-b.differences.length)[0];
 return {state:'different_or_partial_catalog',closest}; // no runnable SQL
}
function migrationBody(name){
 const raw=read('drafts/'+name+'.sql');
 // Strip only the outer transaction statements. Never silently accept another transaction.
 const matches=[...raw.matchAll(/^\s*(begin|commit);\s*$/gim)];
 if(matches.length!==2||matches[0][1].toLowerCase()!=='begin'||matches[1][1].toLowerCase()!=='commit'||raw.slice(matches[1].index+matches[1][0].length).trim())throw Error('Unexpected migration transaction: '+name);
 return raw.slice(matches[0].index+matches[0][0].length,matches[1].index).trim();
}
const literal=value=>"'"+value.replaceAll("'","''")+"'";
const assertion=(rows,label)=>{
 const payload=JSON.stringify(catalogMap(rows));
 if(payload.includes('$fee_guard$'))throw Error('Unexpected guard delimiter in reference');
 return `do $fee_guard$ begin
 if (select jsonb_object_agg(component,contract) from (${catalogSql}) snapshot)
 is distinct from ${literal(payload)}::jsonb then
 raise exception 'Monthly fee catalog mismatch: ${label}' using errcode='55000';
 end if;
end $fee_guard$;`;
};
export function guardedPlan(current,reference){
 const match=classify(current,reference);
 if(match.state!=='known_prefix')return {match,sql:null};
 const before=reference.find(r=>r.stage===match.stage);
 const next=reference.find(r=>r.stage===match.stage+1);
 // One reviewed stage at a time; own transaction, no automatic execution. Lock
 // relevant existing relations so concurrent writes cannot cross the DDL.
 const locks=['public.teams','public.team_members','public.athletes','public.parent_links','public.fee_courses','public.athlete_fee_settings','public.fee_deadlines','public.monthly_fees','public.practice_week_090','sakura_sibling_fee_v1.settings','sakura_sibling_fee_v1.issuance_receipts'];
 const sql=`-- CANDIDATE ONLY. Requires approved, backed up, isolated database and operator review.
begin;
set local search_path=pg_catalog,public;
set local standard_conforming_strings=on;
set local lock_timeout='5s';
set local statement_timeout='60s';
lock table ${locks.join(', ')} in share row exclusive mode;
${assertion(before.rows,'before')}
${migrationBody(stages[match.stage])}
${assertion(next.rows,'after')}
commit;
`;
 return {match,sql};
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
 const [actualPath,referencePath,out]=process.argv.slice(2);
 if(actualPath==='--catalog-sql'){
  // For an already authorized, isolated native database only. Print SQL, never connect.
  console.log(`begin read only;
set local search_path=pg_catalog,public;
select jsonb_agg(jsonb_build_object('component',component,'contract',contract) order by component collate "C") from (${catalogSql}) snapshot;
commit;`);
  process.exit(0);
 }
 if(!actualPath||!referencePath)throw Error('Usage: node scripts/fee_release_plan_v1.mjs <catalog.json> <reviewed-reference.json> [new-output.sql]');
 const actual=JSON.parse(readFileSync(actualPath,'utf8')),reference=JSON.parse(readFileSync(referencePath,'utf8'));
 const plan=guardedPlan(actual,reference);
 console.log(JSON.stringify(plan.match,null,2));
 if(out&&plan.sql)writeFileSync(out,plan.sql,{flag:'wx'});
 if(plan.match.state!=='known_prefix'&&plan.match.state!=='already_complete')process.exitCode=2;
}
