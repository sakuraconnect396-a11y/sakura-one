"""β213 -> β214: distinguish invitation receipt from refreshed membership."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);p=root/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='a2033f51ee16aaf34a99ba2b7ad051e46e5b0ec499391369d2ace6274fe07651'
s=p.read_text().replace('（更新213）','（更新214）')
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep('id="joinReadback177" hidden style="min-height:44px;width:100%">参加状況を確認する</button>',
    'id="joinReadback177" hidden style="min-height:44px;width:100%">参加状況を確認する</button><button type="button" class="soft" id="joinReset214" hidden style="min-height:44px;width:100%">招待コードを入力し直す</button>')
rep("  $('joinStatus22').textContent='別の参加手続きがあります。先に参加状況を確認するか、入力を確認してから新しい招待URLを開き直してください。';",
"""  $('joinStatus22').textContent=!$('joinReset214').hidden?'前の招待の結果が不明です。ホームで所属を確認し、必要なら「招待コードを入力し直す」を押してから新しい招待URLを開き直してください。':'別の参加手続きがあります。先に参加状況を確認するか、入力を確認してから新しい招待URLを開き直してください。';""")
rep("let joinConfirmed193=false;","let joinConfirmed193=false,joinRejected214=false;")
rep(" const button=$('joinReadback177');button.hidden=true;button.disabled=false;button.dataset.mode='';delete button.dataset.lock;button.textContent='参加状況を確認する';",
""" const button=$('joinReadback177');button.hidden=true;button.disabled=false;button.dataset.mode='';delete button.dataset.lock;button.textContent='参加状況を確認する';
 $('joinReset214').hidden=true;$('code22').readOnly=false;joinRejected214=false;""")
rep(" const button=$('joinReadback177');button.hidden=false;button.dataset.mode=mode;button.dataset.lock=String(lock);button.textContent=mode==='home'?'ホームで確認する':'参加状況を確認する';\n}",
""" const button=$('joinReadback177');button.hidden=false;button.dataset.mode=mode;button.dataset.lock=String(lock);button.textContent=mode==='home'?'ホームで確認する':'参加状況を確認する';
 $('code22').readOnly=lock;
 $('joinReset214').hidden=!(mode==='home'&&lock&&!joinConfirmed193&&!joinRejected214);
}
$('joinReset214').onclick=()=>{
 const action=$('joinReadback177'),submit=$('join22').querySelector('button');
 if(!token||$('joinReset214').hidden||action.disabled||action.dataset.mode!=='home'||action.dataset.lock!=='true'||joinConfirmed193||joinRejected214)return;
 $('join22').reset();$('joinLinkInfo196').hidden=true;clearJoinReadback177();submit.disabled=false;
 $('joinStatus22').textContent='前の招待の結果は未確認です。コーチに確認のうえ、使用する招待URLを開き直すか、コードを入力してください。';
 $('code22').focus();
};""")
rep(" action.disabled=true;submit.disabled=true;\n $('joinStatus22').textContent='参加状況を確認しています…';",
""" action.disabled=true;submit.disabled=true;$('code22').readOnly=true;
 $('joinStatus22').textContent='参加状況を確認しています…';""")
rep("""   $('joinStatus22').textContent=teamNotesMembership052.some(row=>row.role==='parent')?'参加中のチーム・お子さんの表示を更新しました。ホームで確認してください。招待された選手やチームが表示されない場合は、コーチにご確認ください。':'参加中のチームの表示を更新しました。ホームで確認してください。招待されたチームが表示されない場合は、コーチにご確認ください。';
   showJoinReadback177('home');""",
"""   const refreshed=teamNotesMembership052.some(row=>row.role==='parent')?'参加中のチーム・お子さんの表示を更新しました。ホームで確認してください。招待された選手やチームが表示されない場合は、コーチにご確認ください。':'参加中のチームの表示を更新しました。ホームで確認してください。招待されたチームが表示されない場合は、コーチにご確認ください。';
   // Membership readback may show only the pre-existing team or sibling.
   // Only an acknowledged accept RPC establishes receipt of this invitation.
   const uncertain=!joinConfirmed193&&!joinRejected214;
   $('joinStatus22').textContent=(joinConfirmed193?'招待コードの受付を確認しました。':joinRejected214?'今回の招待の受付でエラーが返りました。':'今回の招待が受け付けられたかは確認できません。')+refreshed+(uncertain?' 再送せず、ホームで確認して必要な場合だけ招待コードを入力し直してください。':'');
   showJoinReadback177('home',uncertain);""")
rep(" }finally{if(current()){action.disabled=false;submit.disabled=action.dataset.lock==='true';}}",
" }finally{if(current()){action.disabled=false;submit.disabled=action.dataset.lock==='true';$('code22').readOnly=submit.disabled;}}")
rep("  joinConfirmed193=false;\n  button.disabled=true;","  joinConfirmed193=false;\n  button.disabled=true;$('code22').readOnly=true;")
rep("      showJoinReadback177('check',!rejected);","      joinRejected214=rejected;showJoinReadback177('check',!rejected);")
rep("    if(current())button.disabled=$('joinReadback177').dataset.lock==='true';",
"""    if(current()){button.disabled=$('joinReadback177').dataset.lock==='true';$('code22').readOnly=button.disabled;}""")
p.write_text(s)
