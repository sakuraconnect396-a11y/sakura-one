   if(coach&&r.joint_ids_v1?.length&&!r.cancelled){
    const ids=r.joint_ids_v1;
    card.append(scheduleElement037('p','参加選手（'+ids.length+'人） '+ids.map(id=>people.get(id)||'所属を確認').join('、')));
    if(r.start_date>=trainingToday039()){
     const edit=document.createElement('details'),box=scheduleElement037('div'),status=scheduleElement037('p');
     edit.append(scheduleElement037('summary','参加選手の変更・合同練習の取消'),box);
     status.setAttribute('role','status');
     const selected=new Set(ids);
     for(const a of athletes.filter(a=>a.status==='active'||ids.includes(a.id))){
      const label=scheduleElement037('label'),check=document.createElement('input');
      label.style.cssText='display:flex;align-items:center;gap:.5rem;min-height:44px';
      check.type='checkbox';check.checked=selected.has(a.id);
      check.onchange=()=>check.checked?selected.add(a.id):selected.delete(a.id);
      label.append(check,a.name);box.append(label);
     }
     let pending=false;
     async function save(cancel){
      if(pending||!current()||!card.isConnected)return;
      const next=cancel?[]:[...selected];
      if(!cancel&&!next.length){status.textContent='参加選手を選んでください。';return}
      if(!confirm(r.start_date+' '+r.title+(cancel?' を取り消しますか？':' の参加選手を変更しますか？\n'+next.map(id=>people.get(id)).join('、'))))return;
      pending=true;box.inert=true;status.textContent='保存中…';
      try{
       const result=await request('/rest/v1/rpc/change_joint_v1',{method:'POST',body:JSON.stringify({p_team:team,p_id:r.id,p_expected:ids,p_ids:next,p_cancel:cancel})});
       if(result?.team_id!==team||result.id!==r.id||result.cancelled!==cancel||!Array.isArray(result.athlete_ids)||result.athlete_ids.length!==next.length||!next.every(id=>result.athlete_ids.includes(id)))throw Error();
       if(!current())return;
       loadedYear=null;await refresh();
       if(current()&&$('team21').value===team)void loadEvents46(true);
      }catch(error){
       if(!current())return;
       if(error?.isAccessError||error?.isKnownAuthError||error?.code==='42501'){loadedYear=null;await refresh();return}
       status.textContent=error?.code==='23514'?'振替申請の状況を先に確認してください。':'保存を確認できません。予定を再取得してください。';
       status.append(scheduleButton037('再取得',()=>{loadedYear=null;void refresh()}));
      }
     }
     box.append(scheduleButton037('参加選手を保存',()=>save(false)),scheduleButton037('この日の合同練習を取り消す',()=>save(true)));
     edit.append(status);card.append(edit);
    }
   }
