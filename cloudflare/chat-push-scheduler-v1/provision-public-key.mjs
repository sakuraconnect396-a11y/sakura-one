// Operator utility: use ONLY after confirming the account is on Free Workers,
// deploying this exact dedicated worker with crons=[] and authenticating
// Wrangler. It never prints or writes the generated private key.
import {generateKeyPairSync,randomUUID} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {dirname} from 'node:path';
const WORKER='sakura-one-beta-chat-push-scheduler';
const KEY='SAKURA_SCHEDULER_PRIVATE_JWK';
export function preparePublicKey({run,generate=()=>{
 const {privateKey,publicKey}=generateKeyPairSync('ec',{namedCurve:'prime256v1'});
 return {privateJwk:privateKey.export({format:'jwk'}),publicJwk:publicKey.export({format:'jwk'}),revision:randomUUID()};
}}){
 const list=()=>run(['secret','list','--name',WORKER]);
 const parse=r=>{
  if(r.status!==0)throw Error('Cannot verify existing worker secrets');
  const entries=JSON.parse(r.stdout);
  if(!Array.isArray(entries)||entries.some(e=>typeof e?.name!=='string'))throw Error('Unrecognized secret listing');
  return entries;
 };
 if(parse(list()).some(x=>x.name===KEY))throw Error('Signing secret already exists; rotation or replacement is not automatic');
 const pair=generate(),publicRegistration={revision:pair.revision,x:pair.publicJwk.x,y:pair.publicJwk.y};
 let result;
 try{result=run(['secret','put',KEY,'--name',WORKER],JSON.stringify(pair.privateJwk)+'\n');}
 catch{return {status:'uncertain',publicRegistration};}
 // Even on ambiguous upload, never overwrite or regenerate. Public point
 // lets an operator reconcile the exact key without exposing its private half.
 try{
  if(result.status===0&&parse(list()).some(x=>x.name===KEY))return {status:'stored',publicRegistration};
 }catch{}
 return {status:'uncertain',publicRegistration};
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
 if(process.argv.slice(2).join(' ')!=='--new-key-after-free-plan-confirmed'){
  console.error('Refusing to create a key without explicit operator setup.');process.exitCode=1;
 }else{
  try{
   const cwd=dirname(fileURLToPath(import.meta.url));
   const result=preparePublicKey({run:(args,input)=>spawnSync('wrangler',args,{cwd,input,encoding:'utf8',timeout:45000,stdio:['pipe','pipe','pipe']})});
   // Only public registration; no underlying Wrangler stdout/stderr.
   console.log(JSON.stringify(result));
   if(result.status!=='stored')process.exitCode=2;
  }catch{console.error('Unable to verify a new dedicated worker key. No automatic retry.');process.exitCode=1;}
 }
}
