import http from 'node:http';
import {Readable} from 'node:stream';
import {fixture} from './note-image-http-15-fixture.mjs';
const origin='http://127.0.0.1:8765',f=fixture(origin);
const server=http.createServer(async(req,res)=>{
 try{
  if(!req.url?.startsWith('/api/note-images-v1/')){res.writeHead(404);res.end();return;}
  const request=new Request(origin+req.url,{method:req.method,headers:req.headers,...(req.method==='POST'?{body:Readable.toWeb(req),duplex:'half'}:{})});
  const response=await f.handler(request);
  res.writeHead(response.status,Object.fromEntries(response.headers));res.end(Buffer.from(await response.arrayBuffer()));
 }catch{res.writeHead(500,{'Cache-Control':'no-store'});res.end();}
});
server.listen(8765,'127.0.0.1',()=>console.log('Synthetic image fixture ready'));
