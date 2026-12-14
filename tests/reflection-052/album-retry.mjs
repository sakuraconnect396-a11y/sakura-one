import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {chromium, webkit} from 'playwright';

// Only the device-local album. No application credentials or network requests.
const html = readFileSync(new URL('../../index.html', import.meta.url), 'utf8');
const source = html.slice(html.indexOf('let albumSelected18='), html.indexOf('settings13.insertAdjacentHTML',html.indexOf('let albumSelected18=')));
const engines = process.env.SAKURA_TEST_CHROMIUM ? [chromium] : [chromium, webkit];
for (const engine of engines) {
  // WebKit ephemeral contexts reject IndexedDB File writes. Playwright removes
  // this isolated temporary profile on close. No existing profile is opened.
  const browser = await engine.launchPersistentContext('',{executablePath: process.env.SAKURA_TEST_CHROMIUM});
  try {
    const page = await browser.newPage();
    await page.route('**/*', route => route.fulfill({contentType:'text/html',body:'<input type=file multiple id=mediaInput18>'}));
    await page.goto('https://fixture.invalid/');
    await page.addScriptTag({content:`
      let currentRole='coach', tab17='', calls=0, errors=0;
      function draw17(){}
      const db={albums18:[{id:'fixture'},{id:'other'}]}, KEY='fixture';
      let full=false;
      const safeStore={setItem(k,v){if(full)return false;localStorage.setItem(k,v);return true}};
      function render(){}
      function save(){safeStore.setItem(KEY,JSON.stringify(db))}
      window.confirm=()=>true;
      save();
      function actor17(){return 'coach'}
      function newId(){return String(++calls)}
      window.alert=()=>errors++;
      ${source}
      albumSelected18='fixture';
    `});
    await page.setInputFiles('input', ['a.png','b.png'].map(name=>({name,mimeType:'image/png',buffer:Buffer.from('fixture')})));
    const result = await page.evaluate(async()=>{
      const names = async()=> (await media18('readonly',s=>s.getAll())).map(x=>x.name).sort();
      const proto=IDBObjectStore.prototype;
      const put=proto.put;
      let attempts=0;
      proto.put=function(...args){
        if (++attempts===2) throw new DOMException('fixture','QuotaExceededError');
        return put.apply(this,args);
      };
      try { await upload18(); } finally { proto.put=put; }
      const failed=await names();
      proto.put=function(...args){
        const request=put.apply(this,args);
        if(args[0].name==='a.png')request.onsuccess=()=>request.transaction.abort();
        return request;
      };
      try { await upload18(); } finally { proto.put=put; }
      const aborted=await names();
      await Promise.all([upload18(), upload18()]);
      return {failed, aborted, saved:await names(), errors};
    });
    assert.deepEqual(result,{failed:[],aborted:[],saved:['a.png','b.png'],errors:2});
    const removal = await page.evaluate(async()=>{
      await media18('readwrite',s=>s.put({id:'other',album:'other',name:'keep.png'}));
      const snapshot=async()=>({
        names:(await media18('readonly',s=>s.getAll())).map(r=>r.name).sort(),
        albums:JSON.parse(localStorage.getItem(KEY)).albums18.map(a=>a.id)
      });
      const before=await snapshot();
      currentRole="parent";
      await deleteAlbum18();
      const denied=await snapshot();
      currentRole="coach";
      const proto=IDBObjectStore.prototype, remove=proto.delete;
      let count=0;
      proto.delete=function(...args){
        if(++count===2)throw new DOMException('fixture','UnknownError');
        return remove.apply(this,args);
      };
      try { await deleteAlbum18(); } finally { proto.delete=remove; }
      const interrupted=await snapshot();
      full=true;
      await deleteAlbum18();
      const quota=await snapshot();
      full=false;
      await Promise.all([deleteAlbum18(),deleteAlbum18()]);
      return {before,denied,interrupted,quota,after:await snapshot(),errors};
    });
    assert.deepEqual(removal.denied,removal.before);
    assert.deepEqual(removal.interrupted,removal.before);
    assert.deepEqual(removal.quota,removal.before);
    assert.deepEqual(removal.after,{names:['keep.png'],albums:['other']});
    assert.equal(removal.errors,4);
    console.log('PASS',engine.name(),'album rollback and double submit');
  } finally { await browser.close(); }
}
