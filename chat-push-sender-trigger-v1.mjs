// Candidate only. A successful scoped-chat receipt may wake best-effort push
// delivery without delaying or changing the result of the original chat send.
const UUID=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const PATH='/functions/v1/chat-push-sender-v1';
export function createChatPushConfirmedWake({getSession,request,enabled=false,checkReady=null}){
 const session=getSession(),handled=new Set();
 return (team,message)=>{
  if(!enabled||!session||getSession()!==session||!UUID.test(team??'')||!UUID.test(message??'')||handled.has(message))return;
  // Memory only and capped. Database independently suppresses replay.
  if(handled.size>=1000){const oldest=handled.values().next().value;handled.delete(oldest);}
  handled.add(message);
  const send=()=>{if(getSession()!==session)return;try{void Promise.resolve(request(PATH,{method:'POST',body:JSON.stringify({action:'wake',team,message}),keepalive:true})).catch(()=>{});}catch{/* Chat is already saved. */}};
  if(typeof checkReady==='function'){try{void Promise.resolve(checkReady(team)).then(ready=>{if(ready===true)send();}).catch(()=>{});}catch{/* No wake on uncertain state. */}}else send();
 };
}
