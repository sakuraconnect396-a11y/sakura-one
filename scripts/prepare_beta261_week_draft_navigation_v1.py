"""Beta260 -> beta261: protect the currently edited weekly setup from silent navigation discard."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='d953ba629b07a53cadb13bc4ec1b621ea07bae4deebe14feda120574a3d47e51'
h=p.read_text()
def rep(a,b):
 global h
 assert h.count(a)==1,(a[:100],h.count(a))
 h=h.replace(a,b)
rep('（更新260）','（更新261）')
rep('function chooseCloudTab49(tab){\n', '''// Weekly settings have no autosave. Only an actual changed form needs a
// discard confirmation; logout and authoritative scope loss still clear it.
function weekDraftForm261(root=$('seasonSchedule037')){
 return [...root.querySelectorAll('.week90 form')].find(form=>form.weekDraft261?.());
}
function confirmWeekDiscard261(root){
 const form=weekDraftForm261(root);
 if(!form)return true;
 if(!confirm('通い方・曜日に未保存の変更があります。入力を破棄して移動しますか？'))return false;
 form.discardWeekDraft261?.();return true;
}
function chooseCloudTab49(tab){
 if($('manage45').dataset.cloudTab==='schedule'&&!$('seasonSchedule037').hidden){
  if(tab==='schedule'&&weekDraftForm261())return;
  if(tab!=='schedule'&&!confirmWeekDiscard261())return;
 }
''')
rep('  form.append(days,save,feedback);\n  panel.append(form,scheduleButton037(\'曜日と出欠を再取得\',load),', '''  const unsaved=scheduleElement037('small','変更はまだ保存されていません。');unsaved.dataset.weekDraft261='';unsaved.hidden=true;unsaved.style.color='#931c38';unsaved.setAttribute('role','status');
  form.append(days,save,feedback,unsaved);
  const snapshot261=()=>JSON.stringify([course.select.value,ageSupported?age.select.value:'',[...days.querySelectorAll(':checked')].reduce((m,b)=>m|Number(b.value),0)]);
  let original261=snapshot261();
  form.weekDraft261=()=>form.isConnected&&turn===version&&!pending185()&&original261!==snapshot261();
  const paintDraft261=()=>{unsaved.hidden=!form.weekDraft261();};
  form.discardWeekDraft261=()=>{original261=snapshot261();paintDraft261();};
  form.addEventListener('change',paintDraft261);form.addEventListener('input',paintDraft261);
  panel.append(form,scheduleButton037('曜日と出欠を再取得',()=>{if(confirmWeekDiscard261(panel))load();}),''')
rep("    restore.remove();feedback.textContent='送信前の選択に戻しました。", "    restore.remove();paintDraft261();feedback.textContent='送信前の選択に戻しました。")
rep("   form.inert=true;lockWeek185();feedback.textContent='保存中…';", "   form.inert=true;lockWeek185();paintDraft261();feedback.textContent='保存中…';")
rep("  let loadingTeam202=null;", "  let loadingTeam202=null,selectedTeam261=teamControl.select.value;")
rep("   loadingTeam202=team;\n   const view=document.createElement('div');work.replaceChildren(view);", "   loadingTeam202=team;selectedTeam261=team;\n   const view=document.createElement('div');work.replaceChildren(view);")
rep("  teamControl.select.onchange=()=>{\n   delete panel.raceIntent202", "  teamControl.select.onchange=()=>{\n   if(!confirmWeekDiscard261(work)){teamControl.select.value=selectedTeam261;return;}\n   delete panel.raceIntent202")
rep(" person.select.onchange=()=>{\n  delete $('seasonSchedule037').setupIntent259", " let selectedPerson261=person.select.value;\n person.select.onchange=()=>{\n  if(!coach&&!confirmWeekDiscard261(view)){person.select.value=selectedPerson261;return;}\n  selectedPerson261=person.select.value;\n  delete $('seasonSchedule037').setupIntent259")
# Inline config has not been saved yet; a home shortcut that re-enters the
# schedule is safe only after prior explicit navigation/discard. No change to
# auth, RLS, API data, pending receipts or scopes.
p.write_text(h)
print(hashlib.sha256(p.read_bytes()).hexdigest())
