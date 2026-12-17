// Isolated controller; legacy chat remains untouched until migration is verified.
export function createChatRoomController(api, publish, active, {checkCutover=false}={}) {
 let revision=0, team=null, room=null;
 const pending=new Set();
 const current=(g)=>active()&&g===revision;
 async function read(t,r){return checkCutover?api.history(t,r):{messages:await api.messages(t,r)};}
 const failed=()=>checkCutover?{readOnly:null,messages:[]}:{messages:[]};
 async function mutate(method,message,...args){
  if(!active()||!team||!room)return false;
  const g=revision,t=team,r=room,key=JSON.stringify([t,r]);
  if(pending.has(key))return false;pending.add(key);
  try{await api[method](t,r,message,...args);if(!current(g))return false;
   if(method!=='markRead'){const page=await read(t,r);if(current(g))publish(page);}
   return current(g);
  }catch(e){if(current(g))publish({error:'action-unconfirmed',...(checkCutover&&method!=='markRead'?failed():{})});return false;}
  finally{pending.delete(key);}
 }
 return {
  edit(message,body){return mutate('edit',message,body)},
  remove(message){return mutate('remove',message)},
  markRead(message){return mutate('markRead',message)},
  clear(){revision++;team=null;room=null;publish({rooms:[],messages:[],room:null});},
  async open(nextTeam){
   const g=++revision;team=nextTeam;room=null;
   publish({rooms:[],messages:[],room:null});
   try{const rooms=await api.rooms(nextTeam);if(current(g))publish({rooms});}
   catch(e){if(current(g))publish({rooms:[],messages:[],error:'rooms'});}
  },
  async select(nextRoom){
   if(!active()||!team)return;
   const g=++revision;room=nextRoom;
   publish({room,messages:[]});
   try{const page=await read(team,nextRoom);if(current(g))publish(page);}
   catch(e){if(current(g))publish({...failed(),error:'messages'});}
  },
  async refresh(){
   if(!active()||!team||!room)return;
   const g=++revision,t=team,r=room;
   if(checkCutover)publish({readOnly:null,messages:[]});
   try{const page=await read(t,r);if(current(g))publish(page);}
   catch(e){if(current(g))publish({...failed(),error:'messages'});}
  },
  async send(body){
   if(!active()||!team||!room)return false;
   const g=revision,t=team,r=room,key=JSON.stringify([t,r]);
   if(pending.has(key))return false;pending.add(key);
   try{await api.send(t,r,body);if(!current(g))return false;
    const page=await read(t,r);if(current(g))publish(page);return current(g);
   }catch(e){if(current(g))publish({error:'send-unconfirmed',...(checkCutover?failed():{})});return false;}
   finally{pending.delete(key);}
  }
 };
}
