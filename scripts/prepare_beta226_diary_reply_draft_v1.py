"""Protect athlete diary reply drafts and ambiguous responses using existing comment readback contract."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='7fd5dc559ec7b4a55c2bcc5f0b57f4d0a32b3bde95584c0bea19a8d48a9d9056'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
rep("function appendFeedback040(root,team,athlete,logId,current,write=true,editable=true,optionalCoach=null){",
    "function appendFeedback040(root,team,athlete,logId,current,write=true,editable=true,optionalCoach=null,memberReply226=false){")
rep("""const filters={team_id:'eq.'+team,athlete_id:'eq.'+athlete,log_id:logId?'eq.'+logId:'is.null'};
 let generation=0;
 async function load(){
  const g=++generation;
  const active=()=>current()&&panel.open&&g===generation;""",
"""const filters={team_id:'eq.'+team,athlete_id:'eq.'+athlete,log_id:logId?'eq.'+logId:'is.null'};
 const replySession226=token,replyOwner226=uid,replyRevision226=authRevision,replyMembership226=membershipGeneration22;
 const replyScope226=()=>!memberReply226||(replySession226===token&&replyOwner226===uid&&replyRevision226===authRevision&&replyMembership226===membershipGeneration22&&teamNotesMembership052.some(m=>m.role==='athlete'&&m.teams?.id===team));
 const draftForm226=()=>body.querySelector('[data-member-reply226]');
 const draftBusy226=()=>memberReply226&&!!draftForm226()?.hasDraft226?.();
 const draftHint226=()=>{const hint=draftForm226()?.querySelector('[data-reply-hint226]');if(hint)hint.textContent='入力中の返信があります。送信結果の確認、または入力の取り消しをしてから操作してください。';};
 const changed226=()=>{if(optionalCoach)optionalCoach();if(memberReply226)root.dispatchEvent(new Event('input',{bubbles:true}));};
 if(memberReply226)panel.querySelector(':scope>summary').addEventListener('click',e=>{
  if(panel.open&&current()&&replyScope226()&&draftBusy226()){e.preventDefault();draftHint226();}
 });
 let generation=0;
 async function load(){
  if(memberReply226&&(!replyScope226()||draftBusy226())){if(replyScope226())draftHint226();return;}
  const g=++generation;
  const active=()=>current()&&replyScope226()&&panel.open&&g===generation;""")
rep("const read=scheduleButton037('既読にする',async()=>{\n      read.disabled=true;",
    "const read=scheduleButton037('既読にする',async()=>{\n      if(memberReply226&&(!active()||draftBusy226())){draftHint226();return;}\n      read.disabled=true;")
rep("if(own&&editable)card.append(scheduleButton037('コメントを編集',()=>{\n     if(card.querySelector('form'))return;",
    "if(own&&editable)card.append(scheduleButton037('コメントを編集',()=>{\n     if(memberReply226&&(!active()||draftBusy226())){draftHint226();return;}\n     if(card.querySelector('form'))return;")
rep("const composer=optionalCoach?scheduleElement037('div'):body;\n    const addComposer=()=>{\n     if(!optionalCoach){",
    "const composer=optionalCoach||memberReply226?scheduleElement037('div'):body;\n    const addComposer=()=>{\n     if(!optionalCoach&&!memberReply226){")
rep("const form=document.createElement('form');form.dataset.coachCommentV1='';form.className='schedule-editor037';\n     const label=developmentField038(['body','コーチのコメント（任意）','textarea',true,0,2000]),input=label.querySelector('textarea');",
    """const form=document.createElement('form');if(memberReply226)form.dataset.memberReply226='';else form.dataset.coachCommentV1='';form.className='schedule-editor037';
     const label=developmentField038(['body',memberReply226?'コメント・返信':'コーチのコメント（任意）','textarea',true,0,2000]),input=label.querySelector('textarea');""")
rep("cancel=scheduleElement037('button','コメントを書かない'),feedback=scheduleElement037('p');",
    "cancel=scheduleElement037('button',memberReply226?'入力を取り消す':'コメントを書かない'),feedback=scheduleElement037('p');")
rep("composer.append(form);optionalCoach();\n     let pending=null,busy=false;\n     const sync=()=>{send.disabled=busy||!!pending;input.disabled=busy||!!pending;check.disabled=cancel.disabled=busy;};\n     const finish=()=>{form.remove();optionalCoach();if(active())load();};\n     cancel.onclick=()=>{if(busy)return;form.remove();optionalCoach();if(active())load();};",
"""composer.append(form);
     const hint226=scheduleElement037('p');hint226.dataset.replyHint226='';hint226.setAttribute('role','status');
     if(memberReply226)form.append(hint226);
     let pending=null,busy=false;
     if(memberReply226)form.hasDraft226=()=>!!(busy||pending||input.value.trim());
     changed226();
     const sync=()=>{send.disabled=busy||!!pending;input.disabled=busy||!!pending;check.disabled=cancel.disabled=busy;changed226();};
     const finish=()=>{form.remove();changed226();if(active())load();};
     cancel.onclick=()=>{if(busy||memberReply226&&!active())return;
      if(memberReply226&&(pending||input.value.trim())&&!confirm(pending?'送信結果は未確認です。未確認の表示を閉じますか？ 再送は行いません。':'入力中の返信を取り消しますか？'))return;
      form.remove();changed226();if(active())load();
     };""")
rep("if(optionalCoach){body.append(composer);showWrite();}else addComposer();",
    "if(optionalCoach){body.append(composer);showWrite();}else {if(memberReply226)body.append(composer);addComposer();}")
rep("panel.ontoggle=()=>{if(optionalCoach&&body.querySelector('[data-coach-comment-v1]'))return;if(panel.open)load();else{generation++;body.replaceChildren();}};",
    "panel.ontoggle=()=>{if(optionalCoach&&body.querySelector('[data-coach-comment-v1]'))return;if(memberReply226&&draftBusy226()&&replyScope226()&&current())return;if(panel.open)load();else{generation++;body.replaceChildren();}};")
rep("appendFeedback040(item,team,athlete.id,row.id,()=>current()&&item.isConnected&&!section.hidden);",
    "appendFeedback040(item,team,athlete.id,row.id,()=>historyCurrent()&&item.isConnected,true,true,null,true);")
rep('更新225）','更新226）')
p.write_text(s)
