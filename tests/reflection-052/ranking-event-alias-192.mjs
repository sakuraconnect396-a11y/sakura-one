import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {PGlite} from '@electric-sql/pglite';
const db=new PGlite(),id=n=>'00000000-0000-0000-0000-'+String(n).padStart(12,'0');
const t=id(1),other=id(2),coach=id(3),parent=id(4),outside=id(5),athletes=[11,12,13,14,15].map(id),users=[21,22,23,24,25].map(id);
const read=path=>readFile(new URL('../../'+path,import.meta.url),'utf8');
await db.exec(await read('tests/ranking_fixture.sql'));
await db.exec(`alter table athletes add column competition_category text;
alter table competition_records add column wind numeric;
alter table training_logs add column id uuid default gen_random_uuid();
alter table training_logs add column location_id uuid;
create table team_locations(id uuid,team_id uuid,name text);
create table training_metric_definitions(id uuid,team_id uuid,label text,unit text,active boolean);
create table training_metric_values(team_id uuid,athlete_id uuid,log_id uuid,metric_id uuid,value numeric);
create schema private; grant usage on schema private to authenticated;
create function public.shared_distance_ranking(uuid,date,date,text,text,uuid) returns integer language sql as $$select 99$$;
create function private.shared_distance_ranking(uuid,date,date,text,text,uuid) returns integer language sql as $$select 99$$;
grant execute on function private.shared_distance_ranking(uuid,date,date,text,text,uuid) to authenticated;`);
await db.exec(await read('tests/ranking-diary-isolation-fixture-v1.sql'));
await db.query('insert into teams values($1),($2)',[t,other]);
await db.query("insert into team_members values ($1,$2,'coach'),($1,$3,'parent'),($4,$5,'coach')",[t,coach,parent,other,outside]);
for(let i=0;i<5;i++){
 // Two distinct athletes intentionally share the same display name.
 await db.query("insert into athletes values($1,$2,$3,'active',$4,'中1','male')",[t,athletes[i],users[i],i<2?'架空同姓同名':'架空'+i]);
 await db.query("insert into team_members values($1,$2,'athlete')",[t,users[i]]);
 await db.query("insert into training_logs(team_id,athlete_id,log_date,distance_km) values($1,$2,'2026-12-02',$3)",[t,athletes[i],10+i]);
}
await db.query('insert into parent_links values($1,$2,$3)',[t,athletes[0],parent]);
const insert=async(i,event,value,unit='seconds',approval='approved',official=true,wind=null,date='2026-12-02')=>db.query('insert into competition_records(team_id,athlete_id,event,result_value,result_unit,competition_date,approval_status,official,wind) values($1,$2,$3,$4,$5,$6,$7,$8,$9)',[t,athletes[i],event,value,unit,date,approval,official,wind]);
for(const [i,e,v] of [[0,'１５００Ｍ',242],[0,'1500.',239],[1,'1500',240],[2,'1500m',240],[3,'1500M',222],[4,'1500m',100]])await insert(i,e,v);
for(const [i,e,v] of [[0,'走幅跳び',5.1],[1,'走り幅跳び',5.4],[2,'走幅跳',5.2]])await insert(i,e,v,'meters');
for(let i=0;i<3;i++){await insert(i,'5000m',1000+i);await insert(i,'5KM',1100+i);await insert(i,'Custom race',200+i);}
await insert(0,'1500m',100,'seconds','pending');
await insert(1,'1500m',100,'seconds','approved',false);
await insert(2,'1500m',100,'seconds','approved',true,2.1);
await insert(2,'1500m',100,'seconds','approved',true,null,'2026-11-30');
await insert(0,'1500.3000',100);await insert(0,'1500m',5,'meters');
await db.exec(await read('drafts/team_ranking_visibility_v1.sql'));
async function as(actor,sql,params=[]){return db.transaction(async tx=>{await tx.exec('set local role '+(actor?'authenticated':'anon'));if(actor)await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[actor]);return (await tx.query(sql,params)).rows;});}
const set=(k,v)=>as(coach,'select ranking_set_visibility_v1($1,$2,$3)',[t,k,v]);
const consent=(actor,a,k,v=true)=>as(actor,'select ranking_own_consent_v1($1,$2,$3,$4)',[t,a,k,v]);
const options=(actor=users[1],team=t)=>as(actor,"select * from ranking_event_options_v1($1,'2026-12-01','2026-12-31')",[team]);
const rows=(actor=users[1],event='1500m',unit='seconds',team=t,k='competition')=>as(actor,"select * from ranking_read_rows_v1($1,$2,'2026-12-01','2026-12-31',$3,$4)",[team,k,event,unit]);
await assert.rejects(options(),{code:'42501'});
await set('competition',true);await set('distance',true);
for(const k of ['competition','distance']){for(let i=0;i<4;i++)await consent(users[i],athletes[i],k);await consent(parent,athletes[0],k);}
await consent(users[3],athletes[3],'competition',false);
assert.equal((await rows()).length,0);assert.ok(!(await options()).some(r=>r.event==='1500m'));
const oldDistance=await rows(users[1],null,null,t,'distance');
const recordSnapshot=async()=>JSON.stringify((await db.query('select * from competition_records order by id')).rows);
const before=await recordSnapshot();
await db.exec(await read('drafts/ranking_event_alias_192_review.sql'));
// Optional exact deployed HTML parity, limited to the existing pure event
// helpers and recognized units. Unrecognized and unit-invalid raw labels
// deliberately retain exact spelling in SQL, even when beta191 trims them.
if(process.argv[2]){
 const html=await readFile(process.argv[2],'utf8');
 const profiles=html.slice(html.indexOf('const athleteEventGroups157=['),html.indexOf('function profileEventNames157'));
 const results=html.slice(html.indexOf('const resultMeters191='),html.indexOf('// Only unresolved requests in this login; never persist competition data to storage.'));
 assert.ok(profiles.length<6000&&profiles.length>1000&&results.length<3000&&results.length>500);
 const {groups,group,unit}=new Function(profiles+results+';return {groups:athleteEventGroups157,group:resultEventGroup191,unit:resultEventUnit191};')();
 const full=s=>s.replace(/[!-~]/g,c=>String.fromCharCode(c.charCodeAt(0)+0xfee0));
 const names=groups.flatMap(g=>g[1]),samples=[];
 for(const name of names){
  const kind=unit(name);
  for(const spelling of [name,full(name),name.toUpperCase(),name.toLowerCase(), ' '+name+' ',name.replace(/(\d+)m(?=[HSW]|$)/,'$1 m '),name.replace('×','x')]){
   if(group(spelling,kind)===name)samples.push([spelling,kind,name]);
  }
 }
 for(const [raw,name] of Object.entries({'走り幅跳び':'走幅跳','走幅跳び':'走幅跳','走り高跳び':'走高跳','走高跳び':'走高跳','三段跳び':'三段跳','棒高跳び':'棒高跳','砲丸投げ':'砲丸投','円盤投げ':'円盤投','ハンマー投げ':'ハンマー投','やり投げ':'やり投','ハーフ':'ハーフマラソン','フルマラソン':'マラソン','1500.':'1500m','１５００。':'1500m','５ｋｍ':'5km','4 x 100 m r':'4×100mR'}))samples.push([raw,unit(name),name]);
 for(const [raw,u,canonical] of samples){
  const r=(await db.query('select private.ranking_event_group_192($1,$2) as event',[raw,u])).rows[0].event;
  assert.equal(r,canonical,JSON.stringify([raw,u]));
 }
 console.log('PASS exact beta191 known-event parity',samples.length,'cases');
}
const expected=[{event:'1500m',result_unit:'seconds'},{event:'5000m',result_unit:'seconds'},{event:'5km',result_unit:'seconds'},{event:'Custom race',result_unit:'seconds'},{event:'走幅跳',result_unit:'meters'}];
assert.deepEqual((await options()).sort((a,b)=>a.event.localeCompare(b.event)),expected.sort((a,b)=>a.event.localeCompare(b.event)));
const rank=await rows();assert.equal(rank.length,3);assert.deepEqual(rank.map(x=>Number(x.result_value)),[239,240,240]);assert.deepEqual(rank.map(x=>Number(x.position)),[1,2,2]);assert.equal(rank.filter(x=>x.display_name==='架空同姓同名').length,2);
assert.deepEqual(await rows(users[1],'１５００Ｍ'),rank);
assert.deepEqual((await rows(users[1],'走幅跳','meters')).map(x=>Number(x.result_value)),[5.4,5.2,5.1]);
assert.deepEqual((await rows(users[1],'5000m')).map(x=>Number(x.result_value)),[1000,1001,1002]);
assert.deepEqual((await rows(users[1],'5km')).map(x=>Number(x.result_value)),[1100,1101,1102]);
assert.deepEqual(await rows(users[1],'1500m','meters'),[]);assert.deepEqual(await rows(users[1],'1500.3000'),[]);
assert.deepEqual(await rows(users[1],null,null,t,'distance'),oldDistance);
assert.equal(await recordSnapshot(),before);
for(const actor of [coach,parent,outside,null]){await assert.rejects(options(actor),{code:'42501'});await assert.rejects(rows(actor),{code:'42501'});}
await assert.rejects(options(users[1],other),{code:'42501'});
await assert.rejects(as(users[1],"select private.ranking_event_group_192('1500','seconds')"),{code:'42501'});
await assert.rejects(as(users[1],"select * from public.team_ranking_consent_v1"),{code:'42501'});
await assert.rejects(as(users[1],"select public.shared_distance_ranking($1,'2026-12-01','2026-12-31','all','all',null)",[t]),{code:'42501'});
await consent(parent,athletes[0],'competition',false);assert.deepEqual(await rows(),[]);assert.ok(!(await options()).some(r=>r.event==='1500m'));
await consent(parent,athletes[0],'competition',true);assert.equal((await rows()).length,3);
await db.query("update athletes set status='paused' where id=$1",[athletes[2]]);
assert.deepEqual(await rows(),[]);await assert.rejects(rows(users[2]),{code:'42501'});
await set('competition',false);await assert.rejects(options(),{code:'42501'});await assert.rejects(rows(),{code:'42501'});
assert.equal(await recordSnapshot(),before);
await db.exec(await read('drafts/ranking_event_alias_192_review_reverse_review.sql'));
assert.equal(await recordSnapshot(),before);
console.log('PASS SQL alias group, minimum 3 distinct, same-name athletes, best/ties, official/approval/wind/dates, units, raw records, privacy and revoked consent/role, distance unaffected, reverse');
await db.close();
