"""β219 -> β220: keep read-only receipt recheck available before explicit retry."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='23a3d200263dce4307e02f8cddba19b8113afd20033aec54b2d116bc4b7377e6'
s=p.read_text().replace('（更新219）','（更新220）')
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep("phase==='retry'?'登録の再試行が必要です':pb?", "phase==='retry'?'登録状況を再確認できます':pb?")
rep("  verify.hidden=phase!=='check';verify.disabled=waiting;","  verify.hidden=phase==='edit';verify.disabled=waiting;")
rep("  if(!active()||busy||attempt?.writing||(onlyRead?phase!=='check':phase==='check'))return;", "  if(!active()||busy||attempt?.writing||(onlyRead?phase==='edit':phase==='check'))return;")
rep("   else if(onlyRead){phase='retry';status.textContent='まだ登録を確認できません。同じ内容で登録する場合だけ、登録ボタンを押してください。';}", """   else if(onlyRead){phase='retry';status.textContent='まだ登録を確認できません。時間をおいて登録状況を再確認できます。同じ内容で登録する場合だけ、登録ボタンを押してください。';}""")
p.write_text(s)
