"""β212 -> β213: do not carry stale invitation across delayed signup."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);p=root/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='46946c740546e58b2a15f25b7b662586a7569e374917ec8aad40578a13fe8853'
s=p.read_text().replace('（更新212）','（更新213）')
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep('let incomingInvite196=null;','''let incomingInvite196=null;
let inviteIntent213=0;''')
rep(" const hash=location.hash;if(!hash.startsWith('#invite='))return;",""" const hash=location.hash;if(!hash.startsWith('#invite='))return;
 // Changing to another invitation (even an invalid one) invalidates the
 // invitation captured by a pending account registration.
 ++inviteIntent213;""")
rep("$('registerInvite34').addEventListener('input',()=>{\n if(incomingInvite196", "$('registerInvite34').addEventListener('input',()=>{\n ++inviteIntent213;\n if(incomingInvite196")
rep(" const invite=$('registerInvite34').value.trim(),fromLink196=!!incomingInvite196&&incomingInvite196.code===invite;",
" const invite=$('registerInvite34').value.trim(),fromLink196=!!incomingInvite196&&incomingInvite196.code===invite,intent213=inviteIntent213;")
rep("    signupInvite34=invite?{email:email.toLowerCase(),code:invite,fromLink196}:null;",
"""    // Signup creates an account only. Never choose an old or newly received
    // invitation for this account if the recipient changed it mid-request.
    const inviteChanged213=intent213!==inviteIntent213;
    signupInvite34=inviteChanged213?{email:email.toLowerCase(),conflict213:true}:invite?{email:email.toLowerCase(),code:invite,fromLink196}:null;""")
rep("      if(signedInEmail&&pending.email===signedInEmail&&!$('code22').value){",
    """      if(pending.conflict213){
        chooseCloudTab49('manage');
        $('joinStatus22').textContent='登録中に招待情報が変更されたため、招待コードは引き継いでいません。参加したい方の招待URLを開き直すか、コードを入力してください。';
      }else if(signedInEmail&&pending.email===signedInEmail&&!$('code22').value){""")
rep("    if(invite)status.textContent+=fromLink196?",
"""    if(inviteChanged213)status.textContent+=' 招待情報が途中で変更されました。確認メール・ログインを完了したら、参加したい方の招待URLを開き直すか、コーチから届いたコードを入力してください。まだ参加していません。';
    else if(invite)status.textContent+=fromLink196?""")
p.write_text(s)
