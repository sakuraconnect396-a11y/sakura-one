"""Beta131 -> 132: coach record tab review/correction only, no new diary."""
import hashlib,sys
from pathlib import Path
dist=Path(sys.argv[1])/'dist';index=dist/'index.html';sw=dist/'sw.js'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(index)=='027d1d7c02314d10d2715301d37be580ea0748dfa4f1eba02fc7bfb53dd8bc09'
assert digest(sw)=='089dbfb5093471197996a5a77452781e5ec84c26e2c1c8fdb0cf64009fcfc363'
s=index.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
start=s.index('<form id="diaryForm39">');end=s.index('</details>',start)
s=s[:start]+'''<p>選手本人が記入した日誌を確認します。必要な場合だけ、既存の記録を修正できます。</p>
<label>選手<select id="diaryAthlete39" aria-label="日誌を確認する選手" disabled></select></label>
<p id="diaryStatus39" role="status"></p>
<div id="diaryHistory132"></div>
<button type="button" class="soft" id="diaryRosterRetry132" hidden>選手一覧を再取得</button>
'''+s[end:]
replace('選手と日付を選んで練習内容を入力','選手を選んで日誌・感想を確認（必要な場合は訂正）')
replace('#diary39 #diarySave39{min-height:48px;width:100%;margin:10px 0}', '''#diary39 #diaryAthlete39,#diary39 #diaryRosterRetry132{min-height:44px;width:100%}
#diaryHistory132 .coach-diary-history-card-v1 button{min-height:44px;max-width:100%;overflow-wrap:anywhere}
#diaryHistory132 .coach-diary-history-card-v1 time{display:block;font-weight:750;margin-bottom:4px}
#diaryHistory132 .coach-diary-history-card-v1{min-width:0;overflow-wrap:anywhere}
#diaryHistory132 .coach-diary-history-card-v1 input{max-width:100%;box-sizing:border-box}''')
replace(" const session=token,view={revision:0};\n const attached=()=>session===token&&generation===epoch&&team===$('team21').value&&root.isConnected&&root.individualHistoryV1===view;\n const current=()=>attached()&&root.parentElement.open&&!root.closest('[hidden]')&&$('manage45').dataset.cloudTab==='admin';", """ const session=token,view={revision:0},recordMode=root.id==='diaryHistory132';
 const attached=()=>session===token&&generation===(recordMode?diaryGeneration39:epoch)&&team===$('team21').value&&root.isConnected&&root.individualHistoryV1===view&&(!recordMode||$('diaryAthlete39').value===athlete.id);
 const current=()=>attached()&&root.parentElement.open&&!root.closest('[hidden]')&&$('manage45').dataset.cloudTab===(recordMode?'records':'admin');""")
