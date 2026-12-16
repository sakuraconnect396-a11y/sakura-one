// Offline beta-to-v1 promotion manifest verification. Never connects to live systems.
const required=['accounts','memberships','guardian_links','diaries','records','attendance','chat','albums','media'];
function validEndpoint(value, originOnly) {
 if(typeof value!=='string'||!value.startsWith('https://')||/[\s\\?#]/u.test(value)) return false;
 try {
  const url=new URL(value);
  return url.protocol==='https:'&&!url.username&&!url.password
   &&(!originOnly||value===url.origin||value===url.origin+'/');
 } catch { return false; }
}
export function verifyPromotionManifest(before,after){
 const failures=[];
 for(const name of required){
  const a=before?.datasets?.[name],b=after?.datasets?.[name];
  if(!a||!b||!Number.isSafeInteger(a.count)||a.count<0||a.count!==b.count||typeof a.sha256!=='string'||!/^[a-f0-9]{64}$/.test(a.sha256)||a.sha256!==b.sha256) failures.push(name);
 }
 for(const field of ['authIssuer','publicOrigin']){
  if(!validEndpoint(before?.[field],field==='publicOrigin')||before[field]!==after?.[field]) failures.push(field);
 }
 if(after?.restoreVerified!==true)failures.push('restore');
 if(after?.roleAccessVerified!==true)failures.push('roleAccess');
 return {ok:failures.length===0,failures};
}
