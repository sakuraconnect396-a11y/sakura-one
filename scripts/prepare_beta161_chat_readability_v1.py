"""Beta160 -> 161: compact chat settings and readable compose/inbox for each role."""
from pathlib import Path
import hashlib,sys
dist=Path(sys.argv[1])/'dist';p=dist/'index.html';m=dist/'chat-scoped-foreground-v1.mjs'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='478ee644a9a187d732d15174666ad04059dae6318318179a5d6f10db8383e2f0'
assert hashlib.sha256(m.read_bytes()).hexdigest()=='c61800a9846667dfa33e8c85b004422b6ed5ff6ed62286968e14271149466d99'
s=m.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:80],s.count(a));s=s.replace(a,b)
replace("root.classList.add('scoped-chat-live-v1');root.replaceChildren(el('h3','チームチャット'),el('p','コーチからの連絡と返信です。選手向けと保護者向けの連絡は分けて表示します。以前の全体チャットは下の履歴で確認できます。'),teamLabel,frame);","""const header=el('header'),hint=el('small','選手・保護者それぞれへの連絡と返信');header.className='chatTitle161';header.append(el('h3','チームチャット'),hint);
 root.classList.add('scoped-chat-live-v1','chatReadable161');root.replaceChildren(header,teamLabel,frame);""")
replace("  const settingPanel=el('section'),settingStatus=live(),settingHelp=el('p'),settingFeedback=live();\n  settingPanel.className='scoped-chat-card-v1';","""  const settingPanel=el(role==='coach'?'details':'section'),settingStatus=live(),settingHelp=el('small'),settingFeedback=live();
  const settingBadge=el('span','確認中'),settingSummary=el('summary');
  settingPanel.className='scoped-chat-card-v1 chatSetting161';settingBadge.className='chatSettingBadge161';settingBadge.setAttribute('aria-live','polite');
  if(role==='coach'){settingSummary.append(el('strong','個別連絡の設定'),settingBadge);settingPanel.append(settingSummary);}
  else settingPanel.classList.add('chatSettingReader161');""")
replace("""  settingPanel.append(el('h4',role==='coach'?'個別連絡の設定':'個別返信'),settingStatus,settingHelp);
  if(role==='coach'){
   const label=el('label','このチームの個別連絡');label.append(settingSelect);
   settingPanel.append(label,settingSave);
  }
  if(role==='coach')settingPanel.append(settingReload,settingFeedback);""","""  if(role==='coach'){
   const body=el('div'),label=el('label','このチームの個別連絡'),actions=el('div');label.append(settingSelect);
   body.className='chatSettingBody161';actions.className='chatSettingActions161';
   body.append(settingHelp,label);actions.append(settingSave,settingReload);body.append(actions,settingStatus,settingFeedback);settingPanel.append(body);
  }else settingPanel.append(settingStatus,settingHelp);""")
replace("""   settingStatus.textContent=direct===null?'現在の設定：確認できていません':direct?'現在の設定：ON（個別連絡あり）':'現在の設定：OFF（個別連絡なし）';
   settingHelp.textContent='ONにするとコーチから選手・保護者への個別連絡と、送信元コーチへの個別返信を利用できます。選手同士・保護者同士の個別チャットはできません。役割別グループ返信は別の設定です。';
   if(role!=='coach')settingHelp.textContent=direct===false?'個別返信はチームの設定で利用できません。グループ返信は、コーチが許可した連絡で利用できます。':direct===true?'コーチが送った連絡に個別返信できます。グループ返信はコーチが許可した連絡のみです。':'個別返信の利用状況を確認できません。設定を確認してください。';""","""   settingBadge.textContent=direct===null?(settingBusy?'確認中':'未確認'):(direct?'ON':'OFF');
   settingBadge.dataset.state=direct===null?'unknown':direct?'on':'off';
   settingStatus.textContent=direct===null?'現在の設定：確認できていません':direct?'現在の設定：ON（個別連絡あり）':'現在の設定：OFF（個別連絡なし）';
   settingHelp.textContent='コーチと選手・保護者の個別連絡を許可します。選手同士・保護者同士の個別チャットは不可。グループ返信は連絡ごとに設定します。';
   if(role!=='coach')settingHelp.textContent=direct===false?'個別返信は利用できません。許可されたグループ返信は利用できます。':direct===true?'コーチに個別返信できます。グループ返信は許可された連絡のみ。':'個別返信の状態を確認できません。チャットを更新してください。';
   // No repeated status line when the badge is already visible; errors remain visible.
   if(role==='coach')settingStatus.hidden=direct!==null;
   if(role==='coach'&&(settingUncertain||settingConflict))settingPanel.open=true;""")
