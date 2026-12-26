"""Exact beta241 -> beta242: clear read-only guardian label and protect unsent coach input."""
import hashlib,sys
from pathlib import Path
root=Path(sys.argv[1]);page=root/'index.html';old=root/'reflection-app-241.mjs'
assert hashlib.sha256(page.read_bytes()).hexdigest()=='c95d7a5fa529208f89883b41adebb42d4e1c9e4ec1b5f8c4faf8da9444abee6b'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='02e3906983bdb217b2d77d974b0126a2bc4af393f8c17127fee02b7b0ac3fd2a'
def rep(s,a,b):
 assert s.count(a)==1,(a[:100],s.count(a));return s.replace(a,b)
h=page.read_text();h=rep(h,'（更新241）','（更新242）');h=rep(h,"import('./reflection-app-241.mjs')","import('./reflection-app-242.mjs')");h=rep(h,"role==='parent'?'共有された振り返り':'振り返り'","role==='parent'?'お子さんが共有した振り返り':'振り返り'")
s=old.read_text();s=rep(s,'お子さんが保護者に共有した振り返りを読めます。提出していないメモや下書きは表示されません。','お子さんが提出し、保護者への共有を許可した振り返りだけを読めます。保護者の記入・提出は不要です。メモや下書きは表示されません。')
s=rep(s,'   if(viewingHistory())void renderHistory(root,ctx,valid,{coach,focusStatus:true});\n  })));','''   if(!viewingHistory())return;
   // Match the existing filter confirmation: refreshing replaces open cards.
   // Do not discard unsent coach comments unless the coach explicitly agrees.
   if(coach&&[...root.querySelectorAll('textarea')].some(input=>input.value.trim())&&!doc.defaultView.confirm('入力中のコメントを閉じて、履歴を読み直しますか？'))return;
   void renderHistory(root,ctx,valid,{coach,focusStatus:true});
  })));''')
page.write_text(h);(root/'reflection-app-242.mjs').write_text(s)
