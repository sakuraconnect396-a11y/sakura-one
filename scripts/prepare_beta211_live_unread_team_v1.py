"""β210 -> β211: explicit team choices when already-mounted chat misses unread."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);p=root/'index.html';old=root/'chat-scoped-foreground-207.mjs'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='f95e410df3b18f6f7027f6b6dbf8c7def161f8d5eec734d22c6c44e3b1a4b33c'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='aa84397324405421af1fe000df9e48c22bc8df0cd06eeb08da0adb6255c478b1'
page=p.read_text().replace('（更新210）','（更新211）').replace('chat-scoped-foreground-207.mjs','chat-scoped-foreground-211.mjs')
s=old.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep("const historyHeading=el('h4','受信・送信履歴');historyHeading.tabIndex=-1;let jumpPending=focusUnread,jumpBudget=2,loadOlderForUnread=false,lastUnread=null;",
"""const historyHeading=el('h4','受信・送信履歴');historyHeading.tabIndex=-1;let jumpPending=focusUnread,jumpBudget=2,loadOlderForUnread=false,lastUnread=null;
  const unreadChoices211=el('section'),choiceStatus211=live(),choiceButtons211=el('div');
  unreadChoices211.className='unreadTeamChoices211 scoped-chat-card-v1';unreadChoices211.hidden=true;
  unreadChoices211.append(choiceStatus211,choiceButtons211);choiceButtons211.style.cssText='display:grid;gap:8px';
  let choiceTurn211=0,seekOther211=false;
  async function offerUnreadTeams211(){
   const turn=++choiceTurn211,valid=()=>current()&&turn===choiceTurn211&&unreadChoices211.isConnected;
   if(!valid())return;
   const options=[...teams.options].filter(opt=>roleFor(opt.value));
   const visible=[...options.filter(o=>o.value===team),...options.filter(o=>o.value!==team)].slice(0,8).map(opt=>({id:opt.value,role:roleFor(opt.value),
    label:membership().find(m=>m.teams.id===opt.value)?.teams.name||opt.textContent}));
   unreadChoices211.hidden=false;choiceButtons211.replaceChildren();choiceStatus211.textContent='未読のあるチームを確認しています…';
   const counts=await Promise.all(visible.map(async entry=>{
    const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),4500);
    try{
     const result=await request('/rest/v1/rpc/get_chat_unread_v1',{method:'POST',body:JSON.stringify({p_team:entry.id,p_ids:[]}),signal:controller.signal});
     if(!Number.isInteger(result?.count)||result.count<0||result.count>1000||
        !Array.isArray(result.unread_ids)||result.unread_ids.length||!Array.isArray(result.visible_ids)||result.visible_ids.length)throw Error();
     return {...entry,count:result.count};
    }catch{return {...entry,count:null};}finally{clearTimeout(timer);}
   }));
   if(!valid())return;
   const eligible=counts.filter(entry=>roleFor(entry.id)===entry.role&&Array.from(teams.options).some(o=>o.value===entry.id));
   for(const entry of eligible.filter(e=>e.count>0)){
    const count=entry.count===1000?'1,000件以上':entry.count+'件';
    const b=button(entry.id===team?'このチームの最新の未読を確認（'+count+'）':entry.label+'（未読 '+count+'）');
    b.dataset.unreadTeam211=entry.id;b.style.minHeight='44px';
    b.onclick=()=>{
     if(!valid()||roleFor(entry.id)!==entry.role||!Array.from(teams.options).some(o=>o.value===entry.id))return;
     if(entry.id===team){
      if(readBusy||inboxLoading){choiceStatus211.textContent='確認中です。少し待ってから押してください。';return;}
      ++choiceTurn211;unreadChoices211.hidden=true;seekOther211=false;jumpPending=true;jumpBudget=2;refresh.click();
     }else{++choiceTurn211;teams.value=entry.id;open('',true);}
    };
    choiceButtons211.append(b);
   }
   const partial=options.length>visible.length||eligible.length!==counts.length||eligible.some(e=>e.count===null);
   choiceStatus211.textContent=(choiceButtons211.children.length?'確認時点の未読があります。確認するチームを選んでください。':partial?'未読のあるチームを確認できませんでした。':'確認時点では未読の連絡はありません。')+
    (partial?' 一部のチームは確認できませんでした。チーム欄から選んでご確認ください。':'');
  }""")
rep("""   if(revealUnread())return;
   if(inboxLoading){jumpPending=true;return;}
   revealHistory();
   if(lastUnread>0&&!older.hidden&&!readBusy){jumpPending=true;jumpBudget=2;loadInbox(true);}
""","""   ++choiceTurn211;unreadChoices211.hidden=true;choiceButtons211.replaceChildren();seekOther211=false;
   if(revealUnread())return;
   seekOther211=true;
   if(inboxLoading){jumpPending=true;return;}
   revealHistory();
   if(lastUnread>0&&!older.hidden&&!readBusy){jumpPending=true;jumpBudget=2;loadInbox(true);return;}
   seekOther211=false;offerUnreadTeams211();
""")
rep("if(revealUnread()){jumpPending=false;return;}","if(revealUnread()){jumpPending=false;seekOther211=false;return;}")
rep("""   if(result.count>0)noticeLine.textContent='未読はさらに以前の連絡にある場合があります。「以前の連絡を表示」で確認できます。';
""","""   if(result.count>0)noticeLine.textContent='未読はさらに以前の連絡にある場合があります。「以前の連絡を表示」で確認できます。';
   if(seekOther211){seekOther211=false;offerUnreadTeams211();}
""")
rep("refresh.onclick=async()=>{if(readBusy)return;showPending();", "refresh.onclick=async()=>{if(readBusy)return;++choiceTurn211;unreadChoices211.hidden=true;choiceButtons211.replaceChildren();showPending();")
rep("history.append(historyTop,unreadStatus,readActions,readStatus,status,draftInfo206,inbox,older);","history.append(historyTop,unreadChoices211,unreadStatus,readActions,readStatus,status,draftInfo206,inbox,older);")
(root/'chat-scoped-foreground-211.mjs').write_text(s)
p.write_text(page)
