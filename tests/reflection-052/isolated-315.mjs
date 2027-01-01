import {PGlite} from '@electric-sql/pglite';
import {pgcrypto} from '@electric-sql/pglite/contrib/pgcrypto';
import {readFileSync} from 'node:fs';
const db=new PGlite({extensions:{pgcrypto}});
try {
  const batches=JSON.parse(readFileSync(0,'utf8'));
  await db.exec('set plpgsql.check_asserts=on');
  for (const [index,sql] of batches.entries()) {
    try { await db.exec(sql); }
    catch(e){throw new Error(`batch ${index}: ${e.message} ${e.where??''} ${e.detail??''} at ${e.position}`);}
  }
} finally {await db.close();}
