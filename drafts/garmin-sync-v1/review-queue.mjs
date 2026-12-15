import {activeGarminScope, makeDiaryCandidate} from './candidate.mjs';

// Process-local prototype. Each call needs current trusted server-side actor
// and link records, never copies supplied by a browser. The real writer must
// atomically recheck authorization, check similar diary rows, and enforce
// a unique idempotency key.
export function createReviewQueue({writeDiary,dismissalStore}){
  if(typeof writeDiary!=='function')throw new TypeError('Diary writer is required');
  const items=new Map();
  function receive(actor,link,activity,nowMs){
    const candidate=makeDiaryCandidate(actor,link,activity,nowMs);
    if(!candidate||items.has(candidate.candidateId))return false;
    const scope=activeGarminScope(actor,link);
    if(dismissalStore?.has(scope,candidate.candidateId))return false;
    items.set(candidate.candidateId,{candidate,scope,state:'pending'});
    return true;
  }
  function list(actor,link){
    const scope=activeGarminScope(actor,link);
    if(!scope)return [];
    return [...items.values()].filter(item=>item.scope===scope&&item.state!=='saved'&&item.state!=='dismissed'
      &&!dismissalStore?.has(scope,item.candidate.candidateId))
      .map(item=>Object.freeze({...item.candidate,state:item.state}))
      .sort((a,b)=>b.date.localeCompare(a.date)||a.candidateId.localeCompare(b.candidateId));
  }
  async function confirm(actor,link,candidateId,{asSeparate=false}={}){
    const scope=activeGarminScope(actor,link);
    const item=items.get(candidateId);
    if(!scope||!item||item.scope!==scope)return 'unavailable';
    if(item.state==='saved')return 'already-saved';
    if(item.state==='dismissed'||dismissalStore?.has(scope,candidateId))return 'unavailable';
    if(item.state==='saving')return 'saving';
    const allowSimilar=asSeparate===true&&item.state==='similar';
    const previousState=item.state;
    item.state='saving';
    const {date,distanceKm,durationMinutes}=item.candidate;
    try{
      const result=await writeDiary(Object.freeze({
        teamId:actor.teamId,athleteId:actor.athleteId,linkScope:scope,idempotencyKey:candidateId,allowSimilar,
        fields:Object.freeze({date,distanceKm,durationMinutes}),
      }));
      if(result==='saved'||result==='already-saved'){
        item.state='saved';
        return result;
      }
      if(result==='unavailable'){
        item.state=previousState;
        return 'unavailable';
      }
      if(result==='similar'){
        item.state='similar';
        return 'similar';
      }
    }catch{
      // A lost reply may follow a successful write. Reuse the same key on retry.
    }
    item.state='retry';
    return 'retry';
  }
  function dismissSimilar(actor,link,candidateId){
    const scope=activeGarminScope(actor,link);
    const item=items.get(candidateId);
    if(!scope)return 'unavailable';
    if(dismissalStore?.has(scope,candidateId))return 'dismissed';
    if(!item||item.scope!==scope)return 'unavailable';
    if(item.state==='dismissed')return 'dismissed';
    if(item.state!=='similar')return 'unavailable';
    dismissalStore?.remember(scope,candidateId);
    item.state='dismissed';
    return 'dismissed';
  }
  return Object.freeze({receive,list,confirm,dismissSimilar});
}
