"""Beta171 -> status filtering for loaded team polls; preserve scope and pending writes."""
from pathlib import Path
import hashlib,sys
dist=Path(sys.argv[1])/'dist';p=dist/'index.html';m=dist/'team-notes-052.js'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='2fe1c19492287f97c449079c4fc36b9c26b8fd9d37eea7827d7af5482a6b3ca7'
assert hashlib.sha256(m.read_bytes()).hexdigest()=='f7ec8158dcba9c96b444d0ef40f48b6fc5934707d7114c408fd9a40bf5550898'
s=m.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a));s=s.replace(a,b)
replace("const header=el('div');header.className='contactHead156';header.append(el('h2',parent?'チームからの投票':'チーム投票'),refresh);status.className='contactStatus156';root.append(header,status,count,results);","""const header=el('div');header.className='contactHead156';header.append(el('h2',parent?'チームからの投票':'チーム投票'),refresh);status.className='contactStatus156';
  const filterBox=el('div'),filterLabel=el('label','表示する投票'),filter=el('select'),filterCount=el('p');filterBox.className='pollFilter172';filterCount.setAttribute('role','status');filter.setAttribute('aria-label','表示する投票');
  for(const [value,label] of [['all','すべて'],...(coach?[['open','受付中']]:[]),['unanswered','未回答'],['answered','回答済み'],['closed','締切済み']]){const option=el('option',label);option.value=value;filter.append(option);}
  filterLabel.append(filter);filterBox.append(filterLabel,filterCount);
  root.append(header,status,count,filterBox,results);""")
replace("const resetResults=()=>{results.replaceChildren();count.textContent='';};","""const resetResults=()=>{results.replaceChildren();count.textContent='';filterCount.textContent='';};
  function applyPollFilter172(){
    const cards=[...results.querySelectorAll('[data-poll-id]')],selected=filter.value;
    count.hidden=selected!=='all';
    let unanswered=0,answered=0,closed=0,matching=0,exceptions=0;
    for(const card of cards){
      const state=card.dataset.pollState172;
      if(state==='unanswered')unanswered++;else if(state==='answered')answered++;else if(state==='closed')closed++;
      const match=selected==='all'||selected===state||selected==='open'&&state!=='closed';
      const preserve=pollWrites.has(key(card.dataset.pollId))||card.dataset.pollDraft172==='true';
      card.hidden=!match&&!preserve;if(match)matching++;else if(preserve)exceptions++;
    }
    if(!cards.length){filterCount.textContent='';return;}
    if(selected==='all'){
      filterCount.textContent='読み込み済み：未回答 '+unanswered+'件・回答済み '+answered+'件・締切済み '+closed+'件';
    }else{
      filterCount.textContent='読み込み済み '+cards.length+'件のうち '+matching+'件'+(exceptions?'（確認待ち・入力中 '+exceptions+'件も表示）':'')+(lookahead?'。以前の投票は「続きの投票を表示」で確認できます。':'。');
    }
  }
  filter.onchange=()=>{if(valid()&&!reading&&!writing)applyPollFilter172();};""")
replace("refresh.disabled=writing||reading;\n    results.querySelectorAll('[data-parent-poll-action]')","refresh.disabled=filter.disabled=writing||reading;\n    results.querySelectorAll('[data-parent-poll-action]')")
replace("if(release)release.disabled=writing||reading||!!(locked&&!entry.reviewed);\n    }\n  }","if(release)release.disabled=writing||reading||!!(locked&&!entry.reviewed);\n    }\n    applyPollFilter172();\n  }")
replace("card.className='item';card.dataset.pollId=row.id;card.style.overflowWrap='anywhere';","card.className='item';card.dataset.pollId=row.id;card.dataset.pollState172=row.closed?'closed':row.myChoices.length?'answered':'unanswered';card.style.overflowWrap='anywhere';")
replace("card.append(el('strong',row.closed?'締め切りました':row.myChoices.length?'回答済み':'まだ回答していません'),","const state=el('strong',row.closed?'締め切りました':row.myChoices.length?'回答済み':'まだ回答していません');state.className='pollState172';\n    card.append(state,")
replace("group.onchange=()=>{const chosen=options.flatMap((node,i)=>node.checked?[i+1]:[]);draft.textContent=sameChoices(chosen,row.myChoices)?'':'この選択はまだ送信されていません。';};","group.onchange=()=>{const chosen=options.flatMap((node,i)=>node.checked?[i+1]:[]),changed=!sameChoices(chosen,row.myChoices);card.dataset.pollDraft172=String(changed);draft.textContent=changed?'この選択はまだ送信されていません。':'';applyPollFilter172();};")
replace("let firstHeading;\n      rows.slice(0,30).forEach(row=>{const card=cardFor(row);firstHeading??=card.querySelector('h3');results.append(card);});","const added=[];\n      rows.slice(0,30).forEach(row=>{const card=cardFor(row);added.push(card);results.append(card);});")
replace("if(hadFocus)firstHeading?.focus();\n      count.textContent=seen.size?seen.size+'件の投票を表示中'","applyPollFilter172();\n      if(hadFocus){const destination=added.find(card=>!card.hidden)?.querySelector('h3')||results.querySelector(':scope>button[data-parent-poll-action]')||filter;queueMicrotask(()=>{if(valid()&&destination.isConnected)destination.focus();});}\n      count.textContent=seen.size?seen.size+'件の投票を表示中'")
new=dist/'team-notes-172.js';assert not new.exists();new.write_text(s)
s=p.read_text()
replace('src="./team-notes-052.js?v=156"','src="./team-notes-172.js?v=172"')
replace('</head>','''<style id="pollFilter172">
#teamPolls052 .pollFilter172{display:grid;gap:5px;margin:8px 0 12px;padding:10px;border:1px solid #e9c7d7;border-radius:12px;background:#faedf3;min-width:0}
#teamPolls052 .pollFilter172 label{display:grid;gap:4px;margin:0;min-width:0;font-size:.9rem;font-weight:700}
#teamPolls052 .pollFilter172 select{width:100%;min-width:0;max-width:100%;min-height:44px;margin:0}
#teamPolls052 .pollFilter172 p{margin:0;color:#714256;font-size:.8rem;line-height:1.45}
#teamPolls052 .pollFilter172 p:empty{display:none}
#teamPolls052 [data-poll-id][hidden]{display:none!important}
#teamPolls052 .pollState172{display:inline-block;font-size:.8rem;padding:4px 9px;border-radius:8px;background:#fce1ed;color:#84244b}
#teamPolls052 [data-poll-state172=answered] .pollState172{background:#e6f6ed;color:#176648}
#teamPolls052 [data-poll-state172=closed] .pollState172{background:#eee8eb;color:#62545c}
</style></head>''')
replace('更新171','更新172');p.write_text(s)
print('index',hashlib.sha256(p.read_bytes()).hexdigest(),'js',hashlib.sha256(new.read_bytes()).hexdigest())
