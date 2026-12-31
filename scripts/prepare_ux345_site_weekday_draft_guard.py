"""Review-only UI safeguard for unsaved location weekday edits."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='7a6ce46ad14a9ea9c5d9cb9e3e5e32d38051e1bcfefe3c6267d27c1579a55697':
 raise ValueError('Unexpected UX344 baseline; review integration first')
x=raw.decode()
def one(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor',a[:120],x.count(a)))
 x=x.replace(a,b,1)
one("let locationRevision58=0,locationAdminState164=null;", """let locationRevision58=0,locationAdminState164=null;
// A create or toggle refreshes every card. Do not silently discard a weekday
// edit in a different card, or allow editing during that destructive redraw.
function locationGuardMessageUx345(){
 const root=$('locationRows58');
 if(root.querySelector('.site105[inert]'))return '練習曜日を保存中です。保存結果をご確認ください。';
 if(root.querySelector('[data-unsaved164]'))return '未保存の練習曜日があります。先に保存するか、拠点情報を更新して入力を破棄してください。';
 return '';
}
function refreshLocationGuardUx345(){
 const status=$('locationStatus58');
 if(!status.hasAttribute('data-weekday-guard-ux345'))return;
 const message=locationGuardMessageUx345();status.textContent=message;
 if(!message)delete status.dataset.weekdayGuardUx345;
}
function guardLocationMutationUx345(){
 const message=locationGuardMessageUx345();if(!message)return true;
 const status=$('locationStatus58');status.dataset.weekdayGuardUx345='';status.textContent=message;
 status.tabIndex=-1;status.focus({preventScroll:true});status.scrollIntoView({block:'nearest'});
 return false;
}
function lockLocationMutationUx345(state,locked){
 if(locationAdminState164!==state||!locationAdminCurrent164(state.team,state.session))return;
 state.mutating=locked;$('locationRows58').inert=locked;$('locationReload164').disabled=locked;
 $('locationCreate58').querySelector('button[type=submit]').disabled=locked;$('locationName58').disabled=locked;
}""")
one(" $('locationCount164').textContent='';$('locationName58').value='';$('locationReload164').disabled=false;",
""" $('locationCount164').textContent='';$('locationName58').value='';$('locationReload164').disabled=false;
 $('locationRows58').inert=false;delete $('locationStatus58').dataset.weekdayGuardUx345;
 $('locationCreate58').querySelector('button[type=submit]').disabled=false;$('locationName58').disabled=false;""")
one(""" form.append(days,save,scheduleButton037('未設定に戻す',()=>{for(const b of days.querySelectorAll('input'))b.checked=false;form.dataset.unsaved164='true';msg.textContent='保存すると曜日の指定を解除します。';}),msg);
 form.onchange=()=>{form.dataset.unsaved164='true';msg.textContent='変更はまだ保存されていません。';};
 form.onsubmit=async e=>{
  e.preventDefault();if(save.disabled||session!==token||team!==$('team21').value)return;
  const mask=[...days.querySelectorAll(':checked')].reduce((m,b)=>m|Number(b.value),0)||null;""",
""" const selectedMaskUx345=()=>[...days.querySelectorAll(':checked')].reduce((m,b)=>m|Number(b.value),0)||null;
 const changedUx345=(reset=false)=>{
  const dirty=selectedMaskUx345()!==(row.practice_days||null);form.toggleAttribute('data-unsaved164',dirty);
  if(dirty)form.dataset.unsaved164='true';
  msg.textContent=dirty?(reset?'保存すると曜日の指定を解除します。':'変更はまだ保存されていません。'):'登録済みの曜日と同じです。';
  refreshLocationGuardUx345();
 };
 form.append(days,save,scheduleButton037('未設定に戻す',()=>{if(form.inert||locationAdminState164?.mutating)return;for(const b of days.querySelectorAll('input'))b.checked=false;changedUx345(true);}),msg);
 form.onchange=()=>changedUx345();
 form.onsubmit=async e=>{
  e.preventDefault();if(save.disabled||session!==token||team!==$('team21').value||!form.isConnected||locationAdminState164?.mutating||locationAdminState164?.pending)return;
  const mask=selectedMaskUx345();""")
one("  finally{save.disabled=false;form.inert=false;}\n };\n return form;\n}\nasync function loadLocations58",
"""  finally{save.disabled=false;form.inert=false;if(form.isConnected)refreshLocationGuardUx345();}
 };
 return form;
}
async function loadLocations58""")
one(" root.replaceChildren();status.textContent='取得中…';count.textContent='確認中';reload.disabled=true;",
""" root.replaceChildren();delete status.dataset.weekdayGuardUx345;status.textContent='取得中…';count.textContent='確認中';lockLocationMutationUx345(state,true);""")
one("""    if(toggle.disabled||!current()||!line.isConnected)return;
    toggle.disabled=true;""",
"""    if(toggle.disabled||!current()||!line.isConnected||state.mutating||state.pending||!guardLocationMutationUx345())return;
    toggle.disabled=true;lockLocationMutationUx345(state,true);""")
one("    finally{if(current()&&line.isConnected)toggle.disabled=false;}",
"""    finally{if(current()&&line.isConnected){toggle.disabled=false;lockLocationMutationUx345(state,false);}}""")
one(" finally{if(current()){state.pending=false;reload.disabled=false;}}\n}\n$('locationAdmin58')",
""" finally{if(current()){state.pending=false;lockLocationMutationUx345(state,false);}}
}
$('locationAdmin58')""")
one("""$('locationReload164').onclick=()=>{
 if($('locationRows58').querySelector('[data-unsaved164]')&&!confirm('保存していない練習曜日があります。読み直しますか？'))return;
 loadLocations58();
};""",
"""$('locationReload164').onclick=()=>{
 if(locationAdminState164?.mutating||locationAdminState164?.pending)return;
 if($('locationRows58').querySelector('.site105[inert]')){guardLocationMutationUx345();return;}
 if($('locationRows58').querySelector('[data-unsaved164]')&&!confirm('保存していない練習曜日があります。読み直しますか？'))return;
 loadLocations58();
};""")
one(""" e.preventDefault();const team=$('team21').value,session=token,name=$('locationName58').value.trim(),button=e.target.querySelector('button');
 if(!name||button.disabled||!locationAdminCurrent164(team,session))return;
 button.disabled=true;
 try{await request('/rest/v1/team_locations',{method:'POST',body:JSON.stringify({team_id:team,name})});if(!locationAdminCurrent164(team,session))return;$('locationName58').value='';await loadLocations58(true);}
 catch(err){if(locationAdminCurrent164(team,session))$('locationStatus58').textContent='追加できません。通信・権限を確認してください。';}
 finally{button.disabled=false;}""",
""" e.preventDefault();const team=$('team21').value,session=token,name=$('locationName58').value.trim(),button=e.target.querySelector('button'),state=locationAdminState164;
 const currentUx345=()=>locationAdminCurrent164(team,session)&&locationAdminState164===state&&state?.team===team&&state?.session===session;
 if(!name||button.disabled||!currentUx345()||state.mutating||state.pending||!guardLocationMutationUx345())return;
 lockLocationMutationUx345(state,true);
 try{await request('/rest/v1/team_locations',{method:'POST',body:JSON.stringify({team_id:team,name})});if(!currentUx345())return;$('locationName58').value='';await loadLocations58(true);}
 catch(err){if(currentUx345())$('locationStatus58').textContent='追加できません。通信・権限を確認してください。';}
 finally{if(currentUx345())lockLocationMutationUx345(state,false);}""")
one('#locationAdmin58 .locationBody164{padding:10px;min-width:0}', '#locationAdmin58 .locationBody164{padding:10px;min-width:0}\n#locationStatus58[data-weekday-guard-ux345]{font-size:1rem;line-height:1.45;font-weight:650;color:#74440c;background:#fff4dc;border:1px solid #dec48c;border-radius:8px;padding:8px;overflow-wrap:anywhere}')
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
