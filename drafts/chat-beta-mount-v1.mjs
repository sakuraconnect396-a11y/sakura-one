import {mountChatRoomView} from './chat-room-view-v1.mjs';
// Caller must supply the verified beta environment and current authenticated scope.
// Never infer beta from a URL or silently fall back to legacy/local storage.
export function createBetaChatMount(root,{request,getScope,betaEnabled=false,checkCutover=false}){
 let dispose=null;
 function close(){if(dispose){dispose();dispose=null;}root.replaceChildren();}
 function open(){
  close();
  if(betaEnabled!==true)return false;
  const scope=getScope();
  if(!scope?.session||!scope?.team||!scope?.membership)return false;
  const userId=scope.userId??scope.session?.user?.id??null;
  const current=()=>{const now=getScope();return now?.session===scope.session&&now?.team===scope.team&&now?.membership===scope.membership&&(now?.userId??now?.session?.user?.id??null)===userId;};
  dispose=mountChatRoomView(root,request,current,scope.team,userId,{checkCutover});
  return true;
 }
 return {open,close};
}
