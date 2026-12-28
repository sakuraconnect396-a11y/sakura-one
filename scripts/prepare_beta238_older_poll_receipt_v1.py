"""Exact beta237 -> beta238: verify an older poll in its previously loaded range."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);p=root/'index.html';old=root/'team-notes-221.js'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='479d065a1322ae80cd5a60f9f51dca886726f0bc9cfd60de33bc6cf45146ddd7'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='e8b9da1296876756435d43a86ae9529a48adec97cfe7bf797476716960a9e99f'
def rep(s,a,b):
 assert s.count(a)==1,(a[:100],s.count(a));return s.replace(a,b)
h=p.read_text();h=rep(h,'（更新237）','（更新238）');h=rep(h,'./team-notes-221.js','./team-notes-238.js')
s=old.read_text()
s=rep(s,"""  refresh.onclick=()=>{if(valid()&&!writing&&!reading)load();};
  async function write(action,payload,buttons,message){""","""  // An older displayed response needs fresh readback beyond the first 30 rows.
  // Traverse only the existing scoped list, from its first page; never replay writes.
  function olderReceipt238(id){
    const cards=[...results.querySelectorAll('[data-poll-id]')];
    const index=cards.findIndex(card=>card.dataset.pollId===id);
    const entry=pollWrites.get(key(id));
    if(index<30||!entry||entry.phase==='sending')return null;
    return {id,entry,remaining:Math.min(10,Math.floor(index/30)+2)};
  }
  refresh.onclick=()=>{
    if(!valid()||writing||reading)return;
    const older=[...results.querySelectorAll('[data-poll-id]')].slice(30).reverse().find(card=>{
      const entry=pollWrites.get(key(card.dataset.pollId));return entry&&entry.phase!=='sending';
    });
    load(null,null,older?olderReceipt238(older.dataset.pollId):null);
  };
  async function write(action,payload,buttons,message){""")
s=rep(s,"""      writing=false;
      if(valid()){syncActions();if(reload)await load();}
    }
  }
  function createForm(){""","""      writing=false;
      if(valid()){syncActions();if(reload)await load(null,null,olderReceipt238(payload.p_poll));}
    }
  }
  function createForm(){""")
s=rep(s,"""  async function load(after=null,previous=null){
    if(reading||writing)return;""","""  async function load(after=null,previous=null,restore238=null){
    if(reading||writing)return;""")
s=rep(s,"""      for(const row of rows.slice(0,30)){
        seen.add(row.id);
        const entry=pollWrites.get(key(row.id));""","""      const restored238=restore238&&rows.slice(0,30).find(row=>row.id===restore238.id);
      const confirmed238=restored238&&pollWrites.get(key(restore238.id))===restore238.entry&&restore238.entry.phase!=='rejected'&&
        (restore238.entry.action==='close'?restored238.closed:sameChoices(restored238.myChoices,restore238.entry.choices));
      for(const row of rows.slice(0,30)){
        seen.add(row.id);
        const entry=pollWrites.get(key(row.id));""")
s=rep(s,"""      if(hadFocus){const destination=added.find(card=>!card.hidden)?.querySelector('h3')||results.querySelector(':scope>button[data-parent-poll-action]')||filter;queueMicrotask(()=>{if(valid()&&destination.isConnected)destination.focus();});}""","""      if(hadFocus&&!restore238){const destination=added.find(card=>!card.hidden)?.querySelector('h3')||results.querySelector(':scope>button[data-parent-poll-action]')||filter;queueMicrotask(()=>{if(valid()&&destination.isConnected)destination.focus();});}""")
s=rep(s,"""      if([...pollWrites.keys()].some(k=>JSON.parse(k)[0]===team))status.textContent='確認できていない操作があります。投票の状態を確認してください。';
    }catch(error){""","""      if([...pollWrites.keys()].some(k=>JSON.parse(k)[0]===team))status.textContent='確認できていない操作があります。投票の状態を確認してください。';
      if(restore238){
        if(restored238){
          if(confirmed238&&!pollWrites.has(key(restore238.id))){
            const message=restore238.entry.action==='close'?'締切を確認しました。':'回答を確認しました。';
            status.textContent=message+(status.textContent?' '+status.textContent:'');
          }
          const card=added.find(node=>node.dataset.pollId===restore238.id);
          const destination=card&&!card.hidden?card.querySelector('h3'):filter;
          queueMicrotask(()=>{if(valid()&&destination?.isConnected){destination.focus();}});
        }else if(lookahead&&restore238.remaining>1){
          // Every continuation repeats validation and exact lookahead checks.
          // At most ten pages; no indefinite/background reads.
          const more=results.querySelector(':scope>button[data-parent-poll-action]');
          status.textContent='対象の投票を確認中です…';
          reading=false;
          return load(rows[29],more,{...restore238,remaining:restore238.remaining-1});
        }else{
          status.textContent='対象の投票の状態を確認できませんでした。再送はしていません。'+(lookahead?'続きの一覧から確認してください。':'');
        }
      }
    }catch(error){""")
(root/'team-notes-238.js').write_text(s);p.write_text(h)