replace("root.append(planned,condition,history);","if(recordMode)root.append(history);else root.append(planned,condition,history);")
replace(" const plans=request('/rest/v1/training_targets?'", " const plans=recordMode?Promise.resolve():request('/rest/v1/training_targets?'")
replace(" const sync=()=>{refresh.disabled=more.disabled=busy||editing();};"," const sync=()=>{refresh.disabled=more.disabled=busy||editing();if(recordMode&&attached())$('diaryAthlete39').disabled=editing();};")
replace(" await Promise.all([plans,loadHistory(),loadCondition65(condition,team,athlete,current,()=>view.revision)]);"," await Promise.all([plans,loadHistory(),recordMode?Promise.resolve():loadCondition65(condition,team,athlete,current,()=>view.revision)]);")
start=s.index('let diaryGeneration39=0;');end=s.index('\nfunction parseEventScope43',start)
s=s[:start]+'''let diaryGeneration39=0,diaryRoster132=[];
function clearDiary39(){
 diaryGeneration39++;diaryRoster132=[];$('diary39').open=false;
 const root=$('diaryHistory132');root.replaceChildren();root.individualHistoryV1=null;
 const picker=$('diaryAthlete39');picker.replaceChildren();picker.disabled=true;
 $('diaryStatus39').textContent='';$('diaryRosterRetry132').hidden=true;
}
function canReviewDiary132(){
 const team=$('team21').value;
 return !!token&&!!team&&teamNotesMembership052.some(m=>m.role==='coach'&&m.teams?.id===team)&&$('diary39').open&&$('manage45').dataset.cloudTab==='records';
}
async function loadDiary39(){
 if(!canReviewDiary132())return;
 const team=$('team21').value,session=token,generation=++diaryGeneration39,picker=$('diaryAthlete39'),status=$('diaryStatus39'),root=$('diaryHistory132');
 const current=()=>generation===diaryGeneration39&&team===$('team21').value&&session===token&&canReviewDiary132();
 root.replaceChildren();root.individualHistoryV1=null;diaryRoster132=[];picker.replaceChildren();picker.disabled=true;$('diaryRosterRetry132').hidden=true;
 status.textContent='選手一覧を取得中…';
 try{
  const rows=await scheduleRows037('athletes',{team_id:'eq.'+team,status:'eq.active',select:'id,name,event,grade,status',order:'name.asc,id.asc'},current);
  if(!current())return;
  if(!Array.isArray(rows)||rows.some(a=>!a?.id||typeof a.name!=='string'||a.status!=='active')||new Set(rows.map(a=>a.id)).size!==rows.length)throw Error('選手一覧を確認できません。');
  diaryRoster132=rows;
  picker.add(new Option('選手を選択',''));for(const a of rows)picker.add(new Option([a.name,a.grade,a.event].filter(Boolean).join(' ／ '),a.id));
  picker.disabled=!rows.length;status.textContent=rows.length?'選手を選ぶと、記入済みの日誌が表示されます。':'在籍選手がいません。';
 }catch(e){if(current()){status.textContent='選手一覧を取得できませんでした。';$('diaryRosterRetry132').hidden=false;}}
}
$('diaryAthlete39').onchange=()=>{
 const root=$('diaryHistory132'),picker=$('diaryAthlete39');
 if(!canReviewDiary132()||root.querySelector('[data-coach-correction-v1],[data-coach-comment-v1]'))return;
 const a=diaryRoster132.find(a=>a.id===picker.value);
 root.individualHistoryV1=null;root.replaceChildren();
 if(a)void loadIndividual54(root,$('team21').value,a,diaryGeneration39);
};
$('diaryRosterRetry132').onclick=loadDiary39;
$('diary39').addEventListener('toggle',()=>{
 const root=$('diaryHistory132');
 if($('diary39').open){
  if(root.querySelector('[data-coach-correction-v1],[data-coach-comment-v1]')&&canReviewDiary132())return;
  void loadDiary39();
 }else if(root.querySelector('[data-coach-correction-v1],[data-coach-comment-v1]'))root.individualHistoryV1?.pause();
 else{diaryGeneration39++;diaryRoster132=[];root.individualHistoryV1=null;root.replaceChildren();$('diaryAthlete39').replaceChildren();$('diaryAthlete39').disabled=true;$('diaryStatus39').textContent='';$('diaryRosterRetry132').hidden=true;}
});
''' +s[end:]
replace(" if(tab==='records')$('rankingMenuV1').open=true;"," if(tab==='records')$('rankingMenuV1').open=true;\n else if($('diary39').open)$('diary39').open=false;")
# Remove dead style selectors for removed new-entry controls.
replace('#rankingForm41 input[type=date],#rankingForm41 select,#rankingForm41 fieldset,#diaryForm39 input[type=date],#diaryForm39 textarea,#diaryForm39 select','#rankingForm41 input[type=date],#rankingForm41 select,#rankingForm41 fieldset,#diaryAthlete39')
replace('#rankingForm41 input[type=date],#diaryForm39 input[type=date]','#rankingForm41 input[type=date]')
# Existing log-specific feedback is separate from the diary text. Reuse its
# author-based edit authorization and existing notification flow.
replace("function appendFeedback040(root,team,athlete,logId,current,write=true,editable=true){","function appendFeedback040(root,team,athlete,logId,current,write=true,editable=true,optionalCoach=null){")
replace("replaceHealthDetail040(panel,logId?'指導コメント・返信':'相談・確認依頼')","replaceHealthDetail040(panel,logId?(optionalCoach?'コメントを書く・確認（任意）':'コーチのコメント・返信'):'相談・確認依頼')")
replace("   if(write)developmentForm038(body,[['body',logId?'コメント・返信':'相談・確認内容','textarea',true,0,2000]],async raw=>{\n    await developmentWrite038('staff_feedback_040',{team_id:team,athlete_id:athlete,log_id:logId,body:raw.body.trim()});if(active())load();\n   },logId?'コメントを送信':'相談・返信を送信');",'''   if(write){
    const composer=optionalCoach?scheduleElement037('div'):body;
    const addComposer=()=>{
     if(!optionalCoach){
      developmentForm038(composer,[['body',logId?'コメント・返信':'相談・確認内容','textarea',true,0,2000]],async raw=>{
       if(!active()||!raw.body.trim())return;
       await developmentWrite038('staff_feedback_040',{team_id:team,athlete_id:athlete,log_id:logId,body:raw.body.trim()});if(active())load();
      },logId?'コメントを送信':'相談・返信を送信');return;
     }
     const form=document.createElement('form');form.dataset.coachCommentV1='';form.className='schedule-editor037';
     const label=developmentField038(['body','コーチのコメント（任意）','textarea',true,0,2000]),input=label.querySelector('textarea');
     const send=scheduleElement037('button','コメントを送信'),check=scheduleElement037('button','送信結果を確認'),cancel=scheduleElement037('button','コメントを書かない'),feedback=scheduleElement037('p');
     send.type='submit';send.className='primary';check.type=cancel.type='button';check.hidden=true;feedback.setAttribute('role','status');form.append(label,send,check,cancel,feedback);composer.append(form);optionalCoach();
     let pending=null,busy=false;
     const sync=()=>{send.disabled=busy||!!pending;input.disabled=busy||!!pending;check.disabled=cancel.disabled=busy;};
     const finish=()=>{form.remove();optionalCoach();if(active())load();};
     cancel.onclick=()=>{if(busy)return;form.remove();optionalCoach();if(active())load();};
     form.onsubmit=async e=>{
      e.preventDefault();if(!active()||busy||pending||!input.value.trim())return;
      pending={body:input.value.trim(),ids:new Set(rows.filter(r=>r.author===uid).map(r=>r.id))};busy=true;sync();
      try{await developmentWrite038('staff_feedback_040',{team_id:team,athlete_id:athlete,log_id:logId,body:pending.body});finish();}
      catch(err){if(form.isConnected){if(err?.isAccessError){pending=null;feedback.textContent='コメントを送信できません。チームと担当者の権限を確認してください。';}
       else{check.hidden=false;feedback.textContent='送信結果を確認できません。再送せず、送信結果を確認してください。';}}}
      finally{busy=false;sync();}
     };
     check.onclick=async()=>{
      if(!active()||busy||!pending)return;busy=true;sync();
      try{
       const now=await scheduleRows037('staff_feedback_040',{...filters,select:'id,author,body,created_at,edited_at,feedback_receipts_040(reader,read_at)',order:'created_at,id'},active);
       if(!active())return;
       const matches=now.filter(r=>r.author===uid&&r.body===pending.body&&!pending.ids.has(r.id));
       if(matches.length===1){finish();return;}
       feedback.textContent='送信結果を確定できません。コメント一覧を確認してから必要な場合だけ入力してください。';
      }catch{if(active())feedback.textContent='送信結果を再取得できませんでした。';}
      finally{busy=false;sync();}
     };
    };
    const showWrite=()=>composer.append(scheduleButton037('コメントを書く',()=>{composer.replaceChildren();addComposer();}));
    if(optionalCoach){body.append(composer);showWrite();}else addComposer();
   }''')