replace("}catch{if(current()){direct=null;settingFeedback.textContent='設定を確認できません。通信・所属権限を確認してからもう一度確認してください。';}}","}catch{if(current()){direct=null;if(role==='coach')settingPanel.open=true;settingFeedback.textContent='設定を確認できません。通信・所属権限を確認してからもう一度確認してください。';}}")
replace("const card=el('article');card.className='scoped-chat-card-v1';const kind=","const card=el('article');card.className='scoped-chat-card-v1 chatMessage161';card.dataset.chatMine161=String(row.mine);const kind=")
replace("item.badge.hidden=!item.unread;item.button.hidden=!item.unread;","item.badge.hidden=!item.unread;item.button.hidden=!item.unread;item.card.dataset.chatUnread161=String(item.unread);")
replace("   allowLabel.append(allow,doc.createTextNode('この連絡にグループ返信を許可する'));","   allowLabel.className='chatGroupReply161';allowLabel.append(allow,doc.createTextNode('この連絡にグループ返信を許可する'));")
replace("   const rosterInfo=live();rosterInfo.className='chat-recipient-roster-v1';rosterInfo.hidden=true;","   const rosterInfo=live();rosterInfo.className='chat-recipient-roster-v1';rosterInfo.hidden=true;verify.className='chatVerify161';")
replace("  frame.append(historyHeading,refresh,unreadStatus,markPage,checkRead,readStatus,status,inbox,older);paintSetting();await reloadSetting();if(current())loadInbox();","""  const history=el('section'),historyTop=el('header'),readActions=el('div');history.className='chatHistory161';historyTop.className='chatHistoryTop161';readActions.className='chatReadActions161';
  historyTop.append(historyHeading,refresh);readActions.append(markPage,checkRead);
  history.append(historyTop,unreadStatus,readActions,readStatus,status,inbox,older);frame.append(history);
  paintSetting();await reloadSetting();if(current())loadInbox();""")
