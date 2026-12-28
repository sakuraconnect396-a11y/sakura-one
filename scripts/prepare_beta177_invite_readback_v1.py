"""Beta 176 -> 177; explicit read-only invite recovery, never re-submit automatically."""
import hashlib, sys
from pathlib import Path
p=Path(sys.argv[1]);s=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='4f7e349b6a5232e5d5e6d3777f6156c0af44086ed32eb4f14d7bea81b7bf903f'
def replace(old,new):
 global s
 assert s.count(old)==1, old[:80]
 s=s.replace(old,new)
replace('（更新176）','（更新177）')
replace('<p id="joinStatus22" role="status"></p>', '<p id="joinStatus22" role="status"></p><button type="button" class="soft" id="joinReadback177" hidden style="min-height:44px;width:100%">参加状況を確認する</button>')
replace("$('joinStatus22').textContent='';epoch++", "$('joinStatus22').textContent='';clearJoinReadback177();epoch++")
replace("$('join22').onsubmit=async event=>{", '''// The invite RPC can commit even when its response never reaches the device.
// The recovery button re-reads current membership and linked children; it does
// not accept an invite again or claim that a particular code was consumed.
function clearJoinReadback177(){
 const button=$('joinReadback177');button.hidden=true;button.disabled=false;button.dataset.mode='';delete button.dataset.lock;button.textContent='参加状況を確認する';
}
function showJoinReadback177(mode,lock=false){
 const button=$('joinReadback177');button.hidden=false;button.dataset.mode=mode;button.dataset.lock=String(lock);button.textContent=mode==='home'?'ホームで確認する':'参加状況を確認する';
}
$('joinReadback177').onclick=async()=>{
 const action=$('joinReadback177'),submit=$('join22').querySelector('button');
 if(!token||action.hidden||action.disabled||(submit.disabled&&action.dataset.lock!=='true'))return;
 if(action.dataset.mode==='home'){chooseCloudTab49('home');return;}
 if(action.dataset.mode!=='check')return;
 const session=token,revision=authRevision,navigation=cloudUserNavigation49;
 const current=()=>session===token&&revision===authRevision;
 action.disabled=true;submit.disabled=true;
 $('joinStatus22').textContent='参加状況を確認しています…';
 try{
  if(!await membership22()||!current())return;
  if(cloudUserNavigation49===navigation)showHome45(true);
  if(teamNotesMembership052.length){
   $('joinStatus22').textContent=teamNotesMembership052.some(row=>row.role==='parent')?'参加中のチーム・お子さんの表示を更新しました。ホームで確認してください。招待された選手やチームが表示されない場合は、コーチにご確認ください。':'参加中のチームの表示を更新しました。ホームで確認してください。招待されたチームが表示されない場合は、コーチにご確認ください。';
   showJoinReadback177('home');
  }else{
   $('joinStatus22').textContent='参加中のチームはまだありません。コードを確認して再度参加するか、コーチにご相談ください。';
   clearJoinReadback177();
  }
 }catch{
  if(current()){$('joinStatus22').textContent='参加状況を確認できませんでした。通信を確認して、もう一度参加状況を確認してください。';showJoinReadback177('check',true);}
 }finally{if(current()){action.disabled=false;submit.disabled=action.dataset.lock==='true';}}
};
$('join22').onsubmit=async event=>{''')
replace("  button.disabled=true;\n  $('joinStatus22').textContent='参加を確認中です。", "  clearJoinReadback177();\n  button.disabled=true;\n  $('joinStatus22').textContent='参加を確認中です。")
replace("      if(current())showHome45(true);\n    }catch{\n      if(current())$('joinStatus22').textContent='チームに参加しました。所属一覧を更新できなかったため、再ログインしてください。';\n    }\n  }catch(error){\n    if(current())$('joinStatus22').textContent='参加を確認できませんでした（'+error.message+'）。通信状態と招待コードを確認してください。発行から7日を過ぎた場合や使用済みの場合は、コーチに再発行を依頼してください。';", """      if(current()){showHome45(true);showJoinReadback177('home');}
    }catch{
      if(current()){$('joinStatus22').textContent='チームに参加しました。所属一覧を更新できなかったため、参加状況を確認してください。';showJoinReadback177('check',true);}
    }
  }catch(error){
    if(current()){
      $('joinStatus22').textContent='参加を確認できませんでした（'+error.message+'）。通信エラーの場合、すでに参加できていることがあります。コードを再送する前に参加状況を確認してください。コードが期限切れの場合はコーチにご相談ください。';
      const rejected=error.isAccessError||['P0001','23505','22023','22P02'].includes(error.code);
      showJoinReadback177('check',!rejected);
    }""")
replace("  }finally{\n    if(current())button.disabled=false;\n  }\n};\n// Single-select grade", "  }finally{\n    if(current())button.disabled=$('joinReadback177').dataset.lock==='true';\n  }\n};\n// Single-select grade")
p.write_text(s)
