"""Exact beta286: keep known home diaries when practice-scope reads temporarily fail."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='59ac9efd995490ba4a35ca200d8f40aafe83966570f6f7aabf5ddb912eb3b9d3'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
rep(""" const profiles=coach103?[]:await Promise.all(sources.map(src=>practiceScope111(src.team,src.id,valid)));
 const homeAllowed=e=>coach103||profiles.some(profile=>(!e.team_id||profile.team===e.team_id)&&profile.allowed(e));""",""" // Attendance scope is independent from an already-authorized diary read.
 // A temporary error must not erase valid diaries, but must never make an
 // unknown practice scope permissive. Access/auth failures still fail closed.
 const scopeReads287=coach103?[]:await Promise.all(sources.map(async src=>{
  try{return {src,profile:await practiceScope111(src.team,src.id,valid)};}
  catch(error){if(error?.isAccessError||error?.isKnownAuthError)throw error;return {src,profile:null};}
 }));
 const missingScopes287=scopeReads287.filter(r=>!r.profile).map(r=>r.src);
 const profiles=scopeReads287.map(r=>r.profile).filter(Boolean);
 const homeAllowed=e=>coach103||profiles.some(profile=>(e.team_id?profile.team===e.team_id:!missingScopes287.length)&&profile.allowed(e));""")
rep(""" const missingHomeSources224=[];
 if(!Array.isArray(published))""",""" const missingHomeSources224=[];
 if(missingScopes287.length)missingHomeSources224.push(['通う曜日・所属拠点','練習予定を再取得']);
 if(!Array.isArray(published))""")
rep("""  if(diaries.missing.length&&sources.length>1){""","""  if(missingScopes287.length&&sources.length>1){
   const failedTeams=[...new Set(missingScopes287.map(src=>src.team))].map(id=>teamNotesMembership052.find(m=>m.teams?.id===id)?.teams?.name||'所属チーム');
   const detail=scheduleElement037('p','通う曜日・所属拠点を取得できなかったチーム：'+failedTeams.join(' ／ '));
   detail.style.overflowWrap='anywhere';menus.append(detail);
  }
  if(diaries.missing.length&&sources.length>1){""")
rep('更新286','更新287')
p.write_text(x)