# New immutable module path, old assets and SW unchanged.
new=dist/'chat-scoped-foreground-161.mjs';assert not new.exists();new.write_text(s)
s=p.read_text()
replace("import('./chat-scoped-foreground-v1.mjs')","import('./chat-scoped-foreground-161.mjs')")
replace("</head>","""<style id="chatReadability161">
#scopedChatV1.chatReadable161{padding:12px;background:#fff}
#scopedChatV1 .chatTitle161{margin:0 0 8px}
#scopedChatV1 .chatTitle161 h3{margin:0 0 4px;color:#7f204b;font-size:1.16rem}
#scopedChatV1 .chatTitle161 small,#scopedChatV1 .chatSetting161 small{display:block;font-size:.85rem;line-height:1.45;color:#5d4b55}
#scopedChatV1 .chatSetting161{padding:0;margin:8px 0 12px;background:#fff9fb;overflow-wrap:anywhere}
#scopedChatV1 .chatSetting161>summary{display:flex;align-items:center;gap:8px;min-height:44px;justify-content:space-between;padding:10px;cursor:pointer;color:#822449;list-style:none}
#scopedChatV1 .chatSetting161>summary:before{content:'▸';font-size:.9em}
#scopedChatV1 .chatSetting161[open]>summary:before{content:'▾'}
#scopedChatV1 .chatSetting161>summary strong{flex:1;min-width:0;font-size:.92rem}
#scopedChatV1 .chatSettingBadge161{flex:0 0 auto;padding:3px 8px;border-radius:999px;background:#eae6e8;color:#554650;font-size:.85rem;font-weight:750}
#scopedChatV1 .chatSettingBadge161[data-state=on]{background:#e6f6ed;color:#176648}
#scopedChatV1 .chatSettingBadge161[data-state=off]{background:#f1edf0;color:#665560}
#scopedChatV1 .chatSettingBadge161[data-state=unknown]{background:#fff0d6;color:#865408}
#scopedChatV1 .chatSettingBody161{padding:8px 10px 10px;border-top:1px solid #eed8e3}
#scopedChatV1 .chatSettingActions161{display:grid;gap:6px}
#scopedChatV1 .chatSettingActions161 button{width:100%;margin:0;font-size:.88rem}
#scopedChatV1 .chatSettingActions161 button:not(:disabled):first-child{background:#a91957;color:white}
#scopedChatV1 .chatSettingReader161{padding:8px 10px;background:#f8f4f6}
#scopedChatV1 .chatSettingReader161 p{font-size:.9rem;font-weight:650;margin:0 0 4px}
#scopedChatV1 .scoped-chat-compose-v1{background:#fff;border-color:#e2c9d6;padding:10px;margin:8px 0 14px}
#scopedChatV1 .chatGroupReply161:not([hidden]){display:flex;align-items:center;gap:8px;font-size:.9rem}
#scopedChatV1 .chatGroupReply161 input[type=checkbox]{flex:0 0 auto;width:1.25rem;height:1.25rem;min-width:0;margin:0}
#scopedChatV1 .chatVerify161{width:100%;background:#faeaf1;color:#86204b;font-weight:700;margin:4px 0}
#scopedChatV1 .chatHistory161{border-top:1px solid #eed8e3;padding-top:10px;min-width:0}
#scopedChatV1 .chatHistoryTop161{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:6px}
#scopedChatV1 .chatHistoryTop161 h4{margin:0;color:#7d2048;font-size:1.05rem}
#scopedChatV1 .chatHistoryTop161 button{margin:0;padding:6px 10px;font-size:.82rem}
#scopedChatV1 .chatReadActions161{display:flex;flex-wrap:wrap;gap:6px}
#scopedChatV1 .chatReadActions161 button{margin:0;font-size:.85rem;flex:1 1 150px}
#scopedChatV1 .chatMessage161{padding:10px;margin:8px 0;background:#fff;border:1px solid #e9d9e1}
#scopedChatV1 .chatMessage161[data-chat-mine161=true]{background:#fff5f9}
#scopedChatV1 .chatMessage161[data-chat-unread161=true]{border-inline-start:4px solid #a91957}
#scopedChatV1 .chatMessage161 h4{margin:0 0 4px;font-size:.95rem}
#scopedChatV1 .chatMessage161 h4+p{font-size:.8rem;color:#6d5964;margin:0 0 7px}
#scopedChatV1 .chatMessage161 h4+p+p{margin:8px 0;line-height:1.55}
#scopedChatV1 .chatMessage161 details{border:1px solid #edd7e2;border-radius:8px;margin-top:8px;padding:7px;background:white}
#scopedChatV1 .chatMessage161 details summary{min-height:36px;cursor:pointer;color:#86204b;font-size:.9rem;font-weight:650}
#scopedChatV1.chatReadable161 p[role=status]:empty,#scopedChatV1.chatReadable161 section:empty,#scopedChatV1 .chatReadActions161:not(:has(button:not([hidden]))){display:none!important}
#scopedChatV1.chatReadable161 p[role=status]:not(:empty){margin:6px 0;font-size:.88rem;line-height:1.45}
</style></head>""")
replace('更新160','更新161');p.write_text(s)
