import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {chromium, webkit} from 'playwright';

// Only the device-local album. No application credentials or network requests.
const html = readFileSync(new URL('../../index.html', import.meta.url), 'utf8');
const source = html.slice(html.indexOf('let albumSelected18='), html.indexOf('settings13.insertAdjacentHTML',html.indexOf('let albumSelected18=')));
const engines = process.env.SAKURA_TEST_CHROMIUM ? [chromium] : [chromium, webkit];
for (const engine of engines) {
  const browser = await engine.launch({executablePath: process.env.SAKURA_TEST_CHROMIUM});
  try {
    const page = await browser.newPage();
    await page.route('**/*', route => route.fulfill({contentType:'text/html',body:'<input type=file multiple id=mediaInput18>'}));
    await page.goto('https://fixture.invalid/');
    await page.addScriptTag({content:`
      let currentRole='coach', tab17='', calls=0, errors=0;
      function draw17(){}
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
      await Promise.all([upload18(), upload18()]);
      return {failed, saved:await names(), errors};
    });
    assert.deepEqual(result,{failed:[],saved:['a.png','b.png'],errors:1});
    console.log('PASS',engine.name(),'album rollback and double submit');
  } finally { await browser.close(); }
}
