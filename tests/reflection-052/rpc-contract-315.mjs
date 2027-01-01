// Disposable catalog only. Never use a connection string or read user data.
import {PGlite} from '@electric-sql/pglite';
import {pgcrypto} from '@electric-sql/pglite/contrib/pgcrypto';
import {readFileSync} from 'node:fs';
import {applyOverlay} from './catalog-overlay-315.mjs';
import assert from 'node:assert/strict';
const read = p => readFileSync(new URL('../../'+p,import.meta.url),'utf8');
const db = new PGlite({extensions:{pgcrypto}});
try {
  const statements = JSON.parse(readFileSync(0,'utf8'));
  for (const s of statements) await db.exec(s);
  const contract = read('docs/v1-315-rpc-inventory-20270101.tsv').trim().split('\n')
    .slice(1).map(s=>s.split('\t'));
  assert.equal(contract.length,94);
  const expected = new Map(read('tests/fixtures/315_beta_rpc_contract.tsv').trim().split('\n').slice(1)
    .map(line=>{const [name,...fields]=line.split('\t');return [name,fields];}));
  assert.equal(expected.size,62);
  const catalog=async()=>{
  const result = await db.query(`select proname,has_function_privilege('authenticated',oid,'execute') member_ok,
    has_function_privilege('anon',oid,'execute') anonymous_ok,md5(prosrc) body,
    md5(pg_get_function_identity_arguments(oid)||':'||pg_get_function_result(oid)||':'||pronargdefaults::text) signature
    ,prosecdef,provolatile,proisstrict,proretset,md5(coalesce(array_to_string(proconfig,','),'')) settings,
    md5(pg_get_function_arguments(oid)) args
    from pg_proc where pronamespace='public'::regnamespace and proname=any($1::text[]) order by 1`,[contract.map(([n])=>n)]);
  return result.rows;
  };
  const checkDefinitions=before=>{
  for(const [name,old,beta] of contract){
    if(old!=='missing'||beta==='missing')continue;
    const match=before.filter(r=>r.proname===name);
    assert.equal(match.length,1,name);
    const r=match[0];
    const fields=[r.body,r.signature,r.prosecdef,r.provolatile,r.proisstrict,r.proretset,r.settings,r.args].map(String);
    assert.deepEqual(fields,expected.get(name),name);
  }
  };
  await applyOverlay(db,read,async()=>checkDefinitions(await catalog()));
  const after=await catalog();
  checkDefinitions(after);
  for (const [name,,role] of contract) {
    const rows=after.filter(r=>r.proname===name);
    if (rows.length!==1 || !rows[0].member_ok || rows[0].anonymous_ok!==(role==='member+anon')) throw Error(name+" count="+rows.length);
  }
  console.log('PASS 62 beta definitions and signatures, 94 public RPC roles in disposable catalog');
} catch(e) { console.error(e.code,e.message.slice(0,160)); process.exitCode=1; }
finally {await db.close();}
