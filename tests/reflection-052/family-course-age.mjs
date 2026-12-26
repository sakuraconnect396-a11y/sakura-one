import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {PGlite} from '@electric-sql/pglite';
const db=await PGlite.create();
const uid=(kind,n)=>kind+'0000000-0000-0000-0000-'+String(n).padStart(12,'0');
const [team,other]=[uid(0,1),uid(0,2)];
const [coach,athlete,parent,unlinked,siblingUser,foreignCoach]=[1,2,3,4,5,6].map(n=>uid(1,n));
const [a,b,c]=[1,2,3].map(n=>uid(2,n)),course=uid(3,1),otherCourse=uid(3,2);
const sql=path=>readFileSync(new URL('../../'+path,import.meta.url),'utf8');
const as=(who,fn)=>db.transaction(async tx=>{
 await tx.exec('set local role '+(who?'authenticated':'anon'));
 if(who)await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[who]);
 return fn(tx);
});
const query=(who,q,args=[])=>as(who,tx=>tx.query(q,args).then(r=>r.rows));
const readWeek=who=>query(who,'select team_id,athlete_id,course,days,revision,age_band from public.practice_week_090 order by athlete_id');
try{
 await db.exec(sql('tests/fixtures/legacy_catalog_platform.sql').replace('create extension pgcrypto with schema extensions;',''));
 await db.exec(sql('tests/fixtures/legacy_catalog_schema.sql'));
 for(const [id,name] of [[team,'架空チームA'],[other,'架空チームB']])await db.query('insert into public.teams(id,name) values($1,$2)',[id,name]);
 for(const [tid,user,role] of [[team,coach,'coach'],[team,athlete,'athlete'],[team,parent,'parent'],[team,unlinked,'parent'],[team,siblingUser,'athlete'],[other,foreignCoach,'coach']])
  await db.query('insert into public.team_members(team_id,user_id,role) values($1,$2,$3)',[tid,user,role]);
 for(const [tid,aid,user] of [[team,a,athlete],[team,b,siblingUser],[other,c,null]])
  await db.query("insert into public.athletes(team_id,id,user_id,name,status) values($1,$2,$3,'架空の選手','active')",[tid,aid,user]);
 await db.query('insert into public.parent_links(team_id,athlete_id,parent_user_id) values($1,$2,$3),($1,$4,$3)',[team,a,parent,b]);
 await db.query("insert into public.fee_courses(team_id,id,name,monthly_fee) values($1,$2,'架空コース',10000),($3,$4,'別チームコース',16000)",[team,course,other,otherCourse]);
 await db.query("insert into public.athlete_fee_settings(team_id,athlete_id,course_id,payment_method) values($1,$2,$3,'bank'),($1,$4,$3,'cash')",[team,a,course,b]);
 await db.query("insert into public.monthly_fees(team_id,athlete_id,billing_month,course_name,base_amount,payment_method) values($1,$2,'2026-12-01','架空コース',10000,'bank'),($1,$3,'2026-12-01','架空コース',10000,'cash')",[team,a,b]);
 await db.exec(sql('drafts/weekly_attendance_090.sql'));
 await query(athlete,"insert into public.practice_week_090(team_id,athlete_id,course,days) values($1,$2,'weekly',4)",[team,a]);
 const prior=(await db.query('select * from public.monthly_fees order by athlete_id')).rows;
 const priorSettings=(await db.query('select * from public.athlete_fee_settings order by athlete_id')).rows;
 const readiness=async()=> (await db.query(sql('scripts/check_beta_family_course_age_v1.sql'))).rows;
 assert.deepEqual((await readiness()).map(x=>x.result),['missing','missing']);
 await db.exec(sql('drafts/family_course_age_v1.sql'));
 assert.deepEqual((await readiness()).map(x=>x.result),['ok','ok']);
 const sentinel=Error('discard preflight fixture');
 await assert.rejects(db.transaction(async tx=>{
  await tx.exec('grant execute on function public.get_family_course_preference_for_coach_v1(uuid,uuid) to anon');
  assert.equal((await tx.query(sql('scripts/check_beta_family_course_age_v1.sql'))).rows[1].result,'anonymous_execute');
  throw sentinel;
 }),e=>e===sentinel);
 const [old]=await readWeek(athlete);
 assert.equal(old.age_band,null);
 assert.equal(old.course,'weekly');assert.equal(old.days,4);
 const revised=uid(4,1);
 const update=await query(parent,"update public.practice_week_090 set course='free',days=36,age_band='elementary',revision=$1 where team_id=$2 and athlete_id=$3 and revision=$4 returning course,days,age_band",[revised,team,a,old.revision]);
 assert.deepEqual(update,[{course:'free',days:36,age_band:'elementary'}]);
 assert.equal((await readWeek(athlete))[0].age_band,'elementary');
 assert.equal((await readWeek(athlete))[0].course,'free');
 const changed=uid(4,2);
 assert.equal((await query(athlete,"update public.practice_week_090 set course='weekly',days=4,age_band='secondary_plus',revision=$1 where team_id=$2 and athlete_id=$3 and revision=$4 returning course",[changed,team,a,revised])).length,1);
 assert.equal((await readWeek(parent))[0].age_band,'secondary_plus');
 assert.equal((await readWeek(parent))[0].course,'weekly');
 assert.deepEqual(await query(parent,"update public.practice_week_090 set age_band='elementary' where team_id=$1 and athlete_id=$2 and revision=$3 returning age_band",[team,a,revised]),[]);
 await query(parent,"insert into public.practice_week_090(team_id,athlete_id,course,days,age_band) values($1,$2,'free',36,'elementary')",[team,b]);
 assert.equal((await readWeek(parent)).length,2);
 assert.equal((await readWeek(athlete)).length,1);
 assert.equal((await readWeek(siblingUser))[0].athlete_id,b);
 assert.deepEqual(await query(athlete,"update public.practice_week_090 set age_band='secondary_plus' where athlete_id=$1 returning age_band",[b]),[]);
 assert.deepEqual(await readWeek(unlinked),[]);
 assert.deepEqual(await readWeek(foreignCoach),[]);
 await assert.rejects(readWeek(null),e=>e.code==='42501');
 await assert.rejects(query(athlete,"update public.practice_week_090 set age_band='invalid' where athlete_id=$1",[a]),e=>e.code==='23514');
 // Coach can see only the selected preference for an active athlete in their own team.
 const coachRead=(who,tid,aid)=>query(who,'select public.get_family_course_preference_for_coach_v1($1,$2) value',[tid,aid]).then(rows=>rows[0].value);
 assert.deepEqual(await coachRead(coach,team,a),{course:'weekly',age_band:'secondary_plus'});
 assert.deepEqual(await coachRead(coach,team,b),{course:'free',age_band:'elementary'});
 assert.equal(await coachRead(coach,team,c),null);
 for(const who of [athlete,parent,unlinked,foreignCoach,null])await assert.rejects(coachRead(who,team,a),e=>e.code==='42501');
 // A client using the pre-upgrade field list cannot clear the new age choice.
 await query(athlete,"update public.practice_week_090 set days=8,revision=$1 where athlete_id=$2",[uid(4,3),a]);
 assert.equal((await readWeek(parent))[0].age_band,'secondary_plus');
 // Check exact identities, including the second team, before and after unlink.
 const visible=async who=>(await query(who,'select id from public.athletes order by id')).map(row=>row.id);
 for(const [who,ids] of [[coach,[a,b]],[athlete,[a]],[siblingUser,[b]],[parent,[a,b]],[unlinked,[]],[foreignCoach,[c]]])
  assert.deepEqual(await visible(who),ids);
 for(const table of ['athletes','monthly_fees','athlete_fee_settings','fee_courses']){
  try{assert.deepEqual(await query(null,'select * from public.'+table),[]);}
  catch(error){if(error.code!=='42501')throw error;}
 }
 assert.equal((await query(coach,'select amount from public.monthly_fees')).length,2);
 // Monetary visibility is enforced by the SQL policies, not by hiding elements.
 for(const who of [athlete,siblingUser,unlinked,foreignCoach]){
  assert.deepEqual(await query(who,'select amount from public.monthly_fees where team_id=$1',[team]),[]);
  assert.deepEqual(await query(who,'select monthly_fee from public.fee_courses where team_id=$1',[team]),[]);
  assert.deepEqual(await query(who,'select discount_amount from public.athlete_fee_settings where team_id=$1',[team]),[]);
 }
 assert.deepEqual(await query(parent,'select amount from public.monthly_fees where team_id=$1 order by athlete_id',[team]),[{amount:10000},{amount:10000}]);
 assert.equal((await query(coach,'select monthly_fee from public.fee_courses where team_id=$1',[team]))[0].monthly_fee,10000);
 await db.query('delete from public.parent_links where team_id=$1 and athlete_id=$2 and parent_user_id=$3',[team,a,parent]);
 assert.deepEqual(await visible(parent),[b]);
 assert.deepEqual((await readWeek(parent)).map(r=>r.athlete_id),[b]);
 assert.deepEqual(await query(parent,"update public.practice_week_090 set age_band='elementary' where athlete_id=$1 returning age_band",[a]),[]);
 assert.deepEqual(await query(parent,'select amount from public.monthly_fees where athlete_id=$1',[a]),[]);
 await db.query('delete from public.parent_links where team_id=$1 and parent_user_id=$2',[team,parent]);
 assert.deepEqual(await readWeek(parent),[]);
 assert.deepEqual(await query(parent,'select monthly_fee from public.fee_courses where team_id=$1',[team]),[]);
 await db.query('delete from public.team_members where team_id=$1 and user_id=$2',[team,coach]);
 assert.deepEqual(await visible(coach),[]);
 assert.deepEqual(await query(coach,'select amount from public.monthly_fees'),[]);
 await assert.rejects(coachRead(coach,team,a),e=>e.code==='42501');
 assert.deepEqual((await db.query('select * from public.monthly_fees order by athlete_id')).rows,prior);
 assert.deepEqual((await db.query('select * from public.athlete_fee_settings order by athlete_id')).rows,priorSettings);
 console.log('PASS: shared family course and age updates, stale revisions, separate siblings, revocation, athlete monetary isolation, existing fee preservation');
}finally{await db.close();}
