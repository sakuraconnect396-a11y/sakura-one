"""Beta163 -> 164: compact site admin, prevent stale cross-team location actions."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'dist/index.html';assert hashlib.sha256(p.read_bytes()).hexdigest()=='12c395292af7f95378d58e26571e759b77d431b520f6664161fe190cc779f38f'
s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a));s=s.replace(a,b)
replace('<section id="locationAdmin58"><h2>拠点管理</h2><p>各拠点の練習曜日を選んで保存してください。未設定の場合は全曜日を選べます。</p>','<details id="locationAdmin58"><summary><span>拠点管理</span><span id="locationCount164" aria-live="polite"></span></summary><div class="locationBody164"><p>拠点と練習曜日を設定します。曜日未設定の場合は全曜日を選べます。</p>')
replace('<p id="locationStatus58" role="status"></p><div id="locationRows58"></div></section>','<button type="button" id="locationReload164" class="soft">拠点情報を更新</button><p id="locationStatus58" role="status"></p><div id="locationRows58"></div></div></details>')
replace('function reset(){$(\'rankingMenuV1\').open=false;','function reset(){resetLocationAdmin164();$(\'rankingMenuV1\').open=false;')
replace("if(tab==='home')loadHome45();if(admin){loadLocations58();}","if(tab==='home')loadHome45();if(admin){ensureLocationAdmin164();}else $('locationAdmin58').open=false;")
replace("chooseCloudTab49('admin');$('locationAdmin58').scrollIntoView({block:'start'});","chooseCloudTab49('admin');$('locationAdmin58').open=true;ensureLocationAdmin164();$('locationAdmin58').scrollIntoView({block:'start'});")
replace("$('team21').onchange=()=>{closeHistorical139();","$('team21').onchange=()=>{resetLocationAdmin164();if($('manage45').dataset.cloudTab==='admin')ensureLocationAdmin164();closeHistorical139();")
replace("let locationRevision58=0;","""let locationRevision58=0,locationAdminState164=null;
function locationAdminCurrent164(team,session){return !!team&&!!session&&session===token&&team===$('team21').value&&teamNotesMembership052.some(m=>m.role==='coach'&&m.teams?.id===team);}
function resetLocationAdmin164(){
 locationRevision58++;locationAdminState164=null;$('locationAdmin58').open=false;$('locationRows58').replaceChildren();$('locationStatus58').textContent='';
 $('locationCount164').textContent='';$('locationName58').value='';$('locationReload164').disabled=false;
}
function ensureLocationAdmin164(){
 const team=$('team21').value,session=token;
 if(!locationAdminCurrent164(team,session))return;
 if(locationAdminState164?.team===team&&locationAdminState164?.session===session&&(locationAdminState164.ready||locationAdminState164.pending))return;
 loadLocations58();
}
""")
replace("form.append(days,save,scheduleButton037('未設定に戻す',()=>{for(const b of days.querySelectorAll('input'))b.checked=false;msg.textContent='保存すると曜日の指定を解除します。';}),msg);\n form.onchange=()=>msg.textContent='変更はまだ保存されていません。';","form.append(days,save,scheduleButton037('未設定に戻す',()=>{for(const b of days.querySelectorAll('input'))b.checked=false;form.dataset.unsaved164='true';msg.textContent='保存すると曜日の指定を解除します。';}),msg);\n form.onchange=()=>{form.dataset.unsaved164='true';msg.textContent='変更はまだ保存されていません。';};")
replace("row.practice_days=mask;msg.textContent='保存しました。'+siteText105(row);","row.practice_days=mask;delete form.dataset.unsaved164;msg.textContent='保存しました。'+siteText105(row);")
start=s.index('async function loadLocations58(changed=false)')
end=s.index('async function appendAthleteLocations58',start)
old=s[start:end]
assert "$('locationCreate58').onsubmit" in old
new="""async function loadLocations58(changed=false){
 const revision=++locationRevision58,team=$('team21').value,session=token,root=$('locationRows58'),status=$('locationStatus58'),count=$('locationCount164'),reload=$('locationReload164');
 if(!locationAdminCurrent164(team,session))return;
 const state={team,session,pending:true,ready:false};locationAdminState164=state;
 const current=()=>locationAdminCurrent164(team,session)&&revision===locationRevision58&&locationAdminState164===state;
 root.replaceChildren();status.textContent='取得中…';count.textContent='確認中';reload.disabled=true;
 try{
  const rows=await request('/rest/v1/team_locations?'+new URLSearchParams({team_id:'eq.'+team,select:'team_id,id,name,is_active,practice_days',order:'name.asc,id.asc'}));
  if(!current())return;
  if(!Array.isArray(rows)||rows.some(row=>row.team_id!==team||!row.id||typeof row.name!=='string'||typeof row.is_active!=='boolean')||new Set(rows.map(row=>row.id)).size!==rows.length)throw Error('Invalid location list');
  state.ready=true;
  if(changed)notifyLocations58(team,rows);
  count.textContent=rows.length+'拠点';status.textContent=rows.length?'':'拠点がまだありません。';
  for(const row of rows){
   const line=document.createElement('div');line.className='item locationCard164';
   const head=document.createElement('div');head.className='locationHead164';
   const name=document.createElement('strong');name.textContent=row.name;
   const badge=document.createElement('span');badge.className='locationBadge164';badge.dataset.active=String(row.is_active);badge.textContent=row.is_active?'利用中':'停止中';
   head.append(name,badge);
   const toggle=document.createElement('button');toggle.type='button';toggle.className='soft';toggle.textContent=row.is_active?'利用停止':'再開';
   toggle.onclick=async()=>{
    if(toggle.disabled||!current()||!line.isConnected)return;
    toggle.disabled=true;
    try{
     const result=await rowWrite039('team_locations',{team_id:'eq.'+team,id:'eq.'+row.id,is_active:'eq.'+String(row.is_active),select:'id,is_active'},{is_active:!row.is_active},'PATCH');
     if(!current()||!line.isConnected)return;
     if(result?.length!==1||result[0].id!==row.id||result[0].is_active!==!row.is_active){status.textContent='拠点の状態を確認できません。更新して確認してください。';return;}
     await loadLocations58(true);
    }catch(e){if(current())status.textContent='変更できません。通信・権限を確認してください。';}
    finally{if(current()&&line.isConnected)toggle.disabled=false;}
   };
   line.append(head,toggle);if(row.is_active)line.append(siteWeek105(row,team,session));root.append(line);
  }
 }catch(e){if(current()){count.textContent='未確認';status.textContent='拠点を取得できません。通信・権限を確認して更新してください。';}}
 finally{if(current()){state.pending=false;reload.disabled=false;}}
}
$('locationAdmin58').addEventListener('toggle',()=>{if($('locationAdmin58').open)ensureLocationAdmin164();});
$('locationReload164').onclick=()=>{
 if($('locationRows58').querySelector('[data-unsaved164]')&&!confirm('保存していない練習曜日があります。読み直しますか？'))return;
 loadLocations58();
};
$('locationCreate58').onsubmit=async e=>{
 e.preventDefault();const team=$('team21').value,session=token,name=$('locationName58').value.trim(),button=e.target.querySelector('button');
 if(!name||button.disabled||!locationAdminCurrent164(team,session))return;
 button.disabled=true;
 try{await request('/rest/v1/team_locations',{method:'POST',body:JSON.stringify({team_id:team,name})});if(!locationAdminCurrent164(team,session))return;$('locationName58').value='';await loadLocations58(true);}
 catch(err){if(locationAdminCurrent164(team,session))$('locationStatus58').textContent='追加できません。通信・権限を確認してください。';}
 finally{button.disabled=false;}
};
"""
s=s[:start]+new+s[end:]
replace('</head>',"""<style id="locationAdmin164Style">
#cloud20 #account20 #locationAdmin58{padding:0;overflow:hidden}
#cloud20 #account20 #locationAdmin58>summary{display:flex;align-items:center;gap:8px;justify-content:space-between;min-height:44px;padding:14px;font-weight:750;color:#84244b;background:#fae9f1;list-style:none}
#cloud20 #account20 #locationAdmin58>summary::-webkit-details-marker{display:none}
#locationAdmin58>summary:before{content:'▸';font-size:.9em}
#locationAdmin58[open]>summary:before{content:'▾'}
#locationAdmin58>summary>span:first-child{flex:1}
#locationCount164:not(:empty){font-size:.82rem;border-radius:999px;padding:3px 8px;background:#fff6fa;color:#84244b;white-space:nowrap}
#locationAdmin58 .locationBody164{padding:10px;min-width:0}
#locationAdmin58 .locationHead164{display:flex;align-items:center;justify-content:space-between;gap:8px}
#locationAdmin58 .locationHead164 strong{overflow-wrap:anywhere;min-width:0}
#locationAdmin58 .locationBadge164{font-size:.82rem;padding:3px 8px;border-radius:999px;white-space:nowrap;background:#e2f4e9;color:#176648}
#locationAdmin58 .locationBadge164[data-active=false]{background:#fff0d6;color:#865408}
#cloud20 #account20 #locationRows58 .site105 label:has(:checked){background-color:#fbdce9;color:#84244b;border-color:#bd236a;font-weight:700}
#cloud20 #account20 #seasonSchedule037 .week90 fieldset label:has(:checked){background-color:#fbdce9;color:#84244b;border-color:#bd236a;font-weight:700}
</style></head>""")
replace('更新163','更新164');p.write_text(s)
