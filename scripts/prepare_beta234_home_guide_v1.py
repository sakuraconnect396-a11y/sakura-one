"""Remove the redundant Google/install guidance from the entry screen on exact Sites233."""
from pathlib import Path
import sys,hashlib
assert len(sys.argv)==3
src,out=map(Path,sys.argv[1:])
raw=src.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='c779b00a2733e466310799306154ad1b7c9b4b3224003dab480139e9cd55806c','Rebase newer source explicitly.'
s=raw.decode()
old='<p id="registrationGuide227" class="muted"><strong>Googleアカウント・アプリのインストールは不要です。</strong><br>ブラウザでそのまま利用できます。メールアドレスとパスワードでログインします。</p>'
new='<p id="registrationGuide227" class="muted">ブラウザでそのまま利用できます。</p>'
assert s.count(old)==1
s=s.replace(old,new)
old='SAKURA ONE · β版 0.52（更新233）'
assert s.count(old)==1
s=s.replace(old,'SAKURA ONE · β版 0.52（更新234）')
out.write_text(s)
print(hashlib.sha256(out.read_bytes()).hexdigest())
