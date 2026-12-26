"""Apply the narrow beta221 closed-vote receipt UX patch to an exact beta220 dist."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1])
index=root/'index.html'
assert hashlib.sha256(index.read_bytes()).hexdigest()=='61391ec8ed2be96e97d4abbad6633a49caa14b0fb6f5b6a1c8a85b32576a430b'
source=root/'team-notes-205.js'
s=source.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace("if(msg)msg.textContent=pendingText(pollWrites.get(key(card.dataset.pollId)));","""const entry=pollWrites.get(key(card.dataset.pollId));
      const closedVote=card.dataset.pollState172==='closed'&&entry?.action==='vote'&&entry.phase!=='sending';
      if(msg)msg.textContent=closedVote?'締切済みです。現在取得した回答を表示しています。以前の送信結果は確定できません。':pendingText(entry);""")
replace("if(row.myChoices.length)card.append(el('p','送信済みの回答：'+row.myChoices.map(n=>row.options[n-1]).join('、')));","""if(row.myChoices.length)card.append(el('p','送信済みの回答：'+row.myChoices.map(n=>row.options[n-1]).join('、')));
    else if(row.closed)card.append(el('p','現在の回答：未回答'));""")
replace("if(row.closed){\n      if(!Array.isArray(row.totals))", """if(row.closed){
      const pendingEntry221=pollWrites.get(key(row.id));
      if(pendingEntry221?.action==='vote'&&pendingEntry221.phase!=='sending'){
        const end221=touch(button('確認を終了する'));
        end221.dataset.parentPollAction='';end221.dataset.closedReceipt221='';
        end221.onclick=()=>{
          if(!valid()||reading||writing||!root.contains(end221)||pollWrites.get(key(row.id))!==pendingEntry221)return;
          if(!confirm('取得した回答を確認し、この端末の未確認表示を閉じますか？ 回答の送信・変更は行いません。'))return;
          if(!valid()||reading||writing||!root.contains(end221)||pollWrites.get(key(row.id))!==pendingEntry221)return;
          pollWrites.delete(key(row.id));end221.remove();syncActions();
          if(status.textContent==='確認できていない操作があります。投票の状態を確認してください。'&&
            ![...pollWrites.keys()].some(k=>JSON.parse(k)[0]===team))status.textContent='';
          if(card.hidden)filter.focus();else heading.focus();
        };
        card.append(end221);
      }
      if(!Array.isArray(row.totals))""")
replace("node.disabled=writing||reading||!!(card&&pollWrites.has(key(card.dataset.pollId)));","node.disabled=writing||reading||!!(card&&pollWrites.has(key(card.dataset.pollId))&&!node.hasAttribute('data-closed-receipt221'));")
(root/'team-notes-221.js').write_text(s)
i=index.read_text()
for a,b in [('team-notes-205.js?v=205','team-notes-221.js?v=221'),('更新220）','更新221）')]:
 assert i.count(a)==1,a
 i=i.replace(a,b)
index.write_text(i)
