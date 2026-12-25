"""Beta196 -> 197: obvious invite URL copy as primary action.
Existing invitation code, role, expiry, revoke and API are untouched.
"""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='464f08d651e9962d88c9adebaa41bb4dd0739dfbc7501d07576dd97efec6d51d'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep('（更新196）','（更新197）')
rep("""    const issue=inviteButton32(label+'用招待コード',async()=>{""","""    const issue=inviteButton32(label+'用招待を発行',async()=>{""")
rep("""        refreshInviteCard32(team,athlete.id,label+'用招待コードを発行しました。');""","""        refreshInviteCard32(team,athlete.id,label+'用招待を発行しました。招待URLをコピーして個別にお渡しください。');""")
rep("""    const group=document.createElement('div');
    const label=document.createElement('label');
    label.textContent=invite.label+'用招待コード（7日間・1回限り）';""","""    const group=document.createElement('section');group.className='invite-card197';group.dataset.inviteRole197=invite.label;
    const label=document.createElement('label');
    label.textContent=invite.label+'用招待コード（7日間・1回限り）';""")
rep("""    const canCopy=()=>isCurrent()&&group.isConnected&&!invite.cancelRequested;
    const copy=inviteButton32('コピー',async()=>{""","""    const canCopy=()=>isCurrent()&&group.isConnected&&!invite.cancelRequested;
    const copyResult197=scheduleElement037('p');copyResult197.className='invite-result197';copyResult197.setAttribute('role','status');
    const copy=inviteButton32('招待コードをコピー',async()=>{""")
rep("""        if(canCopy())status.textContent='招待コードをコピーしました。';""","""        if(canCopy()){status.textContent='';copyResult197.textContent=invite.label+'用の招待コードをコピーしました。';}""")
rep("""          status.textContent='招待コードを選択しました。端末のコピー操作でコピーできます。';""","""          status.textContent='';copyResult197.textContent='招待コードを選択しました。端末のコピー操作でコピーできます。';""")
rep("""    const copyURL196=inviteButton32('招待URLをコピー',async()=>{""","""    const copyURL196=inviteButton32('招待URLをコピー',async()=>{""")
rep("""      try{await navigator.clipboard.writeText(url.href);if(canCopy())status.textContent=invite.label+'用の招待URLをコピーしました。対象の方に個別でお渡しください。';}
      catch{if(canCopy()){urlField196.value=url.href;urlField196.hidden=false;urlField196.focus({preventScroll:true});urlField196.select();status.textContent='招待URLを選択しました。端末のコピー操作でコピーしてください。';}}
    });copyURL196.setAttribute('aria-label',invite.label+'用招待URLをコピー');""","""      try{await navigator.clipboard.writeText(url.href);if(canCopy()){urlField196.hidden=true;urlField196.value='';status.textContent='';copyResult197.textContent=invite.label+'用の招待URLをコピーしました。LINEなどで対象の方に貼り付けてください。';}}
      catch{if(canCopy()){urlField196.value=url.href;urlField196.hidden=false;urlField196.focus({preventScroll:true});urlField196.select();status.textContent='';copyResult197.textContent='招待URLを選択しました。端末のコピー操作でコピーしてください。';}}
    });copyURL196.setAttribute('aria-label',invite.label+'用招待URLをコピー');copyURL196.className='primary invite-url-primary197';""")
rep("""    if(invite.cancelRequested){
      group.append(invite.label+'用招待コード（'+(invite.revoking?'取消中':'取消未確認')+'）',revoke);
    }else{
      group.append(label,copy,copyURL196,urlField196,scheduleElement037('small','招待URLは同じコードの有効期限・1回限り・取消が適用されます。対象の方に個別で渡してください。'),revoke);
    }""","""    if(invite.cancelRequested){
      group.append(scheduleElement037('strong',invite.label+'用招待（'+(invite.revoking?'取消中':'取消未確認')+'）'),revoke);
    }else{
      const title=scheduleElement037('h4',invite.label+'用招待'),terms=scheduleElement037('p','7日間・1回限り｜対象の方に個別で送ってください。');terms.className='invite-terms197';
      const backup=document.createElement('details');backup.className='invite-backup197';
      const backupHead=scheduleElement037('summary','招待コードを表示（予備）');
      backup.append(backupHead,label,copy);
      revoke.classList.add('invite-revoke197');
      group.append(title,terms,copyURL196,urlField196,copyResult197,backup,revoke);
    }""")
rep('</head>','''<style id="inviteCard197Style">
#list21 .invite-card197{box-sizing:border-box;display:flex;flex-direction:column;gap:8px;min-width:0;width:100%;background:#fff7fa;border:1px solid #e9bfd2;border-radius:12px;padding:12px;margin:10px 0}
#list21 .invite-card197 h4{margin:0;color:#84244b;font-size:1.05rem}
#list21 .invite-card197 .invite-terms197{margin:0;color:#5c4853;font-size:.84rem;line-height:1.45;overflow-wrap:anywhere}
#cloud20 #account20 #list21 .invite-url-primary197{display:block;width:100%;box-sizing:border-box;min-height:54px;padding:12px 8px;border:0;border-radius:10px;background:#bf0755!important;color:white!important;font-size:1rem;font-weight:750;white-space:normal;margin:0;overflow-wrap:anywhere}
#list21 .invite-card197 .invite-result197{font-size:.87rem;color:#76405a;line-height:1.5;margin:0;overflow-wrap:anywhere}
#list21 .invite-card197 .invite-result197:empty{display:none}
#cloud20 #account20 #list21 .invite-backup197{width:100%;box-sizing:border-box;padding:0;border:1px solid #ead3df;border-radius:9px;margin:0;background:#fff1f6}
#cloud20 #account20 #list21 .invite-backup197 summary{padding:10px;min-height:44px;font-size:.9rem;font-weight:650;box-sizing:border-box}
#list21 .invite-backup197 label{display:block;font-size:.82rem;margin:8px;min-width:0}
#list21 .invite-card197 input{display:block;width:100%;box-sizing:border-box;min-width:0;min-height:44px;font-size:.83rem}
#list21 .invite-backup197 button{display:block;width:calc(100% - 16px);margin:0 8px 8px;min-height:44px;box-sizing:border-box}
#cloud20 #account20 #list21 .invite-revoke197{display:block;align-self:flex-start;min-height:44px;margin:0;padding:8px 12px;border:1px solid #e2b6c7;border-radius:9px;color:#87244b;background:#fff4f7;white-space:normal}
#cloud20 #account20 #list21 .rosterInvite158 button{background:#f5dce9;color:#86254f;border:1px solid #e2b6c7;border-radius:9px;line-height:1.3;min-height:48px;overflow-wrap:anywhere}
</style></head>''')
p.write_text(s)
