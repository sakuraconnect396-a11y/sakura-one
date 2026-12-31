"""Review only: don't publish a competition before its roster has loaded."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if hashlib.sha256(raw).hexdigest()!='685a34c022d86c579008560ae6d1073d6637bd8caf3d1636d453557dca310da9':
 raise ValueError('Unexpected UX362 baseline')
s=raw.decode()
def replace(old,new):
 global s
 if s.count(old)!=1:raise ValueError('Ambiguous legacy roster anchor: '+old[:60])
 s=s.replace(old,new,1)
replace("legacyRosterRoot186.append(legacyRoster186.box,legacyRecovery186);", """const legacyRosterStatusUx363=scheduleElement037('p'),legacyRosterRetryUx363=scheduleButton037('出場選手を再取得',()=>void legacyLoadRoster186());
legacyRosterStatusUx363.setAttribute('role','status');legacyRosterStatusUx363.dataset.legacyRosterStatusUx363='';legacyRosterStatusUx363.style.cssText='font-size:.95rem;line-height:1.5;overflow-wrap:anywhere';legacyRosterStatusUx363.hidden=true;
legacyRosterRetryUx363.style.cssText='min-height:44px;font-size:.95rem;line-height:1.4;white-space:normal;max-width:100%;overflow-wrap:anywhere';legacyRosterRetryUx363.hidden=true;
legacyRosterRoot186.append(legacyRosterStatusUx363,legacyRosterRetryUx363,legacyRoster186.box,legacyRecovery186);""")
replace("let legacyRosterTeam186='',legacyRosterSession186=null,legacyRosterGeneration186=0,legacyLoaded186=false;", """let legacyRosterTeam186='',legacyRosterSession186=null,legacyRosterGeneration186=0,legacyLoaded186=false;
const legacyRosterReadyUx363=(team,session)=>legacyLoaded186&&legacyRosterTeam186===team&&legacyRosterSession186===session;
function setLegacyRosterStatusUx363(message,retry=false){
 legacyRosterStatusUx363.textContent=message;legacyRosterStatusUx363.hidden=!message;
 legacyRosterRetryUx363.hidden=!retry;
 legacyRoster186.box.inert=!!message;
 legacyRoster186.box.hidden=!!message;
 if(!message&&$('eventStatus47').textContent==='出場選手の一覧を確認してから大会を登録してください。')$('eventStatus47').textContent='';
}""")
replace(" if(legacyLoaded186&&legacyRosterSession186===session&&legacyRosterTeam186===team)return;\n legacyRosterTeam186=team;legacyRosterSession186=session;legacyLoaded186=false;legacyRoster186.setRoster([]);", """ if(legacyRosterReadyUx363(team,session)){setLegacyRosterStatusUx363('');return;}
 legacyRosterTeam186=team;legacyRosterSession186=session;legacyLoaded186=false;legacyRoster186.setRoster([]);
 setLegacyRosterStatusUx363('出場選手の一覧を確認中です。確認後に大会を登録できます。');""")
replace("  if(!valid())return;legacyRoster186.setRoster(list);legacyLoaded186=true;\n }catch{if(valid())$('eventStatus47').textContent='出場選手を取得できませんでした。大会・練習予定を開き直してください。';}", """  if(!valid())return;legacyRoster186.setRoster(list);legacyLoaded186=true;setLegacyRosterStatusUx363('');
 }catch{if(valid())setLegacyRosterStatusUx363('出場選手を取得できませんでした。入力はそのままです。選手一覧を再取得してください。',true);}""")
replace("function legacyRosterLoadedReset186(){legacyLoaded186=false;legacyRosterGeneration186++;legacyRoster186.setRoster([]);legacyRecovery186.replaceChildren();legacyRecovery186.hidden=true;}", """function legacyRosterLoadedReset186(){legacyLoaded186=false;legacyRosterGeneration186++;legacyRoster186.setRoster([]);legacyRecovery186.replaceChildren();legacyRecovery186.hidden=true;setLegacyRosterStatusUx363('');}""")
replace(" const selected186=kind==='competition'&&legacyLoaded186&&legacyRosterTeam186===team&&legacyRosterSession186===session?legacyRoster186.selected():[];", """ // An unconfirmed roster is not an intentional empty selection. Preserve
 // the user's typed title/date and do not write a team event prematurely.
 if(kind==='competition'&&!legacyRosterReadyUx363(team,session)){
  msg.textContent='出場選手の一覧を確認してから大会を登録してください。';
  if(!legacyRosterStatusUx363.hidden)legacyRosterStatusUx363.scrollIntoView({block:'center'});
  return;
 }
 const selected186=kind==='competition'?legacyRoster186.selected():[];""")
p.write_bytes(s.encode())
print(hashlib.sha256(p.read_bytes()).hexdigest())
