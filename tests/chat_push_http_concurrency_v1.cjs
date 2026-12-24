const assert=require('node:assert/strict'),{Client}=require(process.env.PG_NODE_CLIENT);
const config={host:process.env.PG_TEST_SOCKET,port:55431,user:'postgres',database:'postgres'};
(async()=>{
 const a=new Client(config),b=new Client(config);
 await a.connect();await b.connect();
 try{
  await a.query('begin');
  const result=await a.query('select private.chat_push_issue_http_v1(true) n');
  const n=result.rows[0].n;assert.match(n,/^[0-9a-f]{64}$/);
  await b.query("set statement_timeout='2s'; set role service_role");
  const data=await b.query('select public.take_chat_push_worker_v1($1) d',[n]);
  assert.deepEqual(data.rows[0].d,{mode:'probe'});
  // Even while issuer transaction remains open, another transaction can
  // consume once and is not blocked waiting for issuer row locks.
  assert.equal((await b.query('select public.take_chat_push_worker_v1($1) d',[n])).rows[0].d,null);
  await a.query('rollback');await b.query('reset role');
  assert.equal((await b.query('select count(*)::int n from private.chat_push_worker_runs_v1')).rows[0].n,1);
  console.log('PASS separate native connections: signed nonce consumed while issuer transaction remains open; replay denied');
 }finally{await a.end();await b.end();}
})().catch(e=>{console.error(e.message);process.exitCode=1});
