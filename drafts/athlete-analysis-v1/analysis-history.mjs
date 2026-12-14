// Include the current week and four preceding weeks, without changing the display range.
export function analysisHistoryRange(start,end){
 const parse=s=>{
  if(typeof s!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(s))throw new RangeError('Invalid date');
  const t=Date.parse(s+'T00:00:00Z');
  if(!Number.isFinite(t)||new Date(t).toISOString().slice(0,10)!==s)throw new RangeError('Invalid date');
  return t;
 };
 const a=parse(start),b=parse(end),day=86400000;
 if(a>b||b-a>3659*day)throw new RangeError('Invalid range');
 return {start:new Date(Math.min(a,b-34*day)).toISOString().slice(0,10),end};
}
