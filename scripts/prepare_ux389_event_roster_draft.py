"""Review only: preserve same-card coach roster choices on fold/reopen."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='381f0adab8ae7de2346393a1c05297146bc941ab55977a80ad06ed455db06991':
    raise ValueError('Unexpected UX388 baseline; review integration first')
x=p.read_text()
start=x.index('async function loadEvents46(')
end=x.index("$('eventOpenAthleteRegistrationV1').onclick=",start)
s=x[start:end]
def patch(old,new):
    global s
    if s.count(old)!=1:raise ValueError('Unexpected event-roster draft anchor')
    s=s.replace(old,new)
patch("   let revision=0,registration=null;", """   let revision=0,registration=null;
   // The draft belongs to this mounted event card only. It is never shared
   // across teams, events, list reloads or logins, and never auto-submitted.
   let rosterDraftUx389=new Set(),rosterSearchUx389='';""")
patch("       const eligible=athletes.filter(a=>!assigned.has(a.id));", """       const eligible=athletes.filter(a=>!assigned.has(a.id));
       const eligibleIdsUx389=new Set(eligible.map(a=>a.id));
       // Restore only after a fresh authorized candidate list. The existing
       // post-write readback takes precedence over the unsent selection.
       rosterDraftUx389=new Set([...(checked?remaining:rosterDraftUx389)].filter(id=>eligibleIdsUx389.has(id)));
       if(!eligible.length)rosterSearchUx389='';""")
patch("       search.type='search';searchLabel.append", "       search.type='search';search.value=rosterSearchUx389;searchLabel.append")
patch("cb.checked=checked?remaining.has(a.id):false;", "cb.checked=rosterDraftUx389.has(a.id);")
patch("       search.oninput=updateChoices;", "       search.oninput=()=>{rosterSearchUx389=search.value;updateChoices();};")
patch("       choices.onchange=updateChoices;updateChoices();", "       choices.onchange=()=>{rosterDraftUx389=new Set(options.filter(item=>item.cb.checked).map(item=>item.cb.value));updateChoices();};updateChoices();")
patch("        save.disabled=true;msg.textContent='参加対象を登録中です…';", """        save.disabled=true;form.querySelectorAll('input').forEach(input=>{input.disabled=true;});
        msg.textContent='参加対象を登録中です…';""")
patch("      }catch{if(visible()){\n       const retry=document.createElement('button');retry.type='button';retry.textContent='追加候補を再取得';","      }catch(e){if(visible()){\n       if(e?.isAccessError||e?.code==='42501'){rosterDraftUx389.clear();rosterSearchUx389='';}\n       const retry=document.createElement('button');retry.type='button';retry.textContent='追加候補を再取得';")
patch("    }catch{if(visible()){\n     const retry=document.createElement('button');retry.type='button';retry.textContent='出欠詳細を再取得';","    }catch(e){if(visible()){\n     if(e?.isAccessError||e?.code==='42501'){rosterDraftUx389.clear();rosterSearchUx389='';}\n     const retry=document.createElement('button');retry.type='button';retry.textContent='出欠詳細を再取得';")
patch("candidatePane.replaceChildren('追加候補を取得できませんでした。表示中の出欠と履歴は確認できます。',retry);", """candidatePane.replaceChildren('追加候補を取得できませんでした。表示中の出欠と履歴は確認できます。'+(rosterDraftUx389.size?' 入力中の選択は候補を再取得した後に確認できます。':''),retry);""")
p.write_text(x[:start]+s+x[end:])
print(sha256(p.read_bytes()).hexdigest())
