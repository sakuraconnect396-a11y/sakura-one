"""Exact beta278 note refresh, preserve only permitted unchanged article disclosure state."""
import hashlib,sys
from pathlib import Path
root=Path(sys.argv[1]);p=root/'index.html';old=root/'team-notes-239.js'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='702034bf7559c4838ea2a2d604ba77324e006e783a68d51365fd71eca3626581'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='e568214c2cd2e4683ae31c0e26544bf4a059fd31dffc1d92479b3f6a5b80fb70'
x=old.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
rep("    let pageEpoch=0;","    let pageEpoch=0;\n    // Keep only disclosure metadata in the current mounted role/team.\n    let openBodies279=new Map(),restoreBodies279=new Map();")
rep("      invalidated = true;pageEpoch++;imageAttempt++;","      invalidated = true;pageEpoch++;imageAttempt++;\n      openBodies279.clear();restoreBodies279.clear();")
rep("        results.replaceChildren();\n        return load();","        results.replaceChildren();\n        openBodies279.clear();restoreBodies279.clear();\n        return load();")
rep("""            disclosure.addEventListener('toggle', () => {
              const label = disclosure.open ? '本文を閉じる' : '本文を読む';
              summary.textContent = label;
              summary.setAttribute('aria-label', label + '：' + row.title);
              preview.hidden = disclosure.open;
            });
            card.append(preview, disclosure);""","""            const version279=JSON.stringify([row.revision,row.updated_at]);
            disclosure.open=restoreBodies279.get(row.id)===version279;
            restoreBodies279.delete(row.id);
            const syncDisclosure279=()=>{
              const label = disclosure.open ? '本文を閉じる' : '本文を読む';
              summary.textContent = label;
              summary.setAttribute('aria-label', label + '：' + row.title);
              preview.hidden = disclosure.open;
            };
            syncDisclosure279();
            disclosure.addEventListener('toggle',syncDisclosure279);
            openBodies279.set(row.id,{version:version279,disclosure});
            card.append(preview, disclosure);""")
rep("""      refresh.textContent = parent ? 'お知らせを更新する' : 'ノートを更新';
      for(const dispose of imageDisposals)dispose();imageDisposals=[];""","""      refresh.textContent = parent ? 'お知らせを更新する' : 'ノートを更新';
      restoreBodies279=new Map([...openBodies279].filter(([,v])=>v.disclosure.isConnected&&v.disclosure.open).map(([id,v])=>[id,v.version]));
      openBodies279.clear();
      for(const dispose of imageDisposals)dispose();imageDisposals=[];""")
(root/'team-notes-279.js').write_text(x)
h=p.read_text()
assert h.count('team-notes-239.js?v=239')==1 and h.count('更新278')==1
p.write_text(h.replace('team-notes-239.js?v=239','team-notes-279.js?v=279').replace('更新278','更新279'))
