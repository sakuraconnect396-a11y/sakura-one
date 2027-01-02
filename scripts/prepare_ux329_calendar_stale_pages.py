"""Stop pagination of superseded fiscal-year calendar reads, exact UX328 base."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='7f8792710416d45073bc871d66ba1b49764c5079ae74387fdf542df56df59d58':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
def replace(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor count',x.count(a),a[:80]))
 x=x.replace(a,b)
replace("""  const team_id='eq.'+team,from=iso(year,3,1),to=iso(year+1,2,31);
  try{
   const [common,personal,menus,goals]=await Promise.all([""", """  const team_id='eq.'+team,from=iso(year,3,1),to=iso(year+1,2,31);
  // Stop subsequent offset pages if the calendar was replaced, reloaded,
  // logged out, or one of its required reads failed. The in-flight response
  // may still arrive, but it must not trigger another request.
  let readingUx329=true;
  const activeUx329=()=>readingUx329&&current()&&g===generation;
  try{
   const [common,personal,menus,goals]=await Promise.all([""")
a=x.index("  const activeUx329=()=>readingUx329")
b=x.index(" // Only the existing registered event roster",a)
chunk=x[a:b]
for order in ('event_date,id','start_date,id','training_date,id','deadline,id'):
 old="order:'"+order+"'})"
 if chunk.count(old)!=1:raise ValueError(('Unexpected calendar page anchor',order))
 chunk=chunk.replace(old,"order:'"+order+"'},activeUx329)")
chunk=chunk.replace("await readJoint289(common.filter(e=>e.event_type==='practice'),()=>current()&&g===generation,team);","await readJoint289(common.filter(e=>e.event_type==='practice'),activeUx329,team);")
old="  }catch(e){if(current()&&g===generation){calendarState222='error';"
if chunk.count(old)!=1:raise ValueError('Unexpected calendar catch')
chunk=chunk.replace(old,"  }catch(e){readingUx329=false;if(current()&&g===generation){calendarState222='error';")
x=x[:a]+chunk+x[b:]
p.write_text(x)
print(hashlib.sha256(p.read_bytes()).hexdigest())
