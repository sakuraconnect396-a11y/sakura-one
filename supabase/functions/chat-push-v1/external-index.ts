// Candidate replacement of v2, deploy ONLY after external scheduler gates.
// Keep verify_jwt=true, P256 signature is independently verified.
import {createChatPushExternalEdge} from './external-handler.mjs';
const unavailable=()=>new Response('{"error":"Unavailable"}',{status:503,headers:{'Content-Type':'application/json','Cache-Control':'no-store'}});
let handler:(r:Request)=>Response|Promise<Response>=unavailable;
try{
 const project=Deno.env.get('SUPABASE_URL'),serviceKey=Deno.env.get('SUPABASE_SERVICE_ROLE_KEY');
 if(project==='https://ueyiqauadzsghsvwchhj.supabase.co'&&serviceKey&&!Deno.env.get('ECE_KEYLOG')){
  const {default:webPush}=await import('npm:web-push@3.6.7');
  handler=createChatPushExternalEdge({project,serviceKey,webPush});
 }
}catch{/* fail closed, no secret in logs */}
Deno.serve(handler);
