// Test-only local SQL bridge. No network, real credentials, or live data.
// A fixed actor map stands in for authenticated JWT subjects; every RPC runs
// with authenticated/anon PostgreSQL role and the actual migration functions.
import {PGlite} from '@electric-sql/pglite';
import {readFileSync} from 'node:fs';
import {createInterface} from 'node:readline';
const src=p=>readFileSync(new URL('../../'+p,import.meta.url),'utf8');
const db=new PGlite(),u=n=>'00000000-0000-0000-0000-'+String(n).padStart(12,'0');
const teams={'fixture-team':u(1),'fixture-other-team':u(2)};
const persons={a:u(11),sibling:u(12),c:u(13),d:u(14)};
const actors={coach:u(3),athlete:u(21),parent:u(4),outside:u(5),sibling:u(22),c:u(23),d:u(24),anonymous:null};
const team=teams['fixture-team'],metric=u(31);
const aliasMode=process.env.SAKURA_RANK_ALIAS192??'';
await db.exec(src('tests/ranking_fixture.sql'));
await db.exec(`alter table athletes add column competition_category text;
alter table competition_records add column wind numeric;
alter table training_logs add column id uuid default gen_random_uuid();
alter table training_logs add column location_id uuid;
create table team_locations(id uuid,team_id uuid,name text);
create table training_metric_definitions(id uuid,team_id uuid,label text,unit text,active boolean);
create table training_metric_values(team_id uuid,athlete_id uuid,log_id uuid,metric_id uuid,value numeric);
create schema private;
grant usage on schema private to authenticated;
create function public.shared_distance_ranking(uuid,date,date,text,text,uuid) returns integer language sql as $$select 99$$;
create function private.shared_distance_ranking(uuid,date,date,text,text,uuid) returns integer language sql as $$select 99$$;
revoke all on function public.shared_distance_ranking(uuid,date,date,text,text,uuid),private.shared_distance_ranking(uuid,date,date,text,text,uuid) from public,anon;
grant execute on function public.shared_distance_ranking(uuid,date,date,text,text,uuid),private.shared_distance_ranking(uuid,date,date,text,text,uuid) to authenticated;`);
await db.exec(src('tests/ranking-diary-isolation-fixture-v1.sql'));
await db.query('insert into teams values($1),($2)',[team,teams['fixture-other-team']]);
await db.query("insert into team_members values($1,$2,'coach'),($1,$3,'parent'),($4,$5,'coach')",[team,actors.coach,actors.parent,teams['fixture-other-team'],actors.outside]);
await db.query('insert into training_metric_definitions values($1,$2,$3,$4,true)',[metric,team,'投てき回数','回']);
for(const [i,k] of Object.keys(persons).entries()){
 const a=persons[k],actor=actors[k==='a'?'athlete':k],log=u(i+41);
 await db.query("insert into athletes values($1,$2,$3,'active',$4,'中1','male')",[team,a,actor,'架空選手'+(i+1)]);
 await db.query("insert into team_members values($1,$2,'athlete')",[team,actor]);
 await db.query("insert into training_logs(team_id,athlete_id,log_date,distance_km,id) values($1,$2,'2026-12-02',$3,$4)",[team,a,8+i,log]);
 await db.query('insert into training_metric_values values($1,$2,$3,$4,$5)',[team,a,log,metric,15+i]);
 await db.query("insert into competition_records(team_id,athlete_id,event,result_value,result_unit,competition_date,approval_status,official,wind) values($1,$2,$3,$4,'seconds','2026-12-02','approved',true,0)",[team,a,aliasMode?['１５００Ｍ','1500','1500m','1500.'][i]:'1500m',240+i]);
 if(aliasMode&&i===0)await db.query("insert into competition_records(team_id,athlete_id,event,result_value,result_unit,competition_date,approval_status,official,wind) values($1,$2,'1500',$3,'seconds','2026-12-03','approved',true,0)",[team,a,239]);
}
await db.query('insert into parent_links values($1,$2,$3),($1,$4,$3)',[team,persons.a,actors.parent,persons.sibling]);
await db.exec(src('drafts/team_ranking_visibility_v1.sql'));
if(aliasMode==='candidate')await db.exec(src('drafts/ranking_event_alias_192_review.sql'));
const funcs={
 ranking_read_settings_v1:['t'],
 ranking_set_visibility_v1:['t','k','v'],
 ranking_consent_settings_v1:['t','a'],
 ranking_own_consent_v1:['t','a','k','v'],
 ranking_read_rows_v1:['t','k','d1','d2','ev','un','loc'],
 ranking_event_options_v1:['t','d1','d2'],
};
const scalar=new Set(['ranking_set_visibility_v1','ranking_own_consent_v1']);
const tfield=x=>Object.hasOwn(teams,x)?teams[x]:x;
const afield=x=>Object.hasOwn(persons,x)?persons[x]:x;
const arg=(key,x)=>key==='t'?tfield(x):key==='a'?afield(x):x;
const run=async(actor,query,args)=>db.transaction(async tx=>{
 await tx.exec('set local role '+(actors[actor]?'authenticated':'anon'));
 if(actors[actor])await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[actors[actor]]);
 return (await tx.query(query,args)).rows;
});
async function handle(req){
 const {actor,name,params}=req;
 if(!Object.hasOwn(actors,actor))throw Error('Unknown synthetic actor');
 if(name==='fixture_diary_count'){
  if(Object.keys(params).sort().join(',')!=='a,t')throw Error('Invalid params');
  const rows=await run(actor,'select count(*)::integer as count from training_logs where team_id=$1 and athlete_id=$2',[tfield(params.t),afield(params.a)]);
  return rows[0].count;
 }
 if(name==='fixture_parent_diary_consent'){
  // Test fixture only: the athlete's own diary-sharing grant, never rankings.
  if(actor!=='athlete'||JSON.stringify(params)!=='{"enabled":true}')throw Error('Invalid fixture action');
  await db.query('insert into diary_parent_grants values($1,$2,$3)',[team,persons.a,actors.athlete]);return true;
 }
 if(name==='fixture_old_API'){
  return run(actor,"select public.shared_distance_ranking($1,'2026-12-01','2026-12-31','all','all',null)",[team]);
 }
 if(!Object.hasOwn(funcs,name)||!params||Object.keys(params).sort().join(',')!==[...funcs[name]].sort().join(','))throw Error('Invalid fixed RPC contract');
 const fields=funcs[name];
 // PostgREST serializes SQL date as YYYY-MM-DD, unlike PGlite JS Date.
 const projection=name==='ranking_read_rows_v1'?'position,display_name,result_value,result_unit,grade,category,result_date::text as result_date,total_count':'*';
 const rows=await run(actor,`select ${projection} from public.${name}(${fields.map((_,i)=>'$'+(i+1)).join(',')})`,fields.map(k=>arg(k,params[k])));
 return scalar.has(name)?rows[0][name]:rows;
}
console.log(JSON.stringify({ready:true}));
for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
 try{const data=await handle(JSON.parse(line));console.log(JSON.stringify({status:200,data},(_,x)=>typeof x==='bigint'?Number(x):x));}
 catch(e){console.log(JSON.stringify({status:e.code==='42501'?403:e.code==='22023'?400:500,data:{code:e.code??'fixture_error'}}));}
}
await db.close();
