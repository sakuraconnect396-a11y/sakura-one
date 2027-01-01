// Disposable FK graph model. No live connection or application data.
import { PGlite } from '@electric-sql/pglite'
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
const lines = file => readFileSync(new URL('../fixtures/'+file,import.meta.url),'utf8').trimEnd().split('\n')
const keys = lines('315_primary_keys.tsv').slice(1).map(l=>l.split('\t'))
for (const source of ['production','beta']) {
  const rows = lines('315_'+source+'.catalog').map(l=>l.split('|'))
  const expected = keys.filter(([s])=>s===source).map(([,s,t,k])=>[s+'.'+t,k])
  const tracked = new Set(expected.map(([name])=>name))
  assert.deepEqual(rows.filter(([n])=>tracked.has(n)).map(r=>r.slice(0,2)),expected)
  assert.equal(rows.length,expected.length+33)
  const incoming = []
  const pending = new Map(), order = [], self = []
  for (const [i,[name,,rls,,,,invalid,refs]] of rows.entries()) {
    if (tracked.has(name)) assert.equal(rls,'1')
    else assert.match(name,/^(auth|storage)\./)
    assert.equal(invalid,'0')
    const edges = refs ? refs.split(',').map(Number) : []
    assert(edges.every(j=>Number.isInteger(j) && j>0 && j<=rows.length))
    if (edges.includes(i+1)) self.push(name)
    if(!tracked.has(name) && edges.some(j=>tracked.has(rows[j-1][0]))) incoming.push(name)
    pending.set(i+1,edges)
  }
  assert.deepEqual(self,source==='beta'?['private.chat_dispatch_v1']:[])
  assert.equal(incoming.length,12)
  const edges = new Map(pending)
  while (pending.size) {
    const ready = [...pending].filter(([i,deps])=>deps.every(j=>i===j || !pending.has(j)))
    assert(ready.length,'cross-table cycle')
    for (const [i] of ready) { order.push(i); pending.delete(i) }
  }
  if(process.argv.includes('--order')) console.log(source,order.map(i=>rows[i-1][0]).join('\n'))
  const db = new PGlite()
  try {
    const create = order.map(i=>'create table t'+i+'(id int primary key'+edges.get(i).map(j=>
      j===i?', reply_to int references t'+i:', f'+j+' int not null references t'+j).join('')+');').join('\n')
    const insert = id=>order.map(i=>'insert into t'+i+' values ('+[id,...edges.get(i).map(j=>j===i?'null':id)].join(',')+');').join('\n')
    const remove = id=>order.slice().reverse().map(i=>'delete from t'+i+' where id='+id+';').join('\n')
    const check = async ids=>{
      const result=await db.query(order.map(i=>'select array_agg(id order by id) ids from t'+i).join(' union all '))
      assert.equal(result.rows.length,rows.length)
      for(const row of result.rows) assert.deepEqual(row.ids,ids)
    }
    await db.exec(create+insert(1))
    const chat = rows.findIndex(r=>r[0]===self[0])+1
    if(chat) {
      await assert.rejects(db.exec('insert into t'+chat+'(id,reply_to,'+edges.get(chat).filter(j=>j!==chat).map(j=>'f'+j).join(',')+') values (3,2,1,1)'),{code:'23503'})
      await db.exec(insert(2)+'update t'+chat+' set reply_to=1 where id=2;')
      await assert.rejects(db.exec('delete from t'+chat+' where id=1'),{code:'23503'})
      await db.exec(remove(2))
    }
    await assert.rejects(db.transaction(async tx=>{
      await tx.exec(insert(2))
      await tx.exec('delete from t'+(rows.findIndex(r=>r[0]==='auth.users')+1)+' where id=2')
    }),{code:'23503'})
    await check([1])
    await db.exec(insert(2))
    await check([1,2])
    await db.transaction(tx=>tx.exec(remove(2)))
    await check([1])
    // Explicitly restored values do not advance sequences. A failed transaction
    // consumes nextval too. Preserve the greater source high-water mark.
    const sequences = rows.filter(([name,,,,,,,,seq])=>tracked.has(name) && seq)
    assert.equal(sequences.length,source==='beta'?4:0)
    for(const [name] of sequences) {
      const table = 'history'+rows.findIndex(r=>r[0]===name)
      const column = name.includes('corrections')?'sequence_no':name.includes('membership')?'revision':'id'
      await db.exec('create table '+table+' ('+column+' bigserial unique); insert into '+table+' values (1),(8)')
      await assert.rejects(db.exec('insert into '+table+' default values'),{code:'23505'})
      const seq = "pg_get_serial_sequence('"+table+"','"+column+"')"
      await db.exec('select setval('+seq+',greatest(12,max('+column+')),true) from '+table)
      await assert.rejects(db.transaction(async tx=>{
        await tx.exec('insert into '+table+' default values; insert into '+table+' values(8)')
      }),{code:'23505'})
      const next = await db.query('insert into '+table+' default values returning '+column+'::int as n')
      assert.equal(next.rows[0].n,14)
    }
    console.log(source,rows.length,'FK graph, rollback, reverse order PASS, app sequences:',sequences.length)
  } finally { await db.close() }
}
