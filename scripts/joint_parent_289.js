  // Keep access to team holidays independent of the joint roster service.
  for(const t of teams){
   if(!current())return;
   try{
    const events=await scheduleRows037('team_events',{team_id:'eq.'+t,event_type:'eq.practice',cancelled:'eq.false',calendar_closure:'eq.false',calendar_location_id:'is.null',event_date:'gte.'+today,title:'like.合同練習*',select:'id,team_id,event_date,start_time,title,location,cancelled',order:'event_date,id'},current);
    const rows=events.filter(e=>e.team_id===t&&e.cancelled===false&&isJoint107(e.title)&&e.event_date>=today);
    await readJoint289(rows,current,t);
    if(!current())return;
    for(const e of rows){
     if(!children.some(c=>c.team===t&&e.joint_ids_v1?.includes(c.id)))continue;
     const item=scheduleElement037('section');item.className='homeCard52';
     item.append(scheduleElement037('strong',e.title),scheduleElement037('p',[teamLabel(t),e.event_date,e.start_time?.slice(0,5),e.location].filter(Boolean).join(' ／ ')));
     root.append(item);
    }
   }catch{
    if(current())root.append(scheduleElement037('p','合同練習を確認できません。予定画面で再取得してください。'));
   }
  }
