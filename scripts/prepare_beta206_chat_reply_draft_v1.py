"""β205 -> β206: scoped, in-session unsent reply text, never recipient stamps."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);p=root/'index.html';old=root/'chat-scoped-foreground-171.mjs'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='99784a931a26999cb11128b3c52649fc17fa957521c10ce4e5212c437ffba932'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='3a45871ef438edbeff00d78598be8f1629ab4bd3ee3dc64516127255de2adece'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:110],s.count(a))
 s=s.replace(a,b)
rep('（更新205）','（更新206）')
rep("const scopedChatRetryV1=new Map();","const scopedChatRetryV1=new Map();let scopedReplyDrafts206=new Map();")
rep("scopedChatRetryV1.clear();","scopedChatRetryV1.clear();scopedReplyDrafts206=new Map();")
rep("import('./chat-scoped-foreground-171.mjs')","import('./chat-scoped-foreground-206.mjs')")
rep("pending:scopedChatRetryV1,onUnreadChange:","pending:scopedChatRetryV1,replyDrafts206:scopedReplyDrafts206,onUnreadChange:")
p.write_text(s)
s=old.read_text()
rep("pending=new Map(),onUnreadChange=", "pending=new Map(),replyDrafts206=new Map(),onUnreadChange=")
rep(""" const roleFor=id=>['coach','athlete','parent'].find(role=>membership().some(x=>x.teams.id===id&&x.role===role));
 for(const m""",""" const roleFor=id=>['coach','athlete','parent'].find(role=>membership().some(x=>x.teams.id===id&&x.role===role));
 // Drafts are owned externally by the signed-in page, cleared at reset,
 // and never stored in web storage or sent to the server.
 for(const [key,draft] of replyDrafts206)if(roleFor(draft.team)!==draft.role)replyDrafts206.delete(key);
 const denied206=err=>err?.isAccessError||err?.code==='42501';
 for(const m""")
rep("""  focusInboxCurrent=null;frame.replaceChildren();if(!session||!role){frame.append('利用できる所属がありません。');return;}
  frame.append""","""  focusInboxCurrent=null;frame.replaceChildren();if(!session||!role){frame.append('利用できる所属がありません。');return;}
  const scopeDrafts206=()=>[...replyDrafts206].filter(([,d])=>d.team===team&&d.role===role);
  function clearScopedDrafts206(kind=null){for(const [key,d] of scopeDrafts206())if(!kind||d.kind===kind)replyDrafts206.delete(key);}
  const draftKey206=(row,kind)=>JSON.stringify([team,role,row.id,kind]);
  const signature206=row=>JSON.stringify([row.id,row.created_at,row.scope,row.author_role,row.author_label??null,row.target_label??null,row.body,row.mine,row.reply_to??null,!!row.withdrawn]);
  frame.append""")
rep("""  catch{if(current()){
    const retry=button('チャットを読み直す');""","""  catch(err){if(current()){
    if(denied206(err))clearScopedDrafts206();
    const retry=button('チャットを読み直す');""")
rep("    direct=value;\n    if(settingUncertain)", "    direct=value;if(value===false)clearScopedDrafts206('reply');\n    if(settingUncertain)")
rep("""   }catch{if(current()){direct=null;if(role==='coach')settingPanel.open=true;settingFeedback.textContent='設定を確認できません。""","""   }catch(err){if(current()){direct=null;if(denied206(err))clearScopedDrafts206('reply');if(role==='coach')settingPanel.open=true;settingFeedback.textContent='設定を確認できません。""")
rep("""  const unreadStatus=live(),readStatus=live(),markPage=""","""  const draftInfo206=live();draftInfo206.hidden=true;
  function paintDraftInfo206(){
   const unseen=scopeDrafts206().filter(([,d])=>!displayed.has(d.row));
   if(!lookahead)for(const [key] of unseen)replyDrafts206.delete(key);
   draftInfo206.hidden=!lookahead||!unseen.length;
   draftInfo206.textContent=draftInfo206.hidden?'':'以前の連絡に未送信の返信が'+unseen.length+'件あります。「以前の連絡を表示」で確認できます。';
  }
  const unreadStatus=live(),readStatus=live(),markPage=""")
rep("if(!append){inbox.replaceChildren();inboxControls.clear();","if(!append){draftInfo206.hidden=true;draftInfo206.textContent='';inbox.replaceChildren();inboxControls.clear();")
rep("""    try{await ready(team);}catch{
     if(visible()){
      const retry=button('チャットを読み直す');""","""    try{await ready(team);}catch(err){
     if(visible()){
      if(denied206(err))clearScopedDrafts206();
      const retry=button('チャットを読み直す');""")
rep("""     if(role!=='coach'&&direct===true&&row.can_reply===true&&!row.mine&&row.author_role==='coach'&&!row.reply_to){""","""     const allowReply206=role!=='coach'&&row.can_reply===true&&!row.mine&&row.author_role==='coach'&&!row.reply_to&&!row.withdrawn;
     const allowGroup206=row.can_group_reply===true&&groupScope(row.scope)&&!row.reply_to&&!row.withdrawn;
     for(const [kind,eligible] of [['reply',allowReply206&&direct!==false],['group',allowGroup206]]){
      const key=draftKey206(row,kind),saved=replyDrafts206.get(key);
      if(saved&&(!eligible||saved.signature!==signature206(row))){
       replyDrafts206.delete(key);
       card.append(el('small',eligible?'元の連絡が変わったため、未送信の返信は復元していません。':'返信の利用条件が変わったため、未送信の返信は復元していません。'));
      }
     }
     function attachReplyDraft206(kind,details,entry,form){
      const key=draftKey206(row,kind),signature=signature206(row),note=live();note.hidden=true;form.append(note);
      const saved=replyDrafts206.get(key);
      if(saved&&saved.signature===signature){entry.value=saved.body;details.open=true;}
      const paint=()=>{note.hidden=!replyDrafts206.has(key);note.textContent=note.hidden?'':'未送信の返信です。';};
      const remember=()=>{
       if(!current()||!card.isConnected)return;
       const body=entry.value;
       if(bodyValid(body.trim()))replyDrafts206.set(key,{team,role,row:row.id,kind,signature,body});
       else replyDrafts206.delete(key);
       paint();
      };
      entry.addEventListener('input',remember);paint();
      return {
       clear(){replyDrafts206.delete(key);paint();},
       restore(body){
        // Only a definite audience conflict, never an uncertain transmission.
        // Do not replace a newer draft after navigation.
        if(getSession()===session&&roleFor(team)===role&&!replyDrafts206.has(key)&&bodyValid(body))
         replyDrafts206.set(key,{team,role,row:row.id,kind,signature,body});
        if(current()&&card.isConnected)paint();
       }
      };
     }
     if(allowReply206&&direct===true){""")
rep("""       entry.disabled=submit.disabled=true;feedback.textContent='送信中…';""","""       draft206.clear();entry.disabled=submit.disabled=true;feedback.textContent='送信中…';""")
rep("""      form.append(entry,submit,feedback);details.append(summary,form);card.append(details);inboxControls.add(()=>{if(card.isConnected)submit.disabled=blocked();});submit.disabled=blocked();""","""      const draft206=attachReplyDraft206('reply',details,entry,form);
      form.append(entry,submit,feedback);details.append(summary,form);card.append(details);inboxControls.add(()=>{if(card.isConnected)submit.disabled=blocked();});submit.disabled=blocked();""")
rep("     if(row.can_group_reply===true&&groupScope(row.scope)&&!row.reply_to){","     if(allowGroup206){")
rep("""      send.type='submit';inboxControls.add(()=>{if(card.isConnected)controls();});controls();entry.oninput=controls;""","""      const draft206=attachReplyDraft206('group',details,entry,form);
      send.type='submit';inboxControls.add(()=>{if(card.isConnected)controls();});controls();entry.oninput=controls;""")
rep("""       const turn=revision;
       busy=true;controls();feedback.textContent='送信中…';""","""       const turn=revision;
       draft206.clear();busy=true;controls();feedback.textContent='送信中…';""")
rep("""        if(err?.code==='40001')clearAttempt(key,attempt);
        if(!alive()||turn!==revision)return;""","""        if(err?.code==='40001'){clearAttempt(key,attempt);draft206.restore(body);}
        if(!alive()||turn!==revision)return;""")
rep("""    cursor=visibleRows.at(-1)??tail;older.hidden=rows.length<=30;
    try{""","""    cursor=visibleRows.at(-1)??tail;older.hidden=rows.length<=30;paintDraftInfo206();
    try{""")
rep("""   }catch{if(visible()){inbox.replaceChildren();inboxControls.clear();""","""   }catch(err){if(visible()){if(denied206(err))clearScopedDrafts206();draftInfo206.hidden=true;draftInfo206.textContent='';inbox.replaceChildren();inboxControls.clear();""")
rep("history.append(historyTop,unreadStatus,readActions,readStatus,status,inbox,older);","history.append(historyTop,unreadStatus,readActions,readStatus,status,draftInfo206,inbox,older);")
(root/'chat-scoped-foreground-206.mjs').write_text(s)
