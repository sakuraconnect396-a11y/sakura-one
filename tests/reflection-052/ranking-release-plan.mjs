import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {PGlite} from '@electric-sql/pglite';
import {catalogSql,guardTransition,guardedPlan} from '../../scripts/ranking_release_plan_v1.mjs';
const src=p=>readFileSync(new URL('../../'+p,import.meta.url),'utf8');
const snap=async db=>(await db.query(catalogSql)).rows;
const bases=['teams','team_members','athletes','parent_links','competition_records','training_logs','training_metric_definitions','training_metric_values','team_locations','training_ranking_preferences'];
async function create(){
 const db=new PGlite();
 await db.exec(src('tests/ranking_fixture.sql'));
 await db.exec(`alter table athletes add column competition_category text;
 alter table competition_records add column wind numeric;
 alter table training_logs add column id uuid default gen_random_uuid();
 alter table training_logs add column location_id uuid;
 create table team_locations(id uuid,team_id uuid,name text);
 create table training_metric_definitions(id uuid,team_id uuid,label text,unit text,active boolean);
 create table training_metric_values(team_id uuid,athlete_id uuid,log_id uuid,metric_id uuid,value numeric);
 create function public.preview_training_metric_ranking(uuid,uuid,uuid[],date,date) returns integer language sql as $$select 7$$;
 revoke all on function public.preview_training_metric_ranking(uuid,uuid,uuid[],date,date) from public,anon;
 grant execute on function public.preview_training_metric_ranking(uuid,uuid,uuid[],date,date) to authenticated;
 `);
 await db.exec(src('drafts/training_ranking_preferences.sql'));
 await db.exec(src('drafts/shared_distance_ranking.sql'));
 for(const t of bases)await db.exec('alter table public.'+t+' enable row level security');
 await db.exec('set search_path=pg_catalog,public');
 return db;
}
const ref=await create(),target=await create();
try{
 const before=await snap(ref);await ref.exec(src('drafts/team_ranking_visibility_v1.sql'));const after=await snap(ref);
 guardTransition(before,after);
 assert.equal(guardedPlan(before,before,after).state,'known_baseline');
 const plan=guardedPlan(await snap(target),before,after);
 assert.equal(plan.state,'known_baseline');assert.ok(plan.sql);
 const reject=Error('revert test');
 for(const drift of [
  "grant execute on function public.shared_distance_ranking(uuid,date,date,text,text,uuid) to anon",
  "alter table public.training_logs disable row level security",
  "create function public.shared_distance_ranking(uuid,date,date) returns integer language sql as $$select 0$$",
  "create function public.ranking_read_settings_v1(uuid) returns integer language sql as $$select 0$$",
  "alter table public.training_logs add column unexpected numeric",
  "drop trigger ranking_consent_membership_delete on public.team_members",
  "grant select on public.training_logs to anon",
  "alter function public.preview_training_metric_ranking(uuid,uuid,uuid[],date,date) stable",
 ]){
  await assert.rejects(target.transaction(async tx=>{await tx.exec(drift);assert.equal(guardedPlan(await snap(tx),before,after).state,'different_or_partial',drift);throw reject;}),e=>e===reject);
 }
 // Drift between planning and execution must abort before any new object.
 await target.exec('grant execute on function public.shared_distance_ranking(uuid,date,date,text,text,uuid) to anon');
 await assert.rejects(target.exec(plan.sql),e=>e.code==='55000');
 await target.exec('rollback; revoke execute on function public.shared_distance_ranking(uuid,date,date,text,text,uuid) from anon;');
 assert.deepEqual(await snap(target),before);
 // An unexpected post-migration grant fails the after guard and rolls back.
 const bad=plan.sql.replace('do $ranking_catalog_guard$ begin\n if (select jsonb_object_agg(component,contract) from (', 'do $ranking_catalog_guard$ begin\n if (select jsonb_object_agg(component,contract) from ('); // locate second guard
 const at=bad.lastIndexOf('do $ranking_catalog_guard$ begin');
 const injected=bad.slice(0,at)+'grant execute on function public.ranking_read_settings_v1(uuid) to anon;\n'+bad.slice(at);
 await assert.rejects(target.exec(injected),e=>e.code==='55000');await target.exec('rollback');
 assert.deepEqual(await snap(target),before);
 // Data in old tables stays exactly unchanged under the guarded upgrade.
 const u=n=>'00000000-0000-0000-0000-'+String(n).padStart(12,'0'),t=u(1),coach=u(2),ath=u(3),who=u(4);
 await target.query('insert into public.teams values($1)',[t]);
 await target.query("insert into public.team_members values($1,$2,'coach'),($1,$3,'athlete')",[t,coach,who]);
 await target.query("insert into public.athletes values($1,$2,$3,'active','架空選手','中学1年','male')",[t,ath,who]);
 await target.query("insert into public.training_logs(team_id,athlete_id,log_date,distance_km) values($1,$2,'2026-12-01',5.25)",[t,ath]);
 await target.query("insert into public.training_ranking_preferences values($1,$2,$3,'named')",[t,ath,who]);
 const rows=async()=>Promise.all(bases.map(t=>target.query('select * from public.'+t).then(x=>x.rows)));
 const saved=await rows();
 await target.exec(plan.sql);
 assert.deepEqual(await rows(),saved);
 assert.equal(guardedPlan(await snap(target),before,after).state,'already_complete');
 const as=(actor,sql,params=[])=>target.transaction(async tx=>{await tx.exec('set local role '+(actor?'authenticated':'anon'));if(actor)await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[actor]);return (await tx.query(sql,params)).rows;});
 assert.deepEqual(await as(who,'select * from public.ranking_read_settings_v1($1)',[t]),[]);
 const visible=await as(coach,'select * from public.ranking_read_settings_v1($1)',[t]);assert.ok(visible.every(r=>!r.enabled));
 for(const schema of ['public','private'])await assert.rejects(as(who,`select * from ${schema}.shared_distance_ranking($1,'2026-12-01','2026-12-31','all','all',null)`,[t]),{code:'42501'});
 assert.equal((await as(coach,'select public.preview_training_metric_ranking($1,$2,$3,$4,$5) value',[t,u(10),[ath],'2026-12-01','2027-01-01']))[0].value,7);
 console.log('PASS: exact before/after cutover, 8 catalog drifts, before/after atomic rollback, old preferences/logs preserved, old API blocked, default hidden, coach RPC retained');
}finally{await ref.close();await target.close();}
