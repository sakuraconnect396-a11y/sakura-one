import assert from 'node:assert/strict';
import {preparePublicKey} from './provision-public-key.mjs';
const gen=()=>({privateJwk:{d:'fixture-private'},publicJwk:{x:'fixture-x',y:'fixture-y'},revision:'fixture-revision'});
let calls=0,stored=false;
const good=preparePublicKey({generate:gen,run:(args,input)=>{
 calls++;
 if(args[1]==='list')return {status:0,stdout:JSON.stringify(stored?[{name:'SAKURA_SCHEDULER_PRIVATE_JWK',type:'secret_text'}]:[])};
 assert.equal(input,'{"d":"fixture-private"}\n');assert.equal(args[1],'put');stored=true;return {status:0};
}});
assert.deepEqual(good,{status:'stored',publicRegistration:{revision:'fixture-revision',x:'fixture-x',y:'fixture-y'}});
assert.equal(calls,3);assert.ok(!JSON.stringify(good).includes('fixture-private'));
assert.throws(()=>preparePublicKey({generate:()=>{throw Error('should not generate')},run:()=>({status:0,stdout:'[{"name":"SAKURA_SCHEDULER_PRIVATE_JWK"}]'})}),/already exists/);
const unknown=preparePublicKey({generate:gen,run:(args)=>args[1]==='list'?{status:0,stdout:'[]'}:{status:1,stderr:'fixture-private'}});
assert.equal(unknown.status,'uncertain');assert.ok(!JSON.stringify(unknown).includes('fixture-private'));
console.log('PASS secret provision utility: no overwrite, uncertain save no retry, only public registration returned');
