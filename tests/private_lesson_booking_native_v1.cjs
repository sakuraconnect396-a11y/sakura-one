/* Disposable PG17 only. Fixture schema and data, no live URL or credentials. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {Client}=require(process.env.PG_NODE_CLIENT||'pg');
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
create function auth.jwt() returns jsonb language sql stable as $$select jsonb_build_object('session_id',nullif(current_setting('request.jwt.claim.session_id',true),''))$$;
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
async function connect(){const p=new Client(config);await p.connect();return p}
async function as(u,fn,role='authenticated',sid=session(u)){const p=await connect();try{await p.query('begin');await p.query('set local role '+role);await p.query("select set_config('request.jwt.claim.sub',$1,true),set_config('request.jwt.claim.session_id',$2,true)",[u,sid]);const v=await fn(p);await p.query('commit');return v}catch(e){await p.query('rollback');throw e}finally{await p.end()}}
const read=(u,team=t,child=null)=>as(u,async p=>(await p.query('select public.lesson_bookings_read_v1($1,$2,$3,$4) as v',[team,child,from,to])).rows[0].v);
const write=(u,rid,action,{revision=null,athlete=null,options=null,location=null,detail=null,choice=null,team=t}={})=>as(u,async p=>(await p.query('select public.lesson_booking_write_v1($1,$2,$3,$4,$5,$6,$7,$8,$9) as v',[team,rid,action,revision,athlete,options?JSON.stringify(options):null,location,detail,choice])).rows[0].v);
const denied=(f,code)=>assert.rejects(f,e=>e.code===code);
(async()=>{
 const p=await connect();
 try{
 assert.equal((await p.query("select to_regclass('public.teams') is null as empty")).rows[0].empty,true,'Only run on new isolated empty cluster');
 await p.query(fixture);
 await p.query(fs.readFileSync(path.join(root,'drafts/private_lesson_booking_v1_review.sql'),'utf8'));
 const r1=id(71),r2=id(72),r3=id(73);
 let r=await write(c,r1,'create',{athlete:a,options:opts,location:'架空競技場',detail:'個人レッスン'});
 assert.equal(r.state,'open');assert.equal(r.revision,1);assert.equal(r.role,'coach');
 assert.equal((await write(c,r1,'create',{athlete:a,options:opts,location:'架空競技場',detail:'個人レッスン'})).revision,1);
 assert.equal((await read(ath))[0].role,'athlete');assert.equal((await read(parent))[0].role,'parent');
 for(const u of [otherAth,otherParent,unlinked,otherCoach])assert.deepEqual(await read(u),[]);
 await denied(()=>read(outsider),'42501');assert.equal(await as(otherParent,async x=>(await x.query('select public.lesson_booking_read_one_v1($1,$2) v',[t,r1])).rows[0].v),null);assert.equal((await as(parent,async x=>(await x.query('select public.lesson_booking_read_one_v1($1,$2) v',[t,r1])).rows[0].v)).id,r1);
 await denied(()=>as(ath,x=>x.query('select * from private.lesson_bookings_v1')),'42501');
 await denied(()=>as(ath,x=>x.query("select public.lesson_bookings_read_v1($1,null,'2027-04-01','2027-05-01')",[t]),'anon'),'42501');
 await denied(()=>as(ath,x=>x.query("select public.lesson_bookings_read_v1($1,null,'2027-04-01','2027-05-01')",[t]),'authenticated',id(9999)),'42501');
 await denied(()=>write(otherParent,r1,'request',{revision:1,choice:1}),'42501');await denied(()=>write(ath,r1,'confirm',{revision:1,choice:1}),'42501');
 r=await write(parent,r1,'request',{revision:1,choice:1});assert.equal(r.state,'requested');assert.equal(r.starts_at,null);
 await denied(()=>write(ath,r1,'request',{revision:1,choice:2}),'40001');
 // same coach overlaps a second athlete; confirmed transactions race.
 await write(c,r2,'create',{athlete:b,options:opts});await write(otherAth,r2,'request',{revision:1,choice:1});
 const results=await Promise.allSettled([write(c,r1,'confirm',{revision:2,choice:1}),write(c,r2,'confirm',{revision:2,choice:1})]);
 const success=results.filter(x=>x.status==='fulfilled'),fail=results.filter(x=>x.status==='rejected');
 assert.equal(success.length,1);assert.equal(fail.length,1);assert.equal(fail[0].reason.code,'23P01');assert.equal(success[0].value.state,'confirmed');
 assert.equal((await read(c)).filter(x=>x.state==='confirmed').length,1);
 const winning=success[0].value;
 const sameAthlete=winning.athlete_id;
 await denied(()=>write(otherCoach,r3,'create_confirmed',{athlete:sameAthlete,options:[opts[0]]}),'23P01');
 const adjacent=[{start:day1+'T19:00:00+09:00',end:day1+'T20:00:00+09:00'}];
 assert.equal((await write(c,r3,'create_confirmed',{athlete:a,options:adjacent})).state,'confirmed');
 await write(c,r3,'cancel',{revision:1});assert.equal((await read(c)).find(x=>x.id===r3).state,'cancelled');
 // A pending booking is not limited to the visible month, even after expiry.
 const future=id(78),soon=day(130),later=day(180);
 const futureOpts=[soon,later].map(d=>({start:d+'T14:30:00+09:00',end:d+'T15:30:00+09:00'}));
 const sees=async u=>(await read(u)).some(x=>x.id===future);
 await write(c,future,'create',{athlete:a,options:futureOpts});
 for(const user of [c,ath,parent])assert(await sees(user));
 for(const user of [otherCoach,otherParent,unlinked,otherAth])assert(!await sees(user));
 assert(!(await read(c,t,b)).some(x=>x.id===future));
 await write(ath,future,'request',{revision:1,choice:1});
 assert(await sees(c));
 const past=[{start:day(-3)+'T10:00:00+09:00',end:day(-3)+'T11:00:00+09:00'}];
 await p.query('update private.lesson_bookings_v1 set options=$1 where id=$2',[JSON.stringify(past),future]);
 await denied(()=>write(parent,future,'request',{revision:2,choice:1}),'22023');
 await denied(()=>write(c,future,'confirm',{revision:2,choice:1}),'22023');
 await denied(()=>write(c,future,'offer',{revision:2,options:past}),'22023');
 assert(await sees(c));
 const renewed=await write(c,future,'offer',{revision:2,options:futureOpts});
 assert.equal(renewed.state,'open');assert.equal(renewed.choice,null);
 await write(parent,future,'request',{revision:3,choice:2});
 await write(c,future,'confirm',{revision:4,choice:2});
 assert(!await sees(c));
 const matches=async d=>as(parent,async x=>(await x.query('select public.lesson_bookings_read_v1($1,$2,$3,$4) v',
  [t,a,d+'T00:00:00+09:00',d+'T23:59:59+09:00'])).rows[0].v.some(row=>row.id===future));
 assert(!await matches(soon));assert(await matches(later));
 await write(c,future,'replace_confirmed',{revision:5,options:[futureOpts[0]]});
 assert(await matches(soon));assert(!await matches(later));
 await write(c,future,'cancel',{revision:6});
 console.log('PASS all-month scoped inbox, expiry, reoffer, chosen day only, change and cancel');
 // revoke a pending requester before coach confirmation.
 const r4=id(74);await write(c,r4,'create',{athlete:a,options:[opts[1]]});await write(parent,r4,'request',{revision:1,choice:1});
 // revoke parent role but leave link, then restore role and unlink.
 await p.query("delete from team_members where team_id=$1 and user_id=$2 and role='parent'",[t,parent]);
 await p.query("insert into team_members values ($1,$2,'athlete')",[t,parent]);
 assert.deepEqual(await read(parent),[]);
 await denied(()=>write(parent,r1,'request',{revision:2,choice:2}),'42501');await denied(()=>write(c,r4,'confirm',{revision:2,choice:1}),'40001');
 await p.query("delete from parent_links where team_id=$1 and athlete_id=$2 and parent_user_id=$3",[t,a,parent]);
 await p.query("insert into team_members values ($1,$2,'parent')",[t,parent]);
 assert.deepEqual(await read(parent),[]);
 await p.query("update athletes set status='paused' where id=$1",[a]);assert.deepEqual(await read(ath),[]);
 const pausedRow=(await read(c)).find(x=>x.id===r1);assert(pausedRow);assert.equal((await write(c,r1,'cancel',{revision:pausedRow.revision})).state,'cancelled');
 await p.query("delete from auth.sessions where user_id=$1",[c]);await denied(()=>read(c),'42501');
 console.log('PASS isolated PG17: role/session/link/paused checks, direct access denied, stale revision, idempotence, concurrent coach overlap, other-coach same-athlete overlap, adjacent slot, cancel.');
 }finally{await p.end()}
})().catch(e=>{console.error(e);process.exitCode=1});