replace("    appendCorrection55(item,row,team,athlete,()=>current()&&!busy&&item.isConnected,refreshAfterSave,{attached,revision:()=>view.revision,canEdit:()=>!busy&&!editing(),changed:sync,denied});","    appendCorrection55(item,row,team,athlete,()=>current()&&!busy&&item.isConnected,refreshAfterSave,{attached,revision:()=>view.revision,canEdit:()=>!busy&&!editing(),changed:sync,denied});\n    if(recordMode)appendFeedback040(item,team,athlete.id,row.id,()=>current()&&!busy&&item.isConnected,true,true,sync);")
replace(" const seen=new Set(),editing=()=>!!list.querySelector('[data-coach-correction-v1]');"," const seen=new Set(),editing=()=>!!list.querySelector('[data-coach-correction-v1],[data-coach-comment-v1]');")
replace(" panel.ontoggle=()=>{if(panel.open)load();else{generation++;body.replaceChildren();}};\n}\nfunction appendStaffPermissions040"," panel.ontoggle=()=>{if(optionalCoach&&body.querySelector('[data-coach-comment-v1]'))return;if(panel.open)load();else{generation++;body.replaceChildren();}};\n}\nfunction appendStaffPermissions040")
replace('β版 0.52（更新131）','β版 0.52（更新132）')
w=sw.read_text();assert w.count('ui131')==1
index.write_text(s);sw.write_text(w.replace('ui131','ui132'))
print(digest(index),digest(sw))
