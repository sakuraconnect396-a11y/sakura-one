// Synthetic rows with the two observed primary-key layouts. No connections or real data.
import {PGlite} from '@electric-sql/pglite';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const read=file=>readFileSync(new URL('../fixtures/'+file,import.meta.url),'utf8');
const keys=read('315_primary_keys.tsv').trim().split('\n').slice(1).map(r=>r.split('\t'));
const q=name=>{assert.match(name,/^[a-z_][a-z_0-9]*$/);return '"'+name+'"';};
for(const src of ['production','beta']){
  const db=new PGlite();
  try{
    const entries=keys.filter(([o])=>o===src);
    await db.exec("begin;set local sakura.fixture315='"+src+"';"+read('315_preserve_rows.sql'));
    for(const ns of new Set(entries.map(e=>e[1])))if(ns!=='public')await db.exec('create schema '+q(ns));
    for(const [origin,ns,t,pk] of entries){
      const cols=pk.split(',').map(q);
      const name=q(ns)+'.'+q(t);
      await db.query('insert into expected315 values($1,$2,$3,$4)',[origin,ns,t,pk]);
      await db.exec('create table '+name+'('+cols.map(c=>c+' int').join(',')+',payload315 text,primary key('+cols.join(',')+'));'+
        'insert into '+name+' values ('+cols.map(()=>1).join(',')+",'"+src+"'),("+cols.map((_,i)=>i===cols.length-1?2:1).join(',')+',null)');
    }
    const check="select pg_temp.preserve315('"+src+"',false)";
    await db.exec("select pg_temp.preserve315('"+src+"',true);alter table public.athletes add column fixture_new text;"+check);
    const cases=[
      ['update auth.users set payload315=null','record drift users'],
      ['delete from auth.identities where id=1','record drift identities'],
      ['update public.parent_links set parent_user_id=9 where parent_user_id=1','record drift parent_links'],
      ['update public.monthly_fees set payload315=coalesce(payload315,\'new\')','record drift monthly_fees'],
      ['delete from storage.objects','record drift objects'],
      ['alter table public.training_logs drop column payload315','column drift training_logs'],
      ['alter table public.athletes drop constraint athletes_pkey','key mismatch athletes'],
      ['insert into auth.users values(3,null)','record drift users'],
      ['select pg_temp.preserve315(\''+(src==='beta'?'production':'beta')+'\',false)','fixture or source mismatch']
    ];
    if(src==='beta')cases.push(['delete from private.historical_record_consents_v1','record drift historical_record_consents_v1'],
      ['delete from sakura_sibling_fee_v1.issuance_receipts','record drift issuance_receipts']);
    for(const [change,reason] of cases){
      await db.exec('savepoint trial;'+change.split('select pg_temp')[0]);
      await assert.rejects(db.exec(change.startsWith('select')?change:check),e=>e.message===reason);
      await db.exec('rollback to trial; release trial');
    }
    await db.exec(check+';rollback');
    console.log('PASS',src,entries.length,'tables',cases.length,'refusals');
  }catch(e){console.error(e.code,e.message.slice(0,180),e.where?.slice(0,110));process.exitCode=1;}
  finally{await db.close();}
}
