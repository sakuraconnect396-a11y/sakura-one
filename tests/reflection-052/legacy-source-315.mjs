// Use only the disposable pilot fixture or its in-memory equivalent.
import assert from 'node:assert/strict';
import {isNativeFixture} from './external-team-native-315.mjs';
import {PGlite} from '@electric-sql/pglite';

export async function rehearseLegacySource(db, read) {
  assert.ok(db instanceof PGlite || isNativeFixture(db));
  const sql = await read('scripts/check_315_source_format_readonly.sql');
  const inspect = async tx => (await tx.query(sql)).rows;
  const baseline = await inspect(db);
  assert.equal(baseline.length, 5);
  assert.ok(baseline.every(r => r.source_format === 'LF'));
  const schema = await read('tests/fixtures/legacy_catalog_schema.sql');
  const definitions = baseline.map(({signature}) => {
    const start = schema.indexOf('CREATE OR REPLACE FUNCTION ' + signature.split('(')[0] + '(');
    const end = schema.indexOf('$function$;',start);
    assert.ok(start >= 0 && end > start);
    return schema.slice(start,end + '$function$;'.length);
  });
  const attendance = 'public.update_attendance_time()';
  const tables = ['teams','team_members','athletes','parent_links','training_logs','team_events',
                  'event_attendance','competition_records'];
  const rows = async (tx,t) => (await tx.query('select * from public.'+t)).rows;
  await db.exec(definitions.join('\n').replaceAll('\n','\r\n'));
  await db.exec('grant execute on function public.update_attendance_time() to public, anon, authenticated');
  await db.exec(await read('tests/recovery_existing_rows.sql'));
  const before = await inspect(db);
  const expected = baseline.map(r => ({...r,source_format:'CRLF',...(r.signature===attendance
    ? {public_execute:true,anon_execute:true,member_execute:true} : {})}));
  assert.deepEqual(before,expected);
  const saved = new Map();
  for (const table of tables) {
    const old = await rows(db,table);
    assert.ok(old.length);
    saved.set(table,old);
  }
  async function reconcile(tx) {
    assert.deepEqual(await inspect(tx),expected,'Unreviewed source or privileges');
    await tx.exec(definitions.join('\n'));
    await tx.exec('revoke execute on function public.update_attendance_time() from public, anon, authenticated');
    assert.deepEqual(await inspect(tx),baseline);
  }
  // Unknown changes must stop. Also force a failure after the whole conversion.
  await assert.rejects(db.transaction(async tx => {
    await tx.exec(definitions[0].replace('BEGIN','BEGIN /* drift */'));
    await reconcile(tx);
  }), /Unreviewed source or privileges/);
  await assert.rejects(db.transaction(async tx => {
    await tx.exec('grant execute on function public.notify_team_event() to anon');
    await reconcile(tx);
  }), /Unreviewed source or privileges/);
  await assert.rejects(db.transaction(async tx => {
    await reconcile(tx);
    throw new Error('fixture rollback');
  }), /fixture rollback/);
  assert.deepEqual(await inspect(db),before);
  await db.transaction(reconcile);
  console.log('PASS five exact CRLF bodies, attendance ACL, drift refusal and rollback');
  return async () => {
    for (const [table,old] of saved) {
      const current = await rows(db,table);
      for (const item of old) assert.ok(current.some(row =>
        Object.keys(item).every(k => JSON.stringify(row[k])===JSON.stringify(item[k]))),table);
    }
    console.log('PASS archived 315 preserved all pre-existing columns in eight seeded tables');
  };
}
