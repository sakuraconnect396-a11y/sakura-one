// Isolated test adapter, not a production migration. No activity details are stored.
import {createHash} from 'node:crypto';
import {DatabaseSync} from 'node:sqlite';

export function openLocalDismissalStore(filename){
  const db=new DatabaseSync(filename);
  db.exec('CREATE TABLE IF NOT EXISTS dismissed (key TEXT PRIMARY KEY) STRICT');
  const key=(scope,candidateId)=>createHash('sha256')
    .update(JSON.stringify(['garmin-dismissal-v1',scope,candidateId])).digest('hex');
  const lookup=db.prepare('SELECT 1 FROM dismissed WHERE key = ?');
  const insert=db.prepare('INSERT INTO dismissed (key) VALUES (?) ON CONFLICT (key) DO NOTHING');
  return Object.freeze({
    has:(scope,candidateId)=>!!lookup.get(key(scope,candidateId)),
    remember:(scope,candidateId)=>{insert.run(key(scope,candidateId));},
    close:()=>db.close(),
  });
}
