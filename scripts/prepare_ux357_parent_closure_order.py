"""Present linked-team closures chronologically without one slow team blocking another."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='8536a25b98b343da1ab0296643f05c242b61cc239d1162de0c84ed2021a54c4d':
 raise ValueError('Unexpected UX356 baseline; review integration first')
x=raw.decode()
def one(a,b):
 global x
 if x.count(a)!=1:raise ValueError('Unexpected anchor '+a[:80])
 x=x.replace(a,b,1)
one("""  // Independent team reads. Never reuse stale notices on retry or expose
  // a team's closures unless its related location lookup also succeeded.
  for(const id of teams){""","""  // Independent team reads. Never reuse stale notices on retry or expose
  // a team's closures unless its related location lookup also succeeded.
  // At most two linked teams concurrently; show each verified result as it
  // arrives, sorted across teams rather than grouped by membership order.
  const closureRowsUx357=[],loadingUx357=scheduleElement037('p','休みのお知らせを確認中…');
  loadingUx357.setAttribute('role','status');card.append(loadingUx357);
  async function loadClosuresUx357(id){""")
one("""     notices.push(notice);
    }
    card.append(...notices);
   }catch{if(!current())return;failed.push(id);}
  }
  if(!current())return;
  if(failed.length){""","""     notices.push({notice,date:b.event_date,through:b.end_date||b.event_date,team:id,event:b.id});
    }
    closureRowsUx357.push(...notices);
    closureRowsUx357.sort((a,b)=>a.date.localeCompare(b.date)||a.through.localeCompare(b.through)||a.team.localeCompare(b.team)||a.event.localeCompare(b.event));
    card.append(...closureRowsUx357.map(row=>row.notice),loadingUx357);
   }catch{if(!current())return;failed.push(id);}
  }
  for(let i=0;i<teams.length;i+=2){
   if(!current())return;
   await Promise.all(teams.slice(i,i+2).map(loadClosuresUx357));
  }
  if(!current())return;
  loadingUx357.remove();
  failed.sort((a,b)=>teams.indexOf(a)-teams.indexOf(b));
  if(failed.length){""")
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
