// Isolated controller; legacy chat remains untouched until migration is verified.
export function createChatRoomController(api, publish, active) {
 let revision=0, team=null, room=null, sending=false;
 const current=(g)=>active()&&g===revision;
 return {
  clear(){revision++;team=null;room=null;sending=false;publish({rooms:[],messages:[],room:null});},
  async open(nextTeam){
   const g=++revision;team=nextTeam;room=null;sending=false;
   publish({rooms:[],messages:[],room:null});
   try{const rooms=await api.rooms(nextTeam);if(current(g))publish({rooms});}
   catch(e){if(current(g))publish({rooms:[],messages:[],error:'rooms'});}
  },
  async select(nextRoom){
   if(!active()||!team)return;
   const g=++revision;room=nextRoom;sending=false;
   publish({room,messages:[]});
   try{const messages=await api.messages(team,nextRoom);if(current(g))publish({messages});}
   catch(e){if(current(g))publish({messages:[],error:'messages'});}
  },
  async send(body){
   if(!active()||!team||!room||sending)return false;
   const g=revision,t=team,r=room;sending=true;
   try{await api.send(t,r,body);if(!current(g))return false;
    const messages=await api.messages(t,r);if(current(g))publish({messages});return current(g);
   }catch(e){if(current(g))publish({error:'send-unconfirmed'});return false;}
   finally{if(current(g))sending=false;}
  }
 };
}
