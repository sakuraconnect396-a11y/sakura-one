// Offline beta-to-v1 promotion manifest verification. Never connects to live systems.
export const formatVersion=2;
export const required=Object.freeze([
 'accounts','memberships','guardian_links','diaries','records','attendance','chat','albums','media',
 'athlete_roster','fee_settings','fee_receipts','reflections','reflection_shares','media_consents',
 'former_athlete_decisions','graduation_entitlements'
]);
const own=(value,key)=>value!==null&&typeof value==='object'&&!Array.isArray(value)&&Object.hasOwn(value,key)
 ?value[key]:undefined;
const manifestFields=['formatVersion','datasets','authIssuer','publicOrigin','restoreVerified','roleAccessVerified'];
const hasUnknown=(value,allowed)=>Object.keys(value??{}).some(key=>!allowed.includes(key));
const countAndDigest=value=>{
 const count=own(value,'count'),digest=own(value,'sha256');
 return !hasUnknown(value,['count','sha256'])&&Number.isSafeInteger(count)&&count>=0&&typeof digest==='string'&&/^[a-f0-9]{64}$/.test(digest);
};
export function validEndpoint(value, originOnly) {
 if(typeof value!=='string'||!value.startsWith('https://')||/[\s\\?#]/u.test(value)) return false;
 try {
  const url=new URL(value);
  return (value===url.href||value===url.origin)&&url.protocol==='https:'&&!url.username&&!url.password
   &&(!originOnly||value===url.origin||value===url.origin+'/');
 } catch { return false; }
}
export function verifyPromotionManifest(before,after){
 const failures=[];
 if(own(before,'formatVersion')!==formatVersion||own(after,'formatVersion')!==formatVersion){
  return {ok:false,failures:['formatVersion']};
 }
 // Reject evidence that would otherwise be silently ignored. Never echo input keys.
 if([before,after].some(m=>hasUnknown(m,manifestFields)||hasUnknown(own(m,'datasets'),required))){
  failures.push('schema');
 }
 for(const name of required){
  const a=own(own(before,'datasets'),name),b=own(own(after,'datasets'),name);
  if(!countAndDigest(a)||!countAndDigest(b)||a.count!==b.count||a.sha256!==b.sha256) failures.push(name);
 }
 for(const field of ['authIssuer','publicOrigin']){
  if(!validEndpoint(before?.[field],field==='publicOrigin')||before[field]!==after?.[field]) failures.push(field);
 }
 if(after?.restoreVerified!==true)failures.push('restore');
 if(after?.roleAccessVerified!==true)failures.push('roleAccess');
 return {ok:failures.length===0,failures};
}
