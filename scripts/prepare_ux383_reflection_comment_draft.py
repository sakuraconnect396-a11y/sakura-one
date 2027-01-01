"""Review-only preservation of unsent coach reflection comments in memory."""
from pathlib import Path
from hashlib import sha256
import sys
root=Path(sys.argv[1]);index=root/'index.html';source=root/'reflection-app-242.mjs';target=root/'reflection-app-ux383.mjs'
def digest(p):return sha256(p.read_bytes()).hexdigest()
if digest(index)!='bfa7bdf9dcf852a40329ada8a5f6169b574d7f06fdddf4f410cfbc394d752da2' or digest(source)!='c16b20bb5f5198d53207a68d0e01ca1a765c9e17e17632f03acfef402179a76e' or target.exists():
 raise ValueError('Unexpected UX382 baseline or pinned reflection module')
def replace(x,a,b):
 if x.count(a)!=1:raise ValueError('Unexpected anchor '+a[:90])
 return x.replace(a,b)
x=index.read_text();m=source.read_text()
x=replace(x,"rankingSharePendingV1=new Map();reflectionFeedbackPending052=new Map();","rankingSharePendingV1=new Map();reflectionCommentDraftUx383=new Map();reflectionFeedbackPending052=new Map();")
x=replace(x,"let reflectionFeedbackPending052=new Map(),","let reflectionCommentDraftUx383=new Map(),reflectionFeedbackPending052=new Map(),")
x=replace(x,"import('./reflection-app-242.mjs')","import('./reflection-app-ux383.mjs')")
x=replace(x,"feedbackPending:reflectionFeedbackPending052,savePending:","feedbackPending:reflectionFeedbackPending052,feedbackDraftUx383:reflectionCommentDraftUx383,savePending:")
x=replace(x,"const generation=++membershipGeneration22,session=token,revision=authRevision,navigation=cloudUserNavigation49;clearSetup259();","const generation=++membershipGeneration22,session=token,revision=authRevision,navigation=cloudUserNavigation49;reflectionCommentDraftUx383=new Map();clearSetup259();")
m=replace(m," const parent=ctx.role==='parent';\n const doc=root.ownerDocument, msg=note(doc,parent?", """ const parent=ctx.role==='parent';
 const drafts=ctx.feedbackDraftUx383;
 const keyUx383=id=>JSON.stringify([ctx.team,ctx.athlete,id]);
 const forgetInputUx383=scope=>{if(coach)for(const input of scope.querySelectorAll('[data-reflection-draft-ux383]'))drafts.delete(input.dataset.reflectionDraftUx383);};
 const forgetScopeUx383=()=>{if(coach)for(const key of drafts.keys()){const [team,athlete]=JSON.parse(key);if(team===ctx.team&&athlete===ctx.athlete)drafts.delete(key);}};
 const doc=root.ownerDocument, msg=note(doc,parent?""")
m=replace(m,"   void renderHistory(root,ctx,valid,{coach,focusStatus:true});\n  })));","   forgetInputUx383(root);void renderHistory(root,ctx,valid,{coach,focusStatus:true});\n  })));")
m=replace(m,"   lastType=type.value;lastStatus=status.value;","   forgetInputUx383(entries);lastType=type.value;lastStatus=status.value;")
m=replace(m,"      body.replaceChildren(note(doc,denied?unavailable:", "      if(coach&&denied)drafts.delete(keyUx383(row.id));\n      body.replaceChildren(note(doc,denied?unavailable:")
m=replace(m,"     body.replaceChildren(note(doc,unavailable));return;","     if(coach)drafts.delete(keyUx383(row.id));body.replaceChildren(note(doc,unavailable));return;")
m=replace(m,"pending?'コメントの保存結果がまだ確認できません。読み直して内容をご確認ください。自動で再送しません。':'';","pending?'コメントの保存結果がまだ確認できません。読み直して内容をご確認ください。自動で再送しません。':coach&&drafts.has(pendingKey)?'未送信の入力を保持しています。':'';")
m=replace(m,"      const pending=pendingMap.get(pendingKey);\n      if(pending&&!pending.saving", """      const pending=pendingMap.get(pendingKey);
      if(coach&&input&&!pending){
       if(input.value.trim())drafts.set(pendingKey,input.value);
       else if(drafts.has(pendingKey))input.value=drafts.get(pendingKey);
      }
      if(pending&&!pending.saving""")
m=replace(m,"      comments.replaceChildren();info.textContent=e?.code==='42501'||e?.isAccessError===true?", """      if(coach&&(e?.code==='42501'||e?.isAccessError===true)){
       drafts.delete(pendingKey);if(input&&!pendingMap.has(pendingKey))input.value='';
      }
      comments.replaceChildren();info.textContent=e?.code==='42501'||e?.isAccessError===true?""")
m=replace(m,"allowed=config?.enabled===true&&config?.feedbackEnabled===true;}", "allowed=config?.enabled===true&&config?.feedbackEnabled===true;if(!allowed&&current())drafts.delete(pendingKey);}")
m=replace(m,"     catch(e){if(current())info.textContent=statusError(e);}\n    }\n    if(!current())return;", "     catch(e){if(current()){if(e?.code==='42501'||e?.isAccessError===true)drafts.delete(pendingKey);info.textContent=statusError(e);}}\n    }\n    if(!current())return;")
m=replace(m,"     const pending=pendingMap.get(pendingKey);if(pending)input.value=pending.body;\n     actions.append(labelled(doc,'コーチコメント',input));","""     const pending=pendingMap.get(pendingKey);if(pending)input.value=pending.body;
     input.dataset.reflectionDraftUx383=pendingKey;
     input.oninput=()=>{if(current()&&allowed&&!pendingMap.has(pendingKey)){
      if(input.value.trim())drafts.set(pendingKey,input.value);else drafts.delete(pendingKey);updateControls();
     }};
     actions.append(labelled(doc,'コーチコメント',input));""")
m=replace(m,"pendingMap.set(pendingKey,entry);updateControls();","pendingMap.set(pendingKey,entry);drafts.delete(pendingKey);updateControls();")
m=replace(m," }catch(e){if(viewingHistory()){\n  root.replaceChildren(el(doc,'p',guide),msg);"," }catch(e){if(viewingHistory()){\n  if(e?.code==='42501'||e?.isAccessError===true)forgetScopeUx383();\n  root.replaceChildren(el(doc,'p',guide),msg);")
m=replace(m,"ctx={...ctx,feedbackPending:ctx.feedbackPending??new Map(),savePending:","ctx={...ctx,feedbackPending:ctx.feedbackPending??new Map(),feedbackDraftUx383:ctx.feedbackDraftUx383??new Map(),savePending:")
index.write_text(x);target.write_text(m)
print(digest(index),digest(target))
