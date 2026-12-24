const assert=require('node:assert/strict'),{Client}=require(process.env.PG_NODE_CLIENT);
const c=new Client({host:'127.0.0.1',port:55433,user:'postgres',database:'postgres'});
let rlsVerified=true;
const zero='00000000-0000-0000-0000-000000000000';
const tables=['historical_team_visibility_v1','historical_record_consents_v1','historical_record_departure_v1'];
(async()=>{await c.connect();try{
 const oids=[];for(const t of tables)oids.push((await c.query('select $1::regclass::oid oid',['private.'+t])).rows[0].oid);
 for(const role of ['anon','authenticated']){
  await c.query('begin');await c.query('set local role '+role);
  await c.query("select set_config('request.jwt.claim.sub',$1,true),set_config('request.jwt.claims',$2,true)",[zero,JSON.stringify({sub:zero,session_id:zero,role})]);
  for(const oid of oids){
   const x=(await c.query("select current_user,session_user, current_setting('role') role, row_security_active($1::oid) rls,has_table_privilege(current_user,$1::oid,'select') readable,(select relrowsecurity from pg_class where oid=$1::oid) enabled,(select rolbypassrls from pg_roles where rolname=current_user) bypass",[oid])).rows[0];
   assert.equal(x.enabled,true);assert.equal(x.bypass,false);assert.equal(x.readable,false);if(!x.rls){rlsVerified=false;console.log('Native RLS sentinel reports false; no RLS success claimed:',JSON.stringify(x));}
  }
  for(const [i,q] of [
   'select public.historical_record_setting_v1($1,true)',
   'select public.historical_record_consent_v1($1,$1,true,null)',
   "select * from public.historical_record_rows_v1($1,'1500m','seconds')",
   'select * from public.historical_record_options_v1($1)',
   'select * from public.get_team_rankings($1,false)',
   'select * from public.get_team_rankings($1,true)'
  ].entries()){
   await c.query('savepoint negative');await assert.rejects(c.query(q,[zero]),{code:'42501'},'denied '+i+' '+role);await c.query('rollback to savepoint negative');
  }
  if(role==='authenticated'){
   assert.deepEqual((await c.query('select * from public.historical_record_subjects_v1($1)',[zero])).rows,[]);
   assert.deepEqual((await c.query('select * from public.historical_record_departures_v1()')).rows,[]);
  }
  await c.query('rollback');
 }
 for(const t of tables)assert.equal(Number((await c.query('select count(*) n from private.'+t)).rows[0].n),0);
 console.log('PASS native TCP private table ACLs deny access, stale/anonymous denied, no consent or publication rows');
 if(!rlsVerified){console.log('RELEASE BLOCKED: native RLS sentinel failed; RPC-only evidence');if(!process.argv.includes('--rpc-only'))process.exitCode=2;}
}finally{await c.end();}})().catch(e=>{console.error(e);process.exitCode=1;});
