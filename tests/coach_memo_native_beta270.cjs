/* Disposable PG17 only. Fixture schema and data, no live URL or credentials. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const root=path.join(__dirname,'..');
const config={host:'127.0.0.1',port:55441,user:'postgres',database:'postgres'};
const id=n=>'00000000-0000-4000-8000-'+String(n).padStart(12,'0');
const t=id(1),t2=id(2),a=id(21),b=id(22),c=id(31),otherCoach=id(32),ath=id(41),otherAth=id(42),parent=id(51),unlinked=id(52),otherParent=id(53),outsider=id(61);
const session=u=>id(100+Number(u.slice(-2)));
const day=n=>new Date(Date.now()+n*86400000).toISOString().slice(0,10);const day1=day(30),day2=day(31),from=day(29)+'T00:00:00+09:00',to=day(61)+'T00:00:00+09:00';
const opts=[{start:day1+'T18:00:00+09:00',end:day1+'T19:00:00+09:00'},{start:day2+'T18:00:00+09:00',end:day2+'T19:00:00+09:00'}];
const fixture=`
create role anon;create role authenticated;
create schema auth;create schema private;
grant usage on schema auth,public,private to anon,authenticated;
create function auth.uid() returns uuid language sql stable as $$select nullif(current_setting('request.jwt.claim.sub',true),'')::uuid$$;
create function auth.jwt() returns jsonb language sql stable as $$select jsonb_build_object('session_id',nullif(current_setting('request.jwt.claim.session_id',true),''),'is_anonymous',coalesce(nullif(current_setting('request.jwt.claim.is_anonymous',true),''),'false'))$$;
create table auth.sessions(id uuid primary key,user_id uuid not null,not_after timestamptz);
create table public.teams(id uuid primary key);
create table public.athletes(id uuid primary key,team_id uuid not null references teams(id),user_id uuid,name text not null,status text not null,unique(team_id,id));
create table public.team_members(team_id uuid,user_id uuid,role text,primary key(team_id,user_id,role));
create table public.parent_links(team_id uuid,athlete_id uuid,parent_user_id uuid,primary key(team_id,athlete_id,parent_user_id));
insert into teams values ('${t}'),('${t2}');
insert into athletes values ('${a}','${t}','${ath}','架空A','active'),('${b}','${t}','${otherAth}','架空B','active');
insert into team_members values ('${t}','${c}','coach'),('${t}','${otherCoach}','coach'),('${t}','${ath}','athlete'),('${t}','${otherAth}','athlete'),('${t}','${parent}','parent'),('${t}','${unlinked}','parent'),('${t}','${otherParent}','parent'),('${t2}','${outsider}','coach');
insert into parent_links values ('${t}','${a}','${parent}'),('${t}','${b}','${otherParent}');
insert into auth.sessions(id,user_id) values ${[c,otherCoach,ath,otherAth,parent,unlinked,otherParent,outsider].map(u=>"('"+session(u)+"','"+u+"')").join(',')};
`;
if(require.main!==module){module.exports=fixture;return}
const {Client}=require(process.env.PG_NODE_CLIENT||"pg");
async function connect(){const p=new Client(config);await p.connect();return p}
async function as(u,fn,role='authenticated',sid=session(u),anonymous=false){const p=await connect();try{await p.query('begin');await p.query('set local role '+role);await p.query("select set_config('request.jwt.claim.sub',$1,true),set_config('request.jwt.claim.session_id',$2,true),set_config('request.jwt.claim.is_anonymous',$3,true)",[u,sid,String(anonymous)]);const v=await fn(p);await p.query('commit');return v}catch(e){await p.query('rollback');throw e}finally{await p.end()}}
const read=(u,team=t,child=null)=>as(u,async p=>(await p.query('select public.coach_lesson_bookings_read_v2($1,$2,$3,$4) as v',[team,child,from,to])).rows[0].v);
const write=(u,rid,action,{revision=null,athlete=null,options=null,location=null,detail=null,choice=null,title='個人 架空A',team=t}={})=>as(u,async p=>(await p.query('select public.coach_lesson_booking_write_v2($1,$2,$3,$4,$5,$6,$7,$8,$9,$10) as v',[team,rid,action,revision,athlete,options?JSON.stringify(options):null,location,detail,choice,title])).rows[0].v);
const denied=(f,code)=>assert.rejects(f,e=>e.code===code);
(async()=>{
 const p=await connect();
 try{
 assert.equal((await p.query("select to_regclass('public.teams') is null as empty")).rows[0].empty,true,'Only run on new isolated empty cluster');
 await p.query(fixture);
 await p.query(fs.readFileSync(path.join(root,'drafts/coach_lesson_memos_270_review.sql'),'utf8'));
 const r1=id(71),r2=id(72),r3=id(73);
 const data={athlete:a,options:[opts[0]],location:'架空競技場',detail:'非公開'};
 const create=(u,rid,fields=data)=>write(u,rid,'create_confirmed',fields);
 const one=u=>as(u,async x=>(await x.query('select public.coach_lesson_booking_read_one_v2($1,$2) as v',[t,r1])).rows[0].v);
 assert.equal((await create(c,r1)).revision,1);
 assert.equal((await create(c,r1)).revision,1);
 assert.equal((await one(c)).detail,data.detail);
 assert.equal((await one(c)).title,'個人 架空A');
 await denied(()=>create(c,r1,{...data,title:'別の予定名'}),'40001');
 await denied(()=>create(c,r2,{...data,title:' '}),'22023');
 await denied(()=>create(c,r2,{...data,title:null}),'22023');
 await denied(()=>create(c,r2,{...data,title:'A'.repeat(81)}),'22023');
 await denied(()=>create(c,r2,{...data,title:'改行\n禁止'}),'22023');
 assert.equal((await read(c)).length,1);
 for(const u of [ath,parent,otherParent,otherAth,outsider,unlinked]){
  await denied(()=>read(u),'42501');
  await denied(()=>one(u),'42501');
  await denied(()=>create(u,r2),'42501');
  await denied(()=>write(u,r1,'cancel',{revision:1}),'42501');
  await denied(()=>as(u,x=>x.query('select * from private.coach_lesson_bookings_v2')),'42501');
 }
 await denied(()=>as(c,x=>x.query('select * from private.coach_lesson_bookings_v2')),'42501');
 const readOneSql=x=>x.query('select public.coach_lesson_booking_read_one_v2($1,$2) as v',[t,r1]);
 await denied(()=>as(c,readOneSql,'anon'),'42501');
 await denied(()=>as(c,readOneSql,'authenticated',id(9999)),'42501');
 await denied(()=>as(c,readOneSql,'authenticated',session(c),true),'42501');
 await p.query('update auth.sessions set not_after=now()-interval \'1 minute\' where user_id=$1',[c]);
 await denied(()=>one(c),'42501');
 await denied(()=>create(c,r2),'42501');
 await p.query('update auth.sessions set not_after=null where user_id=$1',[c]);
 await denied(()=>read(c,t2),'42501');
 assert.deepEqual(await read(otherCoach),[]);
 assert.equal(await one(otherCoach),null);
 await denied(()=>write(otherCoach,r1,'cancel',{revision:1}),'42501');
 await denied(()=>create(otherCoach,r2),'23P01');
 await denied(()=>create(c,r2,{...data,athlete:b}),'23P01');
 await denied(()=>write(c,r1,'replace_confirmed',{...data,athlete:id(999),revision:1}),'42501');
 await write(c,r1,'replace_confirmed',{...data,athlete:b,title:'大会準備メモ',options:[opts[1]],revision:1});
 assert.equal((await one(c)).title,'大会準備メモ');
 assert.equal((await one(c)).athlete_id,b);
 assert.equal(Date.parse((await one(c)).starts_at),Date.parse(opts[1].start));
 await denied(()=>write(c,r1,'cancel',{revision:1}),'40001');
 assert.equal((await write(c,r1,'cancel',{revision:2})).state,'cancelled');
 const free=id(74),freeTime={start:day(32)+'T17:30:00+09:00',end:day(32)+'T18:00:00+09:00'};
 const freeRow=await create(c,free,{athlete:null,options:[freeTime],title:'個人けいた（架空）',detail:'自由入力'});
 assert.equal(freeRow.title,'個人けいた（架空）');assert.equal(freeRow.athlete_id,null);assert.equal(freeRow.athlete_name,null);
 const edge=await create(c,id(75),{athlete:null,options:[{start:day(33)+'T17:30:00+09:00',end:day(33)+'T18:00:00+09:00'}],title:'記'.repeat(80)});assert.equal(Array.from(edge.title).length,80);
 assert.equal((await read(c)).find(x=>x.id===free).title,freeRow.title);assert(!((await read(c,t,a)).some(x=>x.id===free)));assert(!((await read(otherCoach)).some(x=>x.id===free)));
 await denied(()=>write(otherCoach,free,'cancel',{revision:1}),'42501');
 const result=await Promise.allSettled([create(c,r2),create(c,r3)]);
 assert.equal(result.filter(q=>q.status==='fulfilled').length,1);
 assert.equal(result.find(q=>q.status==='rejected').reason.code,'23P01');
 await p.query('delete from auth.sessions where user_id=$1',[c]);
 await denied(()=>one(c),'42501');
 await p.query('insert into auth.sessions(id,user_id) values($1,$2)',[session(c),c]);
 await p.query("update public.team_members set role='parent' where user_id=$1",[c]);
 await denied(()=>one(c),'42501');
 await denied(()=>read(c),'42501');
 console.log('PASS free titles, optional linked roster, coach-only CRUD, direct table and anon grant denial, invalid/anonymous/expired/deleted session, linked family and other coach denial, cross-team and role revocation, concurrent overlap, stale revision and replay');
 }finally{await p.end()}
})().catch(e=>{console.error(e);process.exitCode=1});
