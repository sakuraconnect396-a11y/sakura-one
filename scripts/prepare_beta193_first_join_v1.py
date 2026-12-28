"""Beta192 -> 193: focus the no-team onboarding screen, safe invite ACK readback.
No auth or permission changes; historical/staff access and existing invite APIs remain.
"""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='d8a5dff2deb59bcf68534215d3ba690b9424b67a7d0254036f8984b4937d4e40'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep('（更新192）','（更新193）')
rep('<button type="button" id="manageTab45"><span aria-hidden="true">☰</span>その他</button>', '<button type="button" id="manageTab45"><span aria-hidden="true">☰</span><span id="joinNavLabel193">その他</span></button>')
rep('<div class="item"><h2>招待コードでチームに参加</h2><p class="muted">コーチから受け取った招待コードを入力してください。</p><form id="join22"><input id="code22" required placeholder="招待コード" autocomplete="off" autocapitalize="none">', '<div class="item" id="joinCard193"><h2>招待コードでチームに参加</h2><p id="joinFirstGuide193" hidden>ログインは完了しました。コーチから受け取った選手用または保護者用の招待コードを入力して参加してください。すでにアカウントを登録しているので、新規登録は不要です。参加するチームがない場合はコーチにご確認ください。</p><p class="muted" id="joinNormalGuide193">コーチから受け取った招待コードを入力してください。</p><form id="join22"><input id="code22" required placeholder="招待コード" aria-label="招待コード" autocomplete="off" autocapitalize="none" spellcheck="false">')
rep('function reset(){eventRosterPending186.clear();','function reset(){setJoinFirst193(false);joinConfirmed193=false;eventRosterPending186.clear();')
rep('function chooseCloudTab49(tab){\n cloudUserNavigation49={tab};','''let joinConfirmed193=false;
function setJoinFirst193(active){
 $('account20').toggleAttribute('data-join-first193',active);
 $('joinFirstGuide193').hidden=!active;$('joinNormalGuide193').hidden=active;
 $('joinNavLabel193').textContent=active?'参加手続き':'その他';
}
function chooseCloudTab49(tab){
 if($('account20').hasAttribute('data-join-first193'))tab='manage';
 cloudUserNavigation49={tab};''')
rep('function showCloudTab49(tab){\n if(tab', "function showCloudTab49(tab){\n if($('account20').hasAttribute('data-join-first193'))tab='manage';\n if(tab")
rep("let staffAllowed=rows.some(r=>r.role==='coach');", "let staffAllowed=rows.some(r=>r.role==='coach'),staffChecked193=false;")
rep("staffAllowed=Array.isArray(permissions)&&permissions.some(p=>p.dashboard_read===true||p.feedback_read===true);","staffChecked193=Array.isArray(permissions);staffAllowed=staffChecked193&&permissions.some(p=>p.dashboard_read===true||p.feedback_read===true);")
rep('teamNotesMembership052=rows;\n // Keep the last explicit tab','teamNotesMembership052=rows;\n // Only a completed authoritative empty membership and staff check can enter onboarding.\n setJoinFirst193(rows.length===0&&staffChecked193&&!staffAllowed);\n // Keep the last explicit tab')
rep("   $('joinStatus22').textContent='参加中のチームはまだありません。コードを確認して再度参加するか、コーチにご相談ください。';\n   clearJoinReadback177();", """   if(joinConfirmed193){
    $('joinStatus22').textContent='招待コードの受付は確認できましたが、まだ所属チームが表示されません。コードを再送せず、参加状況を確認するかコーチにご相談ください。';
    showJoinReadback177('check',true);
   }else{
    $('joinStatus22').textContent='参加中のチームはまだありません。コードを確認して再度参加するか、コーチにご相談ください。';
    clearJoinReadback177();
   }""")
rep("  clearJoinReadback177();\n  button.disabled=true;\n  $('joinStatus22')", "  clearJoinReadback177();\n  joinConfirmed193=false;\n  button.disabled=true;\n  $('joinStatus22')")
rep("    if(!current())return;\n    if($('code22').value.trim()===code)", "    if(!current())return;\n    joinConfirmed193=true;\n    if($('code22').value.trim()===code)")
rep("      if(current()){showHome45(true);showJoinReadback177('home');}", """      if(current()){
       showHome45(true);
       if(teamNotesMembership052.length)showJoinReadback177('home');
       else{
        $('joinStatus22').textContent='招待コードの受付は確認できましたが、まだ所属チームが表示されません。参加状況を確認してください。';
        showJoinReadback177('check',true);
       }
      }""")
# No changes to dashboard/staff or former archive. Only the irrelevant main
# navigation is hidden for a verified empty account; manage remains accessible.
rep('</style></head>', '''</style>
<style id="joinFirst193Style">
#cloudNav49 #joinNavLabel193{display:block;font-size:inherit;line-height:inherit}
#account20[data-join-first193] #cloudNav49>button:not(#manageTab45){display:none!important}
#account20[data-join-first193] #settingsHeading131{display:none!important}
#account20[data-join-first193] #joinCard193{border:1px solid #edbed2;background:#fff0f6;border-radius:14px;padding:14px;box-sizing:border-box}
#account20[data-join-first193] #joinFirstGuide193{font-size:.92rem;line-height:1.55;color:#593344}
#account20 #join22 input{min-height:44px;text-transform:none}
#account20 #join22 button{min-height:44px}
</style>
</head>''')
p.write_text(s)
