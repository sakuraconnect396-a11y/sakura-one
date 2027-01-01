// Test only the origin checks, never execute the app or call Auth.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {Script} from 'node:vm';
const old='https://sakuraconnect396-a11y.github.io/sakura-one/';
const beta='https://sakura-one-beta.sproutingchicory65.chatgpt.site/';
for(const [dir,root,other] of [['production',old,beta],['beta',beta,old]]){
  const read=f=>readFileSync(join(process.argv[2],dir,f),'utf8');
  const html=read('index.html'), sw=read('sw.js');
  const guards=html.split('\n').filter(l=>l.startsWith('if (location.origin !== '));
  assert.equal(guards.length,3);
  for(const [,body] of html.matchAll(/<script>([^]*?)<\/script>/g))new Script(body);
  new Script(sw);
  const check=(code,url)=>new Script(code).runInNewContext({
    location:new URL(url), self:{location:new URL(url)},
    document:{body:{replaceChildren(){}},createTextNode(){}}
  },{timeout:500});
  for(const guard of guards){
    check(guard,root);
    check(guard,root+'index.html#invite=fake');
    assert.throws(()=>check(guard,other),/origin mismatch/);
    if(dir==='production')assert.throws(()=>check(guard,new URL('/other/',root)),/origin mismatch/);
  }
  const worker=sw.split('\n').slice(0,3).join('\n');
  check(worker,root+'sw.js');
  assert.throws(()=>check(worker,other+'sw.js'),/origin mismatch/);
  if(dir==='production'){
    assert.throws(()=>check(worker,new URL('/sw.js',root)),/origin mismatch/);
    assert.equal(html.split('redirect_to:"'+root+'"').length-1,3);
    assert.ok(html.includes("new URL('"+root+"');url.hash='invite='"));
    assert.ok(!html.includes('note-images-v1'));
  }
  const manifest=JSON.parse(read('manifest.webmanifest'));
  assert.equal(new URL(manifest.start_url,root).href,root);
  console.log('PASS',dir,'origin, path, worker and start URL');
}
