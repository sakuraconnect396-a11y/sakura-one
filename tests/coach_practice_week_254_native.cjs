/* Disposable local PG only. Never pass real Supabase credentials. */
const assert=require('node:assert/strict'), fs=require('node:fs'), {Client}=require(process.env.PG_NODE_CLIENT||'pg');
const T='10000000-0000-0000-0000-000000000001', O='10000000-0000-0000-0000-000000000002';
const A='20000000-0000-0000-0000-000000000001', B='20000000-0000-0000-0000-000000000002';
const C='30000000-0000-0000-0000-000000000001', P='30000000-0000-0000-0000-000000000002', X='30000000-0000-0000-0000-000000000003', F='30000000-0000-0000-0000-000000000004';
const S='40000000-0000-0000-0000-000000000001', SP='40000000-0000-0000-0000-000000000002', SX='40000000-0000-0000-0000-000000000003', SF='40000000-0000-0000-0000-000000000004';
const L='50000000-0000-0000-0000-000000000001', R='60000000-0000-0000-0000-000000000001', N='60000000-0000-0000-0000-000000000002', N2='60000000-0000-0000-0000-000000000003';
async function main(){
 const db=new Client({host:'127.0.0.1',port:55442,user:'postgres',database:'postgres'});await db.connect();
 const q=(sql,args)=>db.query(sql,args);
 try{
  await q(`create role authenticated;create role anon;create schema auth;
 create function auth.jwt() returns jsonb language sql stable as $$select coalesce(nullif(current_setting('request.jwt.claims',true),''),'{}')::jsonb$$;
 create function auth.uid() returns uuid language sql stable as $$select (auth.jwt()->>'sub')::uuid$$;
 create table auth.sessions(id uuid primary key,user_id uuid not null,not_after timestamptz);
 create table public.team_members(team_id uuid,user_id uuid,role text,primary key(team_id,user_id));
 create table public.athletes(team_id uuid,id uuid,status text,primary key(team_id,id));
 create table public.athlete_locations(team_id uuid,athlete_id uuid,location_id uuid);
 create table public.team_locations(team_id uuid,id uuid,practice_days smallint,is_active bool);
 create table public.practice_week_090(team_id uuid,athlete_id uuid,course text check(course in ('weekly','free')),days int check(days between 1 and 127),revision uuid,age_band text,primary key(team_id,athlete_id),check(course='free' or (days & (days-1))=0));
 create function public.is_team_coach(tid uuid) returns bool language sql stable security definer set search_path='' as $$select exists(select 1 from public.team_members where team_id=tid and user_id=auth.uid() and role='coach')$$;
 grant usage on schema auth to authenticated,anon; grant execute on function auth.uid(),auth.jwt() to authenticated,anon;
 alter table public.practice_week_090 enable row level security;
 grant select,insert,update on public.practice_week_090 to authenticated;
 create policy family_week on public.practice_week_090 for all to authenticated using(auth.uid()='${F}'::uuid) with check(auth.uid()='${F}'::uuid);
 create table public.athlete_fee_settings(team_id uuid,athlete_id uuid,fee integer);
 insert into public.team_members values ('${T}','${C}','coach'),('${T}','${P}','parent'),('${O}','${X}','coach'),('${T}','${F}','athlete');
 insert into public.athletes values ('${T}','${A}','active'),('${T}','${B}','active');
 insert into public.team_locations values ('${T}','${L}',9,true);
 insert into public.athlete_locations values ('${T}','${A}','${L}'),('${T}','${B}','${L}');
 insert into auth.sessions values ('${S}','${C}',null),('${SP}','${P}',null),('${SX}','${X}',null),('${SF}','${F}',null);
 insert into public.practice_week_090 values ('${T}','${A}','weekly',1,'${R}','elementary');
 insert into public.athlete_fee_settings values ('${T}','${A}',10000);`);
 await q(fs.readFileSync('drafts/coach_practice_week_254_review.sql','utf8'));
 async function scope(user,session,role='authenticated',anonymous=false){await q('reset role');await q("select set_config('request.jwt.claims',$1,false)",[JSON.stringify({sub:user,session_id:session,is_anonymous:anonymous})]);await q('set role '+role);}
 const read=async(ath=A,team=T)=>(await q('select public.get_coach_practice_week_v1($1,$2) v',[team,ath])).rows[0].v;
 const save=async(course='weekly',days=8,expected=R,next=N,ath=A,team=T)=>(await q('select public.save_coach_practice_week_v1($1,$2,$3,$4,$5,$6) v',[team,ath,course,days,expected,next])).rows[0].v;
 const rejects=async(fn,code)=>assert.rejects(fn,e=>e.code===code);
 await scope(C,S);
 assert.deepEqual((await read()).plan,{course:'weekly',days:1,revision:R});
 assert.equal((await q('select * from public.practice_week_090')).rowCount,0);
 await rejects(()=>save('weekly',9),'22023');await rejects(()=>save('free',2),'22023');
 assert.equal((await save()).plan.days,8);
 assert.equal((await save()).plan.revision,N); // same request is idempotent
 await rejects(()=>save('weekly',1,R,N2),'PT409');
 await rejects(()=>save('weekly',1,R,N),'PT409');
 assert.equal((await save('free',9,null,N2,B)).plan.days,9);
 await q('reset role');assert.deepEqual((await q('select course,days,age_band from public.practice_week_090 where athlete_id=$1',[A])).rows[0],{course:'weekly',days:8,age_band:'elementary'});assert.equal((await q('select fee from public.athlete_fee_settings')).rows[0].fee,10000);
 for(const [u,s,role,anonymous] of [[P,SP],[X,SX],[F,SF],[C,SP],[C,S,'authenticated',true],[C,S,'anon']]){
  await scope(u,s,role||'authenticated',anonymous); await rejects(()=>read(),'42501');await rejects(()=>save('weekly',1,N,N2),'42501');
 }
 // Family direct RLS view gets the exact changed canonical row, not a duplicate.
 await scope(F,SF);assert.equal((await q('select days from public.practice_week_090 where athlete_id=$1',[A])).rows[0].days,8);
 await q('reset role');await q("update public.team_members set role='parent' where user_id=$1",[C]);await scope(C,S);await rejects(()=>read(),'42501');await rejects(()=>save('weekly',1,N,N2),'42501');
 await q('reset role');await q("update public.team_members set role='coach' where user_id=$1",[C]);await q("update public.athletes set status='paused' where id=$1",[A]);await scope(C,S);await rejects(()=>read(),'42501');await rejects(()=>save('weekly',1,N,N2),'42501');
 await q('reset role');await q("update public.athletes set status='active' where id=$1",[A]);await q("update auth.sessions set not_after=now()-interval '1 hour' where id=$1",[S]);await scope(C,S);await rejects(()=>read(),'42501');await rejects(()=>save('weekly',1,N,N2),'42501');
 console.log('PASS isolated native PG coach-only read/write, weekly one day, site restriction, revision/idempotence, new row, family canonical read, fee/age preserved, other role/team/anon/expiry/revocation/paused denied');
 }finally{await db.end()}
}
main().catch(e=>{console.error(e);process.exit(1)});
