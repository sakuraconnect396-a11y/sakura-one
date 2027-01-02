"""Review only: preserve unsaved coach roster inputs on edit/reload."""
from pathlib import Path
import sys,hashlib
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='c72977a9803d3faeac3bcf9d8cf7d2dd01ce52a690e31d49a9d20613a35edac1':raise ValueError('Unexpected UX370 baseline')
s=p.read_text()
def patch(old,new):
 global s
 if s.count(old)!=1:raise ValueError('Ambiguous roster edit anchor')
 s=s.replace(old,new,1)
patch('let registrationOpen158=false;', '''let registrationOpen158=false;
let rosterDraftBaseUx371=null;
function rosterDraftSnapshotUx371(){
 return JSON.stringify([$('name21').value,$('competitionCategory70').value,selectedAthleteGrade157(),$('event21').value,$('athleteEventCustom157').value,$('state21').value]);
}
function rosterDraftDirtyUx371(){
 return rosterDraftBaseUx371!==null&&rosterDraftSnapshotUx371()!==rosterDraftBaseUx371;
}
function rosterDiscardUx371(){
 return !rosterDraftDirtyUx371()||confirm('保存していない選手情報があります。入力を破棄しますか？');
}''')
patch("$('cancel21').hidden=true;setRegistrationOpen158(false);athleteWriteControlsV1();","$('cancel21').hidden=true;setRegistrationOpen158(false);athleteWriteControlsV1();rosterDraftBaseUx371=rosterDraftSnapshotUx371();")
patch("""        if(!current()||athleteWriteV1)return;
        $('writeStatus21').textContent='';editing=athlete.id;editingStatus142=athlete.status;""","""        if(!current()||athleteWriteV1)return;
        if(editing===athlete.id&&rosterDraftDirtyUx371()){
          setRegistrationOpen158(true);$('form21').scrollIntoView({block:'start'});return;
        }
        if(!rosterDiscardUx371())return;
        $('writeStatus21').textContent='';editing=athlete.id;editingStatus142=athlete.status;""")
patch("$('cancel21').hidden=false;\n        setRegistrationOpen158(true);","$('cancel21').hidden=false;rosterDraftBaseUx371=rosterDraftSnapshotUx371();\n        setRegistrationOpen158(true);")
patch("$('refresh21').onclick=()=>{clear21();load21()};","$('refresh21').onclick=()=>{if(athleteWriteV1||!rosterDiscardUx371())return;clear21();load21()};")
p.write_text(s)
print(hashlib.sha256(p.read_bytes()).hexdigest())
