// Defense in depth only; authorization must already be enforced by the server.
export function projectObservations(observations=[],allowedFields=[]){
 if(!Array.isArray(observations)||!Array.isArray(allowedFields))throw new TypeError('Invalid observation response');
 const fields=['fatigue','soreness','sleepHours','condition'].filter(k=>allowedFields.includes(k));
 if(!fields.length)return {observations:[],allowedFields:[]};
 return {allowedFields:fields,observations:observations.map(o=>{
  if(!o||typeof o.date!=='string')throw new RangeError('Invalid observation');
  return Object.fromEntries([['date',o.date],...fields.filter(k=>Object.hasOwn(o,k)).map(k=>[k,o[k]])]);
 })};
}
