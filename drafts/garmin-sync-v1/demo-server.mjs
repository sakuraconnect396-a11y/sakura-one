// Loopback-only demo. No accounts, Garmin traffic or application database.
import {createServer} from 'node:http';
import {readFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {createReviewQueue} from './review-queue.mjs';
import {isSimilarDiary} from './similar-diary.mjs';

export async function startReviewDemo({loseFirstReply=false,withSimilar=false,port=0}={}){
  const startedAtMs=Date.parse('2026-12-17T15:05:00Z');
  const actor={teamId:'sakura-demo-team',athleteId:'sakura-demo-athlete',role:'athlete',active:true};
  const link={...actor,provider:'garmin',status:'linked',accountId:'synthetic-watch',consentedAtMs:startedAtMs-1000};
  const saved=new Map();
  const existing=withSimilar?[{date:'2026-12-18',distanceKm:3.12,durationMinutes:16}]:[];
  const queue=createReviewQueue({writeDiary:({idempotencyKey,fields,allowSimilar})=>{
    if(link.status!=='linked')return 'unavailable';
    if(saved.has(idempotencyKey))return 'already-saved';
    if(!allowSimilar&&[...existing,...saved.values()].some(row=>isSimilarDiary(fields,row)))return 'similar';
    saved.set(idempotencyKey,fields);
    if(loseFirstReply){loseFirstReply=false;throw new Error('synthetic lost acknowledgment');}
    return 'saved';
  }});
  const run={sourceAccountId:link.accountId,activityId:'demo-run',startedAtMs,
    sport:'running',distanceMeters:3125,timerSeconds:900};
  queue.receive(actor,link,run,startedAtMs+1000);
  queue.receive(actor,link,run,startedAtMs+1000);
  const html=await readFile(new URL('./review-demo.html',import.meta.url));
  const script=await readFile(new URL('./review-view.mjs',import.meta.url));
  const server=createServer(async(req,res)=>{
    res.setHeader('Cache-Control','no-store');
    res.setHeader('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'");
    function send(body,type){res.setHeader('Content-Type',type+'; charset=utf-8');res.end(body);}
    const match=/^\/confirm\/([0-9a-f]{64})(\/separate)?$/.exec(req.url);
    if(req.method==='GET'&&req.url==='/')return send(html,'text/html');
    if(req.method==='GET'&&req.url==='/review-view.mjs')return send(script,'text/javascript');
    if(req.method==='GET'&&req.url==='/candidates')return send(JSON.stringify({
      linked:link.status==='linked',items:queue.list(actor,link),
    }),'application/json');
    const dismiss=/^\/dismiss\/([0-9a-f]{64})$/.exec(req.url);
    if(req.method==='POST'&&dismiss)return send(JSON.stringify({
      outcome:queue.dismissSimilar(actor,link,dismiss[1]),
    }),'application/json');
    if(req.method==='POST'&&match)return send(JSON.stringify({
      outcome:await queue.confirm(actor,link,match[1],{asSeparate:!!match[2]}),
    }),'application/json');
    res.writeHead(404).end();
  });
  await new Promise((ready,reject)=>server.once('error',reject).listen(port,'127.0.0.1',ready));
  return {url:'http://127.0.0.1:'+server.address().port, savedCount:()=>saved.size,
    redeliver:()=>queue.receive(actor,link,run,startedAtMs+1000),
    disconnect:()=>{link.status='revoked';},close:()=>new Promise(ready=>server.close(ready))};
}
if(process.argv[1]&&pathToFileURL(resolve(process.argv[1])).href===import.meta.url){
  const demo=await startReviewDemo({port:8175});
  console.log(demo.url);
}
