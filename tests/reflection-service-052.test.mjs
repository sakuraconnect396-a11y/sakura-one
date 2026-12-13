import test from 'node:test';
import assert from 'node:assert/strict';
import {createReflectionService} from '../reflection-service-052.mjs';
const template={period:'monthly',enabled:true,fields:[{id:'reflection',label:'振り返り',type:'text',mode:'required'}]};
const now='2026-12-13T00:00:00Z';
function fixture(){
 const records=new Map();
 const service=createReflectionService({
  async load(key){return records.get(key)??null},
  async save(key,record,{expectedRevision}){
   const current=records.get(key);
   if((current?.revision??null)!==expectedRevision)throw new Error('revision conflict');
   const next={...record,revision:(current?.revision??0)+1};
   records.set(key,next);return next;
  },
  async list(){return [...records.values()]}
 });
 return {service,records};
}
test('draft then submission persists with revision',async()=>{
 const {service}=fixture();
 await service.save({target:'a',template,answers:{},now});
 const r=await service.save({target:'a',template,answers:{reflection:'練習'},now,submit:true});
 assert.equal(r.record.revision,2);assert.equal(r.record.status,'submitted');
 assert.equal((await service.history({})).length,1);
});
test('invalid submission never writes',async()=>{
 const {service,records}=fixture();
 assert.equal((await service.save({target:'a',template,answers:{},now,submit:true})).ok,false);
 assert.equal(records.size,0);
});
test('concurrent initial writes conflict',async()=>{
 const {service}=fixture();
 const args={target:'a',template,answers:{},now};
 const results=await Promise.allSettled([service.save(args),service.save(args)]);
 assert.equal(results.filter(r=>r.status==='fulfilled').length,1);
 assert.equal(results.filter(r=>r.status==='rejected').length,1);
});