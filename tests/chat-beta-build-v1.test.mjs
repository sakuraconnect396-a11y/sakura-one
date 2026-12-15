import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync,existsSync,rmSync,readFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
const html=readFileSync(new URL('../index.html',import.meta.url),'utf8');
const originalUrl=html.match(/const base='([^']+)';/)[1];
const originalKey=html.match(/const key='([^']+)';/)[1];
test('beta build fails closed before writing files for unsafe backend settings',()=>{
 const dir=mkdtempSync(join(tmpdir(),'sakura-beta-'));
 try{
  for(const [url,key] of [['',''],[originalUrl,'sb_publishable_fake'],['https://examplebeta.supabase.co',originalKey],['https://example.invalid','sb_publishable_fake']]){
   const output=join(dir,'build');
   const result=spawnSync(process.execPath,['drafts/build-chat-beta-v1.mjs',output],{env:{...process.env,SAKURA_BETA_URL:url,SAKURA_BETA_PUBLISHABLE_KEY:key},encoding:'utf8'});
   assert.notEqual(result.status,0);assert.match(result.stderr,/Explicit distinct beta/);assert.equal(existsSync(output),false);
  }
 }finally{rmSync(dir,{recursive:true,force:true});}
});
