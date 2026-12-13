import {saveReflection,reflectionHistory} from './reflection-record-052.mjs';
// Adapter must enforce server-side authorization, validation and atomic revision checks.
// No production database adapter is configured here.
export function createReflectionService(adapter){
 if(!adapter || !['load','save','list'].every(k=>typeof adapter[k]==='function'))throw new Error('Invalid persistence adapter');
 return {
 async save({target,template,answers,submit=false,now}){
  const previous=await adapter.load(target);
  const result=saveReflection({previous,template,answers,submit,now});
  if(!result.ok)return result;
  const record=await adapter.save(target,result.record,{expectedRevision:previous?.revision??null});
  return {ok:true,record};
 },
 async history(scope){return reflectionHistory(await adapter.list(scope));}
 };
}
