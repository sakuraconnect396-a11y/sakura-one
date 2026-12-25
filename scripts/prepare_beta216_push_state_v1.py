"""β215 -> β216: do not mistake stale notification registration for active permission."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);p=root/'index.html';old=root/'chat-push-settings-v1.mjs'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='10d762347e2e36fe5a004999de4e6ad0bff32a8ea2e159a7963af8fb717f4ba6'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='06a28cd50d1fef013aea40fb972f321f82d5b00616d9285e9bd29d2bd117d221'
page=p.read_text().replace('（更新215）','（更新216）').replace("import('./chat-push-settings-v1.mjs')","import('./chat-push-settings-216.mjs')")
s=old.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep(" const state=el('p'),help=el('p'),enable=button", " const state=el('p'),help=el('p'),detail=el('p'),enable=button")
rep(" state.setAttribute('role','status');help.textContent='iPhoneではホーム画面に追加して、そこからSAKURA ONEを開いてください。通知には氏名やチャット本文を表示しません。';",
""" const standalone=()=>device.navigator?.standalone===true||device.matchMedia?.('(display-mode: standalone)')?.matches===true;
 state.setAttribute('role','status');
 help.textContent=(standalone()?'ホーム画面から起動しています。':'iPhone・iPadではホーム画面に追加して、そこからSAKURA ONEを開いてください。')+' 通知には氏名やチャット本文を表示しません。';
 detail.hidden=true;
 function describe(text,message=''){
  state.textContent=text;detail.textContent=message;detail.hidden=!message;
 }
 const unavailable=()=>describe('この画面ではプッシュ通知を利用できません。'+(standalone()?'ホーム画面から起動していますが、端末やブラウザーの通知対応を確認してください。':'iPhone・iPadの場合はホーム画面から開いてください。'), 'アプリ内の連絡は確認できます。');
 const reopening=()=>standalone()?'アプリを閉じて開き直し、通知設定を確認してください。':'画面を開き直し、通知設定を確認してください。iPhone・iPadの場合はホーム画面から開いてください。';""")
rep(' root.replaceChildren(help,state,actions);',' root.replaceChildren(help,state,detail,actions);')
rep("  enable.disabled=!current()||busy||uncertain||!server?.ready||!registration||server.enabled||device.Notification.permission==='denied';\n  disable.disabled=!current()||busy||!browserSubscription;",
"""  enable.disabled=!current()||busy||uncertain||!supported()||!server?.ready||!registration||server.enabled||device.Notification.permission==='denied';
  disable.disabled=!current()||busy||!supported()||!browserSubscription;""")
rep(" async function read(){\n  if(!supported()){state.textContent='この画面ではプッシュ通知を利用できません。iPhoneはホーム画面から開き直してください。';controls();return;}\n  busy=true;controls();state.textContent='通知の設定を確認中…';",
""" function describeReady(data,sub){
  const permission=device.Notification?.permission;
  if(!data.ready){describe('プッシュ通知はまだ利用できません。','通知機能の準備がまだ完了していません。アプリ内の連絡は確認できます。');return;}
  if(permission==='denied'){describe('端末の通知設定がOFFです。端末の設定から変更してください。','変更した後に「通知設定を確認する」を押してください。');return;}
  if(data.enabled&&sub){
   if(permission!=='granted'){describe('端末の通知許可を確認できません。','通知登録は残っています。端末の設定を確認し、必要なら通知をOFFにしてからONにしてください。');return;}
   if(sub.options?.applicationServerKey){
    const actual=new Uint8Array(sub.options.applicationServerKey),expected=decodeKey(data.public_key);
    if(actual.length!==expected.length||actual.some((v,i)=>v!==expected[i])){
     describe('通知登録を確認してください。','現在の通知設定と端末の登録情報が一致しません。通知をOFFにしてからONにしてください。');return;
    }
   }
   describe('通知ON（この端末）','端末の許可と通知登録を確認しました。実際の受信は新着時に確認してください。');return;
  }
  if(data.enabled){describe('以前の端末登録が残っています。アプリを開き直し、端末の設定を確認してください。');return;}
  describe('通知OFF（この端末）',permission==='granted'?'端末の許可は済んでいます。ONにして通知を登録してください。':'ONにすると端末の通知許可を確認できます。');
 }
 async function read(){
  if(!supported()){server=null;uncertain=true;unavailable();controls();return;}
  busy=true;controls();describe('通知の設定を確認中…');""")
rep("state.textContent='端末の通知機能を起動できませんでした。アプリを閉じてホーム画面から開き直し、通知設定を確認してください。';",
"describe('端末の通知機能を起動できませんでした。',reopening());")
rep("state.textContent='端末の通知登録を確認できませんでした。ホーム画面から開き直して再確認してください。';",
"describe('端末の通知登録を確認できませんでした。',reopening());")
rep("""   state.textContent=!data.ready?'プッシュ通知はまだ利用できません。':device.Notification.permission==='denied'?'端末の通知設定がOFFです。端末の設定から変更してください。':
    data.enabled&&sub?'通知ON（この端末）':data.enabled?'以前の端末登録が残っています。アプリを開き直し、端末の設定を確認してください。':'通知OFF（この端末）';""","   describeReady(data,sub);")
rep("state.textContent='通知の設定を確認できません。通信を確認してください。';","describe('通知の設定を確認できません。通信を確認してください。');")
rep("  busy=true;controls();\n  try{\n   // Permission", "  busy=true;controls();describe('通知の許可を確認しています…');\n  try{\n   // Permission")
rep("if(permission!=='granted'){state.textContent='通知は許可されていません。';return;}","if(permission!=='granted'){describe('通知は許可されていません。');return;}")
rep("server=verified;uncertain=false;state.textContent='通知ON（この端末）';","server=verified;uncertain=false;describeReady(verified,sub);")
rep("state.textContent='通知が有効になったか確認できません。「通知設定を確認する」を押してください。自動で再登録はしません。';","describe('通知が有効になったか確認できません。「通知設定を確認する」を押してください。自動で再登録はしません。');")
rep("  busy=true;controls();\n  try{\n   const sub=browserSubscription;","  busy=true;controls();describe('通知をOFFにしています…');\n  try{\n   const sub=browserSubscription;")
rep("state.textContent='サーバーの通知はOFFです。端末登録の解除を確認できません。もう一度OFFにしてください。';","describe('サーバーの通知はOFFです。端末登録の解除を確認できません。もう一度OFFにしてください。');")
rep("state.textContent='通知OFF（この端末）';","describe('通知OFF（この端末）');")
rep("state.textContent='通知がOFFになったか確認できません。「通知設定を確認する」を押してください。';","describe('通知がOFFになったか確認できません。「通知設定を確認する」を押してください。');")
rep("if(supported())read();else{state.textContent='この画面ではプッシュ通知を利用できません。iPhoneはホーム画面から開き直してください。';enable.disabled=disable.disabled=check.disabled=true;}","if(supported())read();else{unavailable();enable.disabled=disable.disabled=check.disabled=true;}")
(root/'chat-push-settings-216.mjs').write_text(s);p.write_text(page)
