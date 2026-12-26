"""β214 -> β215: retain install and notification guidance after joining."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);p=root/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='c3979de41e45ac8c592c851bfab2b657386acdc73cdb054047afff118117f611'
s=p.read_text().replace('（更新214）','（更新215）')
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep("#familyQuickV1 button::after{content:'›';margin-left:auto;font-size:1.4rem}",
"""#familyQuickV1 button::after{content:'›';margin-left:auto;font-size:1.4rem}
#cloud20 #firstUse215{background:#fbe9f1;border:1px solid #eccbdc;border-radius:14px;padding:12px;margin:10px 0;min-width:0}
#cloud20 #firstUse215[hidden],#cloud20 #firstUse215 [hidden]{display:none!important}
#cloud20 #firstUse215>summary{color:#841b48;font-size:1rem;font-weight:700;line-height:1.45;padding:8px 0;min-height:44px;cursor:pointer}
#cloud20 #firstUse215 p{font-size:.88rem;line-height:1.5;margin:7px 0;overflow-wrap:anywhere}
#cloud20 #firstUse215 button{width:100%;min-height:44px;white-space:normal;margin-top:7px}""")
rep('<div role="group" aria-label="よく使うメニュー"></div></section><button type="button" id="diaryCommentHome133"',
'''<div role="group" aria-label="よく使うメニュー"></div></section><details id="firstUse215" hidden>
<summary>はじめに：ホーム画面への追加・通知設定</summary>
<p id="firstStandalone215" hidden>ホーム画面から起動しています。追加の操作は不要です。</p>
<div id="firstInstall215">
<p><b>iPhone・iPad：</b>Safariの共有メニューから「ホーム画面に追加」を選択します。</p>
<p><b>Android：</b>Chromeのメニューから「ホーム画面に追加」または「アプリをインストール」を選択します。</p>
<p>追加したアイコンから開き、登録済みのメールアドレスとパスワードでログインしてください。チームに参加済みなら招待コードは不要です。</p>
</div>
<p>チャットの新着通知は任意です。通知設定でこの端末の通知をONにしてください。許可の操作はご自身で行います。</p>
<button type="button" class="soft" id="firstPush215">チャット通知の設定を開く</button>
</details><button type="button" id="diaryCommentHome133"''')
rep("  if(!active)delete $('status20').dataset.authReady;",
"""  if(!active){delete $('status20').dataset.authReady;$('firstUse215').hidden=true;$('firstUse215').open=false;}""")
rep("function showHome45(manage){showCloudTab49(manage?'manage':'home');}",
"""function firstUseEligible215(coach){
 const roles=new Set(teamNotesMembership052.map(row=>row.role)),members=$('member22');
 return !!token&&!coach&&((roles.has('athlete')&&!!members.querySelector('[data-home-diary-owner-v1=athlete]'))||
  (roles.has('parent')&&!!members.querySelector('[data-parent-athlete]')));
}
function renderFirstUse215(coach,tab){
 const guide=$('firstUse215');
 guide.hidden=tab!=='home'||!firstUseEligible215(coach);
 if(guide.hidden){guide.open=false;return;}
 const standalone=navigator.standalone===true||window.matchMedia?.('(display-mode: standalone)').matches===true;
 $('firstStandalone215').hidden=!standalone;
 $('firstInstall215').hidden=standalone;
}
$('firstPush215').onclick=()=>{
 if($('firstUse215').hidden||!$('firstUse215').open||$('manage45').dataset.cloudTab!=='home'||!firstUseEligible215($('team21').options.length>0))return;
 chooseCloudTab49('contact');
 const panel=$('chatPushPanelV1');if(panel.hidden)return;
 panel.open=true;void mountChatPushV1();
 const heading=panel.querySelector(':scope>summary');heading?.focus({preventScroll:true});panel.scrollIntoView({block:'start'});
};
function showHome45(manage){showCloudTab49(manage?'manage':'home');}""")
rep(" renderFamilyQuickV1(coach,tab);"," renderFamilyQuickV1(coach,tab);renderFirstUse215(coach,tab);")
p.write_text(s)
