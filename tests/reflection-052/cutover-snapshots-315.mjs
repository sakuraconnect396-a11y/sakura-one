// Offline rehearsal of column-preserving copy, freeze, catch-up and reverse delta.
// No service, credentials, source rows, real Auth database or external connections.
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {PGlite} from '@electric-sql/pglite';

const fixture=readFileSync(new URL('../fixtures/dual_source_315_columns.tsv',import.meta.url),'utf8');
const all=fixture.trim().split('\n').slice(1).map(line=>{
 const [origin,table,spec]=line.split('\t');
 assert.match(origin,/^(production|beta)$/);
 assert.match(table,/^[a-z_0-9]+$/);
 const cols=spec.split(/,(?=[a-z_])/).map(part=>{
  const [,key,type,required]=part.match(/^([a-z_0-9]+):([a-z0-9 ()\[\],]+)(!?)$/);
  return {key,type,required};
 });
 return {origin,table,cols};
});
assert.equal(new Set(all.map(r=>r.origin+'.'+r.table)).size,94);
assert.equal(all.filter(r=>r.origin==='production').length,31);
const value=(type,n)=>{
 if(/^numeric(\(\d+,\d+\))?$/.test(type)) return n+'.12';
 const literal={
   uuid:"'00000000-0000-4000-8000-"+String(n).padStart(12,'0')+"'",
   text:"'架空"+n+"'", 'text[]':"ARRAY['架空"+n+"','']",
   date:"'2027-01-0"+n+"'",'timestamp with time zone':"'2027-01-0"+n+" 09:01:02.123456+09'",
   'time without time zone':"'09:01:0"+n+"'",boolean:n%2?'true':'false',
   integer:String(n),smallint:String(n),bigint:'900719925474099'+n,
   jsonb:"'{\"sample\":"+n+",\"x\":[null,true]}'"
 }[type];
 assert.ok(literal,type);
 return literal;
};
const db=new PGlite();
const exec=sql=>db.exec(sql);
const name=(stage,r)=>stage+'_'+r.origin+'."'+r.table+'"';
const tuple=(r,n)=>'('+r.cols.map(c=>!c.required&&n===2?'NULL':value(c.type,n)).join(',')+')';
const compare=(left,right)=>all.map(r=>{
 const a=name(left,r),b=name(right,r);
 return `do $$begin
 if exists((table ${a} except all table ${b}) union all (table ${b} except all table ${a}))
 then raise exception 'mismatch ${r.origin}.${r.table}'; end if; end$$;`;
}).join('\n');
const copy=(left,right)=>all.map(r=>`insert into ${name(right,r)} table ${name(left,r)};`).join('\n');
// Reconcile exact row multisets, including duplicate values, without changing old snapshots.
const delta=(left,right)=>all.map(r=>{
 const a=name(left,r),b=name(right,r);
 return `delete from ${b} d where d.ctid in
 (select x.ctid from (select t.ctid,to_jsonb(t) v,row_number() over(partition by to_jsonb(t)) n from ${b} t) x
 left join (select to_jsonb(t) v,count(*) n from ${a} t group by 1) y using(v)
 where x.n>coalesce(y.n,0));
 insert into ${b} (table ${a} except all table ${b});`;
}).join('\n');
try {
 const stages=['source','frozen','target','rollback'];
 for(const stage of stages)await exec('create schema '+stage+'_production;create schema '+stage+'_beta;');
 for(const r of all){
  const src=name('source',r);
  const def=r.cols.map(c=>'"'+c.key+'" '+c.type+(c.required?' not null':'')).join(',');
  await exec(`create table ${src}(${def});
   insert into ${src} values ${tuple(r,1)},${tuple(r,2)},${tuple(r,2)};
   `+stages.slice(1).map(s=>`create table ${name(s,r)}(like ${src} including all);`).join('\n'));
 }
 await exec(copy('source','target')+compare('source','target'));
 for(const r of all){
  const src=name('source',r);
  await exec(`delete from ${src} where ctid=(select ctid from ${src} order by ctid limit 1);
   insert into ${src} values ${tuple(r,r.origin==='production'?3:4)};`);
 }
 await exec(copy('source','frozen')+copy('frozen','rollback'));
 const catchup=delta('frozen','target'), verify=compare('frozen','target');
 await assert.rejects(db.transaction(async tx=>{
  await tx.exec(catchup+'delete from target_beta.training_logs;'+verify);
 }),/mismatch beta.training_logs/);
 await assert.rejects(exec(verify),/mismatch production/);
 await exec('begin;'+catchup+verify+'commit;');
 console.log('PASS 31+63 public column layouts, initial copy, missing rows rejected, freeze catch-up');
 // Simulate a new entry and a removal after the candidate opens.
 for(const r of all){
  const t=name('target',r);
  await exec(`delete from ${t} where ctid=(select ctid from ${t} order by ctid limit 1);
    insert into ${t} values ${tuple(r,5)};`);
 }
 await exec('begin;'+delta('target','rollback')+compare('target','rollback')+
  compare('source','frozen')+'commit;');
 console.log('PASS reverse delta preserves post-switch writes, removals and unchanged frozen snapshots');
}finally{await db.close();}
