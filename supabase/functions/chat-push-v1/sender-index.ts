// Candidate separate event-driven function. No Cloudflare or provider extension.
// Verify JWT must remain true. Never deploy until guarded SQL and tests pass.
import {createChatPushSenderEdge} from './sender-handler.mjs';
const unavailable=()=>new Response('{"error":"Unavailable"}',{status:503,headers:{'Content-Type':'application/json','Cache-Control':'no-store'}});
let handler:(r:Request)=>Response|Promise<Response>=unavailable;
try{
 const project=Deno.env.get('SUPABASE_URL'),serviceKey=Deno.env.get('SUPABASE_SERVICE_ROLE_KEY');
 if(project==='https://ueyiqauadzsghsvwchhj.supabase.co'&&serviceKey&&!Deno.env.get('ECE_KEYLOG')&&typeof EdgeRuntime?.waitUntil==='function'){
  const {default:webPush}=await import('npm:web-push@3.6.7');
  handler=createChatPushSenderEdge({project,serviceKey,webPush,waitUntil:(p:Promise<void>)=>EdgeRuntime.waitUntil(p)});
 }
}catch{/* Fail closed. Never output secrets. */}
Deno.serve(handler);
