  // Share the single-write lock with both coach entry points. The batch
  // may include many days and players, so one matching row proves nothing.
  const key314=JSON.stringify([team,'coach']);
  let tx314;
  function begin314(){
   if(!valid()||directSchedulePending311.has(key314))return false;
   tx314={common:true,batch314:true,title:data.title,date:data.event_date,
    count:chosen.size,days:dates.length,phase:'sending'};
   directSchedulePending311.set(key314,tx314);
   form.directTx312=tx314;
   notifyDirectPending312();
   return true;
  }
  function finish314(confirmed){
   if(!tx314||directSchedulePending311.get(key314)!==tx314)return;
   if(confirmed)directSchedulePending311.delete(key314);
   else tx314.phase='unknown';
   notifyDirectPending312();
  }
