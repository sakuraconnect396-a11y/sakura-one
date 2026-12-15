import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile} from 'node:fs/promises';
import {devices} from 'playwright';
import {targets,launchOptions} from './browser-targets.mjs';

const repo=new URL('../../',import.meta.url);
const prefix='/club/';
let offline=false;
const server=createServer(async(req,res)=>{
  const path=new URL(req.url,'http://localhost').pathname;
  if(offline==='outage')return res.writeHead(503,{'Content-Type':'text/plain'}).end('Unavailable');
  if(path==='/club/start')return res.end('fixture');
  if(path.startsWith('/auth/')||path.startsWith('/rest/')){
    const result=path==='/auth/v1/token'?{access_token:'local-test-bearer',user:{id:'fixture-user'}}:[];
    res.setHeader('Content-Type','application/json');
    return res.end(JSON.stringify(result));
  }
  const file=path.slice(prefix.length)||'index.html';
  if(!path.startsWith(prefix)||!/^[-.a-z0-9]+$/.test(file)||file.includes('..'))return res.writeHead(404).end();
  try{
    let data=await readFile(new URL(file,repo));
    if(file==='index.html')data=data.toString().replace(/^const base='[^']+';$/m,'const base=location.origin;')
      .replace(/^const key='[^']+';$/m,"const key='fixture';");
    const mime={html:'text/html',png:'image/png',js:'text/javascript',mjs:'text/javascript',webmanifest:'application/manifest+json'};
    res.setHeader('Content-Type',mime[file.split('.').at(-1)]||'application/octet-stream');
    // Keep all traffic local without routing WebKit service-worker subrequests through Playwright.
    if(file==='index.html')res.setHeader('Content-Security-Policy',"default-src 'self' 'unsafe-inline' data: blob:; connect-src 'self'");
    res.end(data);
  }catch{res.writeHead(404).end()}
});
try{
  for(const [label,engine,device] of targets){
    await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
    const origin='http://127.0.0.1:'+server.address().port;
    const browser=await engine.launch(launchOptions(engine));
    try{
      const page=await browser.newPage(devices[device]);
      page.setDefaultTimeout(10000);

      await page.goto(origin+prefix+'start');
      await page.evaluate(async()=>{
        await caches.open('sakura-one-other-team');
        await caches.open('sakura-one-%2Fclub%2F:old');
        await caches.open('sakura-one-%2Fother%2F:old');
      });
      await page.goto(origin+prefix);
      await page.waitForFunction(()=>!!navigator.serviceWorker.controller);
      const keys=await page.evaluate(()=>caches.keys());
      assert.ok(keys.includes('sakura-one-other-team'));
      assert.ok(keys.includes('sakura-one-%2Fother%2F:old'));
      assert.ok(!keys.includes('sakura-one-%2Fclub%2F:old'));
      assert.equal(await page.locator('script[src="./team-notes-052.js"]').count(),1);
      await page.fill('#email20','offline-account@example.invalid');
      await page.fill('#password20','fixture-only');
      await page.click('#login20 button[type=submit]');
      await page.waitForSelector('#logout20');
      await page.click('#logout20');
      await page.getByText('ログアウトしました',{exact:true}).waitFor();
      offline='outage';
      await page.goto(origin+prefix+'?outage=1');
      await page.waitForSelector('#email20');
      await page.waitForFunction(()=>typeof createTeamNotes052==='function' && !!document.getElementById('teamNotes052'));
      assert.equal(await page.evaluate(async()=> (await fetch('/rest/v1/notifications')).status),503);
      assert.equal(await page.locator('script[src="./team-notes-052.js"]').count(),0);
      // Disconnect before navigating, without racing WebKit's provisional request.
      await new Promise(resolve=>{
        server.close(resolve);
        server.closeAllConnections();
      });
      assert.equal(server.listening,false);
      await page.goto(origin+prefix+'?reopen=1');
      await page.waitForSelector('#email20');
      assert.equal(await page.inputValue('#email20'),'');
      assert.equal(await page.isVisible('#account20'),false);
      await page.waitForFunction(()=>typeof createTeamNotes052==='function' && !!document.getElementById('teamNotes052'));
      await page.goto(origin+prefix+'index.html#notices');
      await page.waitForSelector('#email20');
      await page.waitForFunction(()=>typeof createTeamNotes052==='function' && !!document.getElementById('teamNotes052'));
      assert.equal(await page.isVisible('#account20'),false);
      assert.equal(await page.inputValue('#password20'),'');
      assert.equal(await page.evaluate(async()=>{
        try{await fetch('/rest/v1/notifications');return false}catch{return true}
      }),true);
      const urls=await page.evaluate(async()=>Promise.all((await caches.keys()).map(async key=>
        (await (await caches.open(key)).keys()).map(req=>req.url))));
      assert.ok(urls.flat().length>0);
      for(const url of urls.flat())assert.match(url,/\/club\/(index\.html|manifest\.webmanifest|team-notes-052\.js|[-a-z0-9]+\.png)$/);
      console.log('PASS',label,'scoped cache cleanup and offline logout');
    }finally{offline=false;await browser.close()}
  }
}finally{if(server.listening)server.close()}
