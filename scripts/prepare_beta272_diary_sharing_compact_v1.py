"""Exact Beta271: keep privacy status visible, fold the optional consent controls."""
import sys,hashlib
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='228a5bf67a089ac8acd53313f61d344407d784239ef30228596c2a4cd63fd7bd'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:120],x.count(a))
 x=x.replace(a,b)
rep("""  const sharing=scheduleElement037('div');
  sharing.className='card';
  const state=scheduleElement037('strong','共有設定を確認中…');
  const change=scheduleElement037('button','設定を確認');
  change.type='button';change.disabled=true;
  sharing.append(state,scheduleElement037('p','初期設定は非公開です。共有すると、あなたのアカウントに登録された保護者全員が、過去の日誌も今後の日誌も読めます。後から登録された保護者も対象です。'),change);""","""  const sharing=scheduleElement037('details'),sharingSummary=scheduleElement037('summary');
  sharing.className='diary-sharing272';
  const state=scheduleElement037('strong','共有設定を確認中…');
  state.setAttribute('aria-live','polite');
  const change=scheduleElement037('button','設定を確認');
  change.type='button';change.className='soft';change.disabled=true;
  sharingSummary.append(scheduleElement037('span','日誌の共有設定'),state);
  sharing.append(sharingSummary,scheduleElement037('p','初期設定は非公開です。共有すると、あなたのアカウントに登録された保護者全員が、過去の日誌も今後の日誌も読めます。後から登録された保護者も対象です。'),change);""")
rep('</style><style id="customJointCaption271">','''</style><style id="diarySharing272">
#cloud20 .diary-sharing272{margin:.4rem 0;padding:0 .65rem .05rem;border:1px solid #e8c8d7;border-radius:12px;background:#fcecf3}
#cloud20 .diary-sharing272>summary{min-height:44px;padding:.45rem 0;align-content:center;cursor:pointer;overflow-wrap:anywhere;color:#851b4b;font-size:.9rem}
#cloud20 .diary-sharing272>summary strong{display:block;margin:.15rem 0 0;font-size:.88rem;line-height:1.35;color:#593344}
#cloud20 .diary-sharing272[open]{padding-bottom:.65rem}
#cloud20 .diary-sharing272>p{font-size:.9rem;line-height:1.55;margin:.4rem 0 .65rem;overflow-wrap:anywhere}
#cloud20 .diary-sharing272>button{min-height:44px;max-width:100%;white-space:normal}
</style><style id="customJointCaption271">''')
rep('更新271','更新272')
p.write_text(x)
