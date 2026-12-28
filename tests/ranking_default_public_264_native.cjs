/* Run only against disposable empty PG17 on localhost:55442. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {Client}=require(process.env.PG_NODE_CLIENT||'pg'),root=path.join(__dirname,'..');
const id=n=>'00000000-0000-0000-0000-'+String(n).padStart(12,'0'),t=id(1),other=id(2),coach=id(3),parent=id(4),outsider=id(5),ath=[11,12,13,14,15].map(id),u=[21,22,23,24,25].map(id),metric=id(31),key='metric:'+metric;
const config={host:'127.0.0.1',port:55442,user:'postgres',database:'postgres'};
async function connect(){const p=new Client(config);await p.connect();return p}
async function as(actor,sql,params=[]){const c=await connect();try{await c.query('begin');await c.query('set local role '+(actor?'authenticated':'anon'));await c.query("select set_config('request.jwt.claim.sub',$1,true)",[actor||'']);const q=await c.query(sql,params);await c.query('commit');return q.rows}catch(e){await c.query('rollback');throw e}finally{await c.end()}}
const settings=(actor,team=t)=>as(actor,'select * from public.ranking_read_settings_v1($1)',[team]);
const vis=(actor,k,v,team=t)=>as(actor,'select public.ranking_set_visibility_v1($1,$2,$3)',[team,k,v]);
const old=(actor,a,k,v,team=t)=>as(actor,'select public.ranking_own_consent_v1($1,$2,$3,$4)',[team,a,k,v]);
const choice=async(actor,a,k,v=null,expected=null,team=t)=>(await as(actor,'select public.ranking_own_choice_v2($1,$2,$3,$4,$5) as choice',[team,a,k,v,expected]))[0].choice;
const rows=(actor,k,team=t)=>as(actor,"select * from public.ranking_read_rows_v1($1,$2,'2026-12-01','2026-12-31','100m','seconds')",[team,k]);
const denied=(f,code='42501')=>assert.rejects(f,{code});
(async()=>{const p=await connect();
try{
 assert.equal((await p.query("select to_regclass('public.teams') is null as empty")).rows[0].empty,true,'Run only on empty disposable database');
 await p.query(fs.readFileSync(path.join(root,'tests/ranking_fixture.sql'),'utf8'));
 await p.query(`alter table athletes add column competition_category text;
 alter table competition_records add column wind numeric; alter table training_logs add column id uuid default gen_random_uuid(); alter table training_logs add column location_id uuid;
 create table team_locations(id uuid,team_id uuid,name text);create table training_metric_definitions(id uuid,team_id uuid,label text,unit text,active boolean);
 create table training_metric_values(team_id uuid,athlete_id uuid,log_id uuid,metric_id uuid,value numeric);
 insert into teams values ('${t}'),('${other}');insert into team_members values ('${t}','${coach}','coach'),('${t}','${parent}','parent'),('${other}','${outsider}','coach');
 insert into training_metric_definitions values ('${metric}','${t}','架空練習指標','回',true);
 create schema private;create function public.shared_distance_ranking(uuid,date,date,text,text,uuid) returns integer language sql as $$select 99$$;
 create function private.shared_distance_ranking(uuid,date,date,text,text,uuid) returns integer language sql as $$select 99$$;
 grant usage on schema private to authenticated;grant execute on function private.shared_distance_ranking(uuid,date,date,text,text,uuid) to authenticated;`);
 for(let i=0;i<5;i++){
  await p.query("insert into athletes values($1,$2,$3,'active',$4,'中1','male')",[t,ath[i],u[i],'架空'+i]);await p.query("insert into team_members values($1,$2,'athlete')",[t,u[i]]);
  await p.query("insert into training_logs(team_id,athlete_id,log_date,distance_km) values($1,$2,'2026-12-02',$3)",[t,ath[i],10+i]);
  await p.query("insert into competition_records(team_id,athlete_id,event,result_value,result_unit,competition_date,approval_status,official,wind) values($1,$2,'100m',$3,'seconds','2026-12-02','approved',true,0)",[t,ath[i],12+i]);
 }
 await p.query('insert into parent_links values($1,$2,$3)',[t,ath[0],parent]);
 await p.query(fs.readFileSync(path.join(root,'drafts/team_ranking_visibility_v1.sql'),'utf8'));
 // Explicit previously disabled competition stays disabled. Existing athlete's
 // explicit false distance must not be mistaken for an unconfigured row.
 await vis(coach,'competition',false);
 // Second team has an existing false athlete choice; preserve existing settings.
 await vis(outsider,'distance',false,other);
 await p.query("insert into team_ranking_consent_v1(team_id,athlete_id,user_id,ranking_key,allowed) values($1,$2,$3,'competition',false)",[t,ath[4],u[4]]);
 const snapshot=async()=> (await p.query("select (select jsonb_agg(to_jsonb(x) order by team_id,ranking_key) from team_ranking_visibility_v1 x) as v,(select jsonb_agg(to_jsonb(x) order by team_id,athlete_id,user_id,ranking_key) from team_ranking_consent_v1 x) as c")).rows[0];
 const before=await snapshot();
 const script=fs.readFileSync(path.join(root,'drafts/ranking_default_public_264_review.sql'),'utf8');
 // Verify default ROLLBACK does nothing, including function definitions.
 await p.query(script);assert.deepEqual(await snapshot(),before);
 assert.equal((await p.query("select to_regprocedure('public.ranking_own_choice_v2(uuid,uuid,text,boolean,boolean)') is null as absent")).rows[0].absent,true);
 await p.query(script.replace(/rollback;\s*$/,'commit;'));
 assert.deepEqual(await snapshot(),before);
 const def=(await settings(coach)).map(x=>[x.ranking_key,x.enabled]);assert.deepEqual(def,[['competition',false],['distance',true],[key,false]]);
 assert.deepEqual((await settings(u[0])).map(x=>x.ranking_key),['distance']);
 assert.equal((await settings(outsider,other)).find(x=>x.ranking_key==='distance').enabled,false);
 assert.deepEqual(await choice(u[0],ath[0],'distance'),{allowed:false,decided:false,enabled:true});
 assert.deepEqual(await choice(u[4],ath[4],'competition'),{allowed:false,decided:true,enabled:false});
 assert.deepEqual(await snapshot(),before);
 assert.deepEqual(await rows(u[1],'distance'),[]);
 for(const who of [parent,outsider,null])await denied(()=>rows(who,'distance'));
 await denied(()=>choice(u[0],ath[1],'distance'));await denied(()=>choice(parent,ath[1],'distance'));await denied(()=>choice(outsider,ath[0],'distance'));await denied(()=>choice(null,ath[0],'distance'));
 await denied(()=>as(u[0],'select * from public.team_ranking_consent_v1'));
 await denied(()=>choice(u[0],ath[0],key), '22023');
 await choice(u[0],ath[0],'distance',true,null);
 for(let i=1;i<4;i++)await choice(u[i],ath[i],'distance',true,null);
 assert.equal((await rows(u[1],'distance')).length,3);assert.ok(!(await rows(u[1],'distance')).some(x=>x.display_name==='架空0'));
 await choice(parent,ath[0],'distance',true,null);assert.equal((await rows(u[1],'distance')).length,4);
 await choice(u[0],ath[0],'distance',false,true);assert.equal((await rows(u[1],'distance')).length,3);
 assert.deepEqual(await choice(u[0],ath[0],'distance'),{decided:true,allowed:false,enabled:true});
 await denied(()=>choice(u[0],ath[0],'distance',true,null),'40001');
 await vis(coach,'competition',true);assert.deepEqual(await choice(u[4],ath[4],'competition'),{decided:true,allowed:false,enabled:true});
 for(let i=1;i<4;i++)await choice(u[i],ath[i],'competition',true,null);
 assert.equal((await rows(u[1],'competition')).length,3);
 assert.ok(!(await rows(u[1],'competition')).some(x=>x.display_name==='架空4'));
 await vis(coach,'distance',false);await denied(()=>rows(u[1],'distance'));await denied(()=>choice(u[0],ath[0],'distance',true,false));
 await choice(u[1],ath[1],'distance',false,true);await vis(coach,'distance',true);
 assert.deepEqual(await rows(u[0],'distance'),[]); // now less than 3
 await old(u[1],ath[1],'distance',true);assert.equal((await rows(u[0],'distance')).length,3);
 // Concurrent first decisions: exactly one succeeds; stale initial selection
 // doesn't override an explicit false.
 const choices=await Promise.allSettled([choice(u[4],ath[4],'distance',false,null),choice(u[4],ath[4],'distance',true,null)]);
 assert.equal(choices.filter(x=>x.status==='fulfilled').length,1);assert.equal(choices.find(x=>x.status==='rejected').reason.code,'40001');
 // Unlink and rejoin never reuse old consent.
 await p.query('delete from parent_links where parent_user_id=$1',[parent]);await denied(()=>choice(parent,ath[0],'distance'));
 await p.query('insert into parent_links values($1,$2,$3)',[t,ath[0],parent]);
 assert.deepEqual(await choice(parent,ath[0],'distance'),{allowed:false,decided:false,enabled:true});
 await p.query("update athletes set status='paused' where id=$1",[ath[2]]);await denied(()=>rows(u[2],'distance'));await denied(()=>choice(u[2],ath[2],'distance'));
 // Cannot rerun the migration over changed definitions. Rollback on rejection.
 await assert.rejects(p.query(script.replace(/rollback;\s*$/,'commit;')));await p.query('rollback');
 console.log('PASS PostgreSQL17.12 exact catalog guard and rollback, default team visibility, no auto consent or data modification, previous explicit private choices, athlete/parent scopes, custom metrics unchanged, CAS concurrent first decision, disabled ranking, role/link revocation and <3 suppression');
}finally{await p.end()}})().catch(e=>{console.error(e);process.exitCode=1});
