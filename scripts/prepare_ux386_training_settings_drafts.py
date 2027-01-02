"""Review only: retain unsaved edits on authorized training-setting rows."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='4758544cea6035eff23d89bf84b324c7afc9b5c2a89e65bb8b4217e9281e7bf1':
 raise ValueError('Unexpected UX385 baseline; review integration first')
x=p.read_text()
def change(a,b):
 global x
 if x.count(a)!=1:raise ValueError('Unexpected training settings anchor: '+a[:100])
 x=x.replace(a,b)
change('let settingsGeneration38=0;\nfunction clearTrainingSettings38(){\n  settingsGeneration38++;', '''let settingsGeneration38=0;
let settingsDraftUx386=new Map(),settingsWriteUx386=null,settingsScopeUx386=null;
function clearTrainingDraftsUx386(){
  settingsDraftUx386=new Map();settingsScopeUx386=null;settingsWriteUx386=null;
}
function trainingSettingsDeniedUx386(error){
  if(!error?.isAccessError&&!error?.isKnownAuthError)return false;
  clearTrainingDraftsUx386();
  $('trainingSettingsRows38').replaceChildren();
  $('trainingSettingsForm38').reset();
  for(const control of $('trainingSettingsForm38').querySelectorAll('input,select,button'))control.disabled=false;
  $('durationAdd88').hidden=true;
  return true;
}
function clearTrainingSettings38(){
  settingsGeneration38++;clearTrainingDraftsUx386();''')
change('''  const team=$('team21').value, session=token, generation=++settingsGeneration38;
  if(!session||!team||$('athletes21').hidden)return;
  const current=()=>generation===settingsGeneration38&&session===token&&team===$('team21').value;''','''  const team=$('team21').value,session=token;
  if(!session||!team||$('athletes21').hidden)return;
  if(settingsScopeUx386?.session!==session||settingsScopeUx386?.team!==team){
    clearTrainingDraftsUx386();settingsScopeUx386={session,team};
  }
  if(settingsWriteUx386)return;
  const generation=++settingsGeneration38, draftMap=settingsDraftUx386;
  const current=()=>generation===settingsGeneration38&&session===token&&team===$('team21').value&&draftMap===settingsDraftUx386;''')
change('''    $('durationAdd88').hidden=results[1].some(durationMetric88);
    results.forEach((rows,i)=>{''','''    $('durationAdd88').hidden=results[1].some(durationMetric88);
    const permitted=new Set(),conflicts=new Set();
    function showDraftStatus(){
      const message='設定を取得しました。'+(draftMap.size?' 未保存入力 '+draftMap.size+'件（'+(conflicts.size?'変更競合あり。各項目を確認してください。':'入力を保持しています。')+'）':'');
      if(status.textContent!==message)status.textContent=message;
    }
    function updateDraftStatus(){if(current()&&!settingsWriteUx386&&status.textContent.startsWith('設定を取得しました。'))showDraftStatus();}
    results.forEach((rows,i)=>{''')
change('''        const save=document.createElement('button');save.type='button';save.className='soft';save.textContent='変更を保存';
        save.onclick=async()=>{
          if(!current()||!label.value.trim()||!Number.isInteger(Number(order.value)))return;
          save.disabled=true;
          try{
            await request('/rest/v1/'+settingsTables38[i]+'?'+new URLSearchParams({team_id:'eq.'+team,id:'eq.'+row.id}),{method:'PATCH',body:JSON.stringify({label:label.value.trim(),sort_order:Number(order.value),active:active.checked,...(i?{event_scope:parseEventScope43(scope.value)}:{})})});
            if(current())await loadTrainingSettings38();
          }catch(e){if(current())status.textContent='保存できませんでした。'+e.message;}
          finally{save.disabled=false;}
        };
        line.append(label,order,caption);
        if(i)line.append(document.createTextNode(' 単位：'+row.unit),scope);
        line.append(save);root.append(line);''','''        const save=document.createElement('button');save.type='button';save.className='soft';save.textContent='変更を保存';
        const key=i+':'+row.id, canDraft=row.team_id===team&&typeof row.id==='string';
        const inputs=i?[label,order,active,scope]:[label,order,active];
        const values=()=>[label.value,order.value,active.checked,i?scope.value:''];
        const original=values(),signature=JSON.stringify([original,i?row.unit:null]);
        const draft=canDraft?draftMap.get(key):null;
        if(canDraft)permitted.add(key);
        const warning=document.createElement('div');warning.hidden=true;warning.setAttribute('role','status');
        warning.style.cssText='padding:8px;border:1px solid #d9ad65;border-radius:8px;overflow-wrap:anywhere';
        let conflict=false;
        if(draft){
          if(draft.base===signature){
            [label.value,order.value,active.checked]=draft.values;
            if(i)scope.value=draft.values[3];
          }else if(JSON.stringify(draft.values)===JSON.stringify(original)){
            draftMap.delete(key);
          }else{
            conflict=true;conflicts.add(key);save.disabled=true;warning.hidden=false;
            const caption=document.createElement('p');caption.textContent='設定が別の操作で変更されています。取得した最新値と、下の未保存入力を確認してから改めて編集してください。';
            const old=document.createElement('p');old.style.whiteSpace='pre-wrap';old.textContent='未保存：'+draft.values[0]+' ／ 表示順 '+draft.values[1]+' ／ '+(draft.values[2]?'表示する':'表示しない')+(i?' ／ 対象種目 '+(draft.values[3]||'全種目'):'');
            const discard=document.createElement('button');discard.type='button';discard.className='soft';discard.textContent='未保存入力を破棄';
            discard.onclick=()=>{if(!current())return;draftMap.delete(key);conflicts.delete(key);conflict=false;warning.hidden=true;save.disabled=false;updateDraftStatus();};
            warning.append(caption,old,discard);
          }
        }
        function remember(){
          if(!current()||!canDraft)return;
          const edited=values();
          if(conflict){conflicts.delete(key);conflict=false;warning.hidden=true;save.disabled=false;}
          if(JSON.stringify(edited)===JSON.stringify(original))draftMap.delete(key);
          else draftMap.set(key,{base:signature,values:edited});
          updateDraftStatus();
        }
        for(const input of inputs)input.addEventListener('input',remember);
        save.onclick=async()=>{
          if(!current()||conflict||settingsWriteUx386||!label.value.trim()||!Number.isInteger(Number(order.value)))return;
          const lock={};settingsWriteUx386=lock;save.disabled=true;
          for(const input of inputs)input.disabled=true;
          status.textContent='保存中…';
          try{
            await request('/rest/v1/'+settingsTables38[i]+'?'+new URLSearchParams({team_id:'eq.'+team,id:'eq.'+row.id}),{method:'PATCH',body:JSON.stringify({label:label.value.trim(),sort_order:Number(order.value),active:active.checked,...(i?{event_scope:parseEventScope43(scope.value)}:{})})});
            if(current()){draftMap.delete(key);settingsWriteUx386=null;await loadTrainingSettings38();}
          }catch(e){if(current()){trainingSettingsDeniedUx386(e);status.textContent='保存できませんでした。'+e.message;}}
          finally{
            if(settingsWriteUx386===lock)settingsWriteUx386=null;
            if(current()){save.disabled=false;for(const input of inputs)input.disabled=false;}
          }
        };
        line.append(label,order,caption);
        if(i)line.append(document.createTextNode(' 単位：'+row.unit),scope);
        line.append(save,warning);root.append(line);''')
change('''    status.textContent='設定を取得しました。';
  }catch(e){if(current())status.textContent='設定を取得できませんでした。'+e.message;}
}
$('reloadTrainingSettings38').onclick=loadTrainingSettings38;''','''    for(const key of draftMap.keys())if(!permitted.has(key))draftMap.delete(key);
    showDraftStatus();
  }catch(e){if(current()){trainingSettingsDeniedUx386(e);status.textContent='設定を取得できませんでした。'+e.message+(draftMap===settingsDraftUx386&&draftMap.size?' 未保存入力は再取得後に確認できます。':'');}}
}
$('reloadTrainingSettings38').onclick=loadTrainingSettings38;''')
change('''$('durationAdd88').onclick=()=>{
 $('trainingSettingType38')''','''$('durationAdd88').onclick=()=>{
 if(settingsWriteUx386)return;
 $('trainingSettingType38')''')
change('''  if(!session||!team||!settingsTables38.includes(table)||!label||(table===settingsTables38[1]&&!unit))return;
  const button=ev.currentTarget.querySelector('button[type="submit"]');button.disabled=true;
  const current=()=>session===token&&team===$('team21').value&&generation===settingsGeneration38;
  try{
    await request('/rest/v1/'+table,{method:'POST',body:JSON.stringify({team_id:team,label,...(table===settingsTables38[1]?{unit}:{})})});
    if(current()){$('trainingSettingsForm38').reset();await loadTrainingSettings38();}
  }catch(e){if(current())$('trainingSettingsStatus38').textContent='追加できませんでした。'+e.message;}
  finally{button.disabled=false;}''','''  if(!session||!team||settingsWriteUx386||!settingsTables38.includes(table)||!label||(table===settingsTables38[1]&&!unit))return;
  const form=ev.currentTarget,controls=Array.from(form.querySelectorAll('input,select,button'));
  const lock={};settingsWriteUx386=lock;for(const control of controls)control.disabled=true;
  const current=()=>session===token&&team===$('team21').value&&generation===settingsGeneration38;
  try{
    await request('/rest/v1/'+table,{method:'POST',body:JSON.stringify({team_id:team,label,...(table===settingsTables38[1]?{unit}:{})})});
    if(current()){form.reset();for(const control of controls)control.disabled=false;settingsWriteUx386=null;await loadTrainingSettings38();}
  }catch(e){if(current()){trainingSettingsDeniedUx386(e);$('trainingSettingsStatus38').textContent='追加できませんでした。'+e.message;}}
  finally{if(settingsWriteUx386===lock){settingsWriteUx386=null;for(const control of controls)control.disabled=false;}}''')
# clear resets reused new form controls after a scope switch while pending.
change("  $('trainingSettingsForm38').reset();\n  $('trainingSettingsStatus38').textContent='';","  $('trainingSettingsForm38').reset();\n  for(const control of $('trainingSettingsForm38').querySelectorAll('input,select,button'))control.disabled=false;\n  $('trainingSettingsStatus38').textContent='';")
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
