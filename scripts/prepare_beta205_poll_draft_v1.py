"""β204 -> β205: retain unsent poll choices only in the current session/scope."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1])
p=root/'index.html';old=root/'team-notes-189.js'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='ef2e9a230fd8cb7f53327faec84a5aff7b618d157024a1016bdea5bccd315aa9'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='743c5f619bded498817984fcba84c709ef1701cdaae4414d1215d0f1aea08b58'
s=p.read_text().replace('（更新204）','（更新205）').replace('./team-notes-189.js?v=189','./team-notes-205.js?v=205')
p.write_text(s)
s=old.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:130],s.count(a))
 s=s.replace(a,b)
rep("  let pollWrites = new Map();\n  let noteWrites", "  let pollWrites = new Map();\n  let pollDraftStores205 = new Map();\n  let noteWrites")
rep("      pollWrites = new Map();\n      noteWrites", "      pollWrites = new Map();\n      pollDraftStores205 = new Map();\n      noteWrites")
rep("""    renderTeamPolls052(pollArea, {request, team, coach, parent, valid, el, button, publishing, pollWrites});""","""    // Per mounted session/team/role only; never store draft choices in persistent storage.
    const memberScopes205=new Set(memberships.map(m=>JSON.stringify([m.teams.id,m.role])));
    for(const scope of pollDraftStores205.keys())if(!memberScopes205.has(scope))pollDraftStores205.delete(scope);
    const pollScope205=JSON.stringify([team,membership.role]);
    if(!pollDraftStores205.has(pollScope205))pollDraftStores205.set(pollScope205,new Map());
    const pollDrafts205=pollDraftStores205.get(pollScope205);
    renderTeamPolls052(pollArea, {request, team, coach, parent, valid, el, button, publishing, pollWrites,pollDrafts205});""")
rep("pollWrites = new Map()}) {\n  const rpc = (action", "pollWrites = new Map(),pollDrafts205=new Map()}) {\n  const rpc = (action")
rep("  root.append(header,status,count,filterBox,results);\n  let loadVersion", """  const draftInfo205=el('p');draftInfo205.setAttribute('role','status');draftInfo205.hidden=true;
  root.append(header,status,count,filterBox,draftInfo205,results);
  let loadVersion""")
rep("  const resetResults=()=>{results.replaceChildren();count.textContent='';filterCount.textContent='';};", """  const resetResults=()=>{results.replaceChildren();count.textContent='';filterCount.textContent='';draftInfo205.hidden=true;draftInfo205.textContent='';};
  const signature205=row=>JSON.stringify([row.title,stamp(row.createdAt),stamp(row.deadline),row.multiple,row.options]);
  function unseenDrafts205(){
    const unseen=[...pollDrafts205.keys()].filter(id=>!seen.has(id));
    if(!lookahead)for(const id of unseen)pollDrafts205.delete(id);
    draftInfo205.hidden=!lookahead||!unseen.length;
    draftInfo205.textContent=draftInfo205.hidden?'':'以前の投票に未送信の回答が'+unseen.length+'件あります。「続きの投票を表示」で確認できます。';
  }""")
rep("    pollWrites.set(key(payload.p_poll),entry);++loadVersion;", "    pollDrafts205.delete(payload.p_poll);message.closest('[data-poll-id]')?.clearDraft205?.();pollWrites.set(key(payload.p_poll),entry);++loadVersion;")
rep("        ++loadVersion;resetResults();status.textContent='投票を表示できません。", "        ++loadVersion;pollDrafts205.clear();resetResults();status.textContent='投票を表示できません。")
rep("""    const pending=el('p');pending.dataset.pollPending='';pending.setAttribute('role','status');card.append(pending);
    if(row.closed){""","""    const pending=el('p');pending.dataset.pollPending='';pending.setAttribute('role','status');card.append(pending);
    const draftNotice205=el('p');draftNotice205.dataset.pollDraftNotice205='';draftNotice205.setAttribute('role','status');draftNotice205.hidden=true;card.append(draftNotice205);
    const signature=signature205(row),stored=pollDrafts205.get(row.id);
    let choices205=row.myChoices;
    const discard205=text=>{pollDrafts205.delete(row.id);draftNotice205.hidden=false;draftNotice205.textContent=text;};
    if(stored){
      if(row.closed)discard205('締切済みのため、未送信の選択は反映されていません。');
      else if(signature!==stored.signature)discard205('投票の内容が変わりました。新しい選択肢から選び直してください。');
      else if(sameChoices(stored.choices,row.myChoices))pollDrafts205.delete(row.id);
      else if(!sameChoices(stored.baseline,row.myChoices))discard205('最新の回答が変わりました。確認して選び直してください。');
      else if(!pollWrites.has(key(row.id)))choices205=stored.choices;
    }
    if(row.closed){""")
rep("input.checked=row.myChoices.includes(i+1);", "input.checked=choices205.includes(i+1);")
rep("""    const draft=el('p');draft.setAttribute('role','status');form.append(group,draft,save);
    group.onchange=()=>{const chosen=options.flatMap((node,i)=>node.checked?[i+1]:[]),changed=!sameChoices(chosen,row.myChoices);card.dataset.pollDraft172=String(changed);draft.textContent=changed?'この選択はまだ送信されていません。':'';applyPollFilter172();};""","""    const draft=el('p');draft.setAttribute('role','status');form.append(group,draft,save);
    const paintDraft205=changed=>{card.dataset.pollDraft172=String(changed);draft.textContent=changed?'この選択はまだ送信されていません。':'';};
    paintDraft205(!sameChoices(choices205,row.myChoices));
    card.clearDraft205=()=>paintDraft205(false);
    group.onchange=()=>{
      if(!valid()||writing||reading||pollWrites.has(key(row.id)))return;
      const chosen=options.flatMap((node,i)=>node.checked?[i+1]:[]),changed=!sameChoices(chosen,row.myChoices);
      if(changed)pollDrafts205.set(row.id,{signature,baseline:[...row.myChoices],choices:chosen});
      else pollDrafts205.delete(row.id);
      draftNotice205.hidden=true;draftNotice205.textContent='';paintDraft205(changed);applyPollFilter172();unseenDrafts205();
    };""")
rep("      applyPollFilter172();\n      if(hadFocus)", "      applyPollFilter172();unseenDrafts205();\n      if(hadFocus)")
rep("if(valid()&&step===loadVersion){resetResults();status.textContent=denied(error)?'投票を見る権限を確認できません。", "if(valid()&&step===loadVersion){if(denied(error))pollDrafts205.clear();resetResults();status.textContent=denied(error)?'投票を見る権限を確認できません。")
(root/'team-notes-205.js').write_text(s)
