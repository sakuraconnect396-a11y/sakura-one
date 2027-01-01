// Fictional, pre-existing login and billing rows through the complete archived migration sequence.
import {PGlite} from '@electric-sql/pglite';
import {pgcrypto} from '@electric-sql/pglite/contrib/pgcrypto';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {applyOverlay} from './catalog-overlay-315.mjs';
const read=p=>readFileSync(new URL('../../'+p,import.meta.url),'utf8');
const db=new PGlite({extensions:{pgcrypto}});
const rows=async sql=>(await db.query(sql)).rows;
const uid=n=>'10000000-0000-0000-0000-00000000000'+n;
const asUser=(n,sql)=>db.transaction(async tx=>{
  await tx.exec(n?'set local role authenticated':'set local role anon');
  if(n) await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[uid(n)]);
  return (await tx.query(sql)).rows;
});
let step=0;
try{
  const sql=JSON.parse(readFileSync(0,'utf8'));
  for(;step<3;step++)await db.exec(sql[step]);
  await db.exec(read('tests/recovery_existing_rows.sql'));
  await db.exec(`insert into team_members(team_id,user_id,role) select team_id,'${uid(4)}','parent' from athletes;
   insert into monthly_fees(team_id,athlete_id,billing_month,course_name,base_amount,discount_amount,payment_method,payment_status,paid_at)
    select team_id,id,'2026-12-01','fixture',5000,500,'cash','paid',now() from athletes`);
  const snapshots=[];
  for(const {schema,t} of await rows(`select table_schema as schema,table_name as t from information_schema.tables
    where table_schema in ('auth','public') and table_type='BASE TABLE'`)){
    const columns=(await rows(`select column_name as n from information_schema.columns where table_schema='${schema}' and table_name='${t}' order by ordinal_position`)).map(c=>'"'+c.n+'"').join(',');
    const q='select to_jsonb(x) as v from (select '+columns+' from '+schema+'."'+t+'") x order by 1';
    snapshots.push([t,q,await rows(q)]);
  }
  for(;step<sql.length;step++)await db.exec(sql[step]);
  await applyOverlay(db,read);
  for(const [t,q,before] of snapshots)assert.deepEqual(await rows(q),before,t);
  const diary='select detail from training_logs';
  const fee='select amount,payment_status from monthly_fees';
  const health=`select read_health_040('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',
     '2026-12-08','2026-12-08',array['legacy_weight']) as items`;
  for(const n of [1,2,3,4,5]){
    assert.equal((await asUser(n,diary)).length,n<=2?1:0,'diary '+n);
    assert.deepEqual(await asUser(n,fee),[1,3].includes(n)?[{amount:4500,payment_status:'paid'}]:[],'fee '+n);
    await assert.rejects(asUser(n,'select weight_kg from training_logs'),e=>e.code==='42501');
    const [result]=await asUser(n,health);
    if(n===2)assert.equal(result.items[0].numeric_value,42);
    else assert.deepEqual(result.items,[]);
  }
  await assert.rejects(asUser(0,health),e=>e.code==='42501');
  await db.exec('insert into diary_parent_grants(team_id,athlete_id,owner_id) select team_id,id,user_id from athletes');
  assert.equal((await asUser(3,diary)).length,1);
  assert.deepEqual(await asUser(4,diary),[]);
  await db.exec('delete from parent_links');
  assert.deepEqual(await asUser(3,diary),[]);
  assert.deepEqual(await asUser(3,fee),[]);
  console.log('PASS archived cutover',step,'stages',snapshots.length,'original tables; consent, health, billing and revoked links');
}catch(e){console.error(step,e.code,e.message.slice(0,150),e.where?.slice(0,105));process.exitCode=1;}
finally{await db.close();}
