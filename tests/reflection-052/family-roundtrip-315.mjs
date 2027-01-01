// Offline, no real identities. Recreate columns and actual P/U/F constraints only.
import {PGlite} from '@electric-sql/pglite'
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const fixture = name => readFileSync(new URL('../fixtures/'+name,import.meta.url),'utf8')
  .trimEnd().split('\n').map(s=>s.split('\t'))
const keys = fixture('315_family_keys.tsv')
assert.equal(keys.length,22)
const tables = ['teams','team_members','athletes','parent_links','monthly_fees','team_invites']
const id = n => "'00000000-0000-4000-8000-"+String(n).padStart(12,'0')+"'"
const values = {team_id:id(1), athlete_id:id(2),parent_user_id:id(3),created_by:id(4),
  confirmed_by:id(4),code:id(5),role:"'parent'",billing_month:"'2027-01-01'",
  payment_status:"'paid'",payment_method:"'cash'",status:"'active'",used_at:'null',used_by:'null',revoked_at:'null'}
const snapshot = async db => (await db.query('select '+['auth.users',...tables].map(t=>
  '(select jsonb_agg(to_jsonb(x) order by to_jsonb(x)) from '+t+' x) as '+t.split('.').pop()).join(','))).rows[0]
const results=[]
for(const origin of ['production','beta']){
  const amount = origin==='beta'?4500:3800
  const db=new PGlite()
  await db.exec('create schema auth; create table auth.users(id uuid primary key); insert into auth.users values ('+id(3)+'),('+id(4)+'),('+id(6)+');')
  for(const table of tables){
    const [,,spec]=fixture('dual_source_315_columns.tsv').find(([s,t])=>s===origin && table===t)
    const columns=spec.split(/,(?=[a-z_])/).map(c=>c.split(':'))
    const fields=columns.map(([k,t])=>k+' '+t.replace('!',' not null'))
    const rules=keys.filter(([t])=>t===table).map(([,rule])=>rule)
    await db.exec('create table '+table+'('+[...fields,...rules].join(',')+')')
    const row=columns.map(([k,type])=>{
      if(k==='id')return id(table==='teams'?1:table==='athletes'?2:7)
      if(k==='user_id')return id(table==='team_members'?3:6)
      if(k==='amount'||k==='base_amount')return amount
      if(k in values)return values[k]
      if(!type.endsWith('!'))return 'null'
      return { 'text!':"'fixture'",'boolean!':'false','bigint!':0,'integer!':0,
        'timestamp with time zone!':"'2027-01-01 00:00:00+00'"}[type]
    })
    assert(!row.includes(undefined))
    await db.exec('insert into '+table+' values ('+row.join(',')+')')
  }
  const original=await snapshot(db)
  const image=await db.dumpDataDir()
  await db.close()
  const restored=new PGlite({loadDataDir:image})
  assert.deepEqual(await snapshot(restored),original)
  // A second existing team makes a single-column team FK insufficient.
  await restored.exec("insert into teams select (jsonb_populate_record(null::teams,to_jsonb(t)||jsonb_build_object('id',"+id(9)+"::uuid))).* from teams t")
  const before=await snapshot(restored)
  for(const table of ['monthly_fees','parent_links','team_invites']){
    await assert.rejects(restored.transaction(async tx=>{
      await tx.exec('update monthly_fees set amount=0; update '+table+' set team_id='+id(9))
    }),{code:'23503'})
    assert.deepEqual(await snapshot(restored),before)
  }
  for(const table of ['monthly_fees','team_invites']){
    await assert.rejects(restored.exec("insert into "+table+" select (jsonb_populate_record(null::"+table+",to_jsonb(t)||jsonb_build_object('id',"+id(8)+"::uuid))).* from "+table+" t"),{code:'23505'})
  }
  await restored.exec('delete from parent_links; update team_invites set revoked_at=now(); update monthly_fees set amount=amount+100')
  const latest=await snapshot(restored)
  assert.equal(latest.parent_links,null)
  assert.ok(latest.team_invites[0].revoked_at)
  assert.equal(latest.monthly_fees[0].amount,amount+100)
  const next=await restored.dumpDataDir()
  await restored.close()
  const recovery=new PGlite({loadDataDir:next})
  assert.deepEqual(await snapshot(recovery),latest)
  results.push((await snapshot(recovery)).monthly_fees[0].amount)
  await recovery.close()
  console.log(origin,'two restores, 3 FK rollbacks, 2 uniqueness refusals, revocation retained PASS')
}
assert.deepEqual(results,[3900,4600])
