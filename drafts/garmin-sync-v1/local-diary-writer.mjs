// Synthetic-only SQLite adapter: not used by SAKURA ONE or the Garmin API.
import {DatabaseSync} from 'node:sqlite';

export function openLocalDiaryWriter(filename,{isCurrentScope}){
  if(typeof isCurrentScope!=='function')throw new TypeError('Current scope check required');
  const db=new DatabaseSync(filename);
  db.exec('CREATE TABLE IF NOT EXISTS synthetic_diary (id TEXT PRIMARY KEY, day TEXT NOT NULL, km REAL, minutes INTEGER NOT NULL) STRICT');
  const insert=db.prepare('INSERT INTO synthetic_diary VALUES (?, ?, ?, ?) ON CONFLICT (id) DO NOTHING');
  const read=db.prepare('SELECT day AS date, km AS distanceKm, minutes AS durationMinutes FROM synthetic_diary');
  return Object.freeze({
    write(request){
      if(!isCurrentScope(request.linkScope))return 'unavailable';
      const {date,distanceKm,durationMinutes}=request.fields;
      return insert.run(request.idempotencyKey,date,distanceKm,durationMinutes).changes===1?'saved':'already-saved';
    },
    inspect:()=>read.all().map(row=>({...row})),
    close:()=>db.close(),
  });
}
