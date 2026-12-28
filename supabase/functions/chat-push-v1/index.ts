// Beta-only. Keep platform verify_jwt=true; a second, single-use DB nonce
// is required, so possessing a public anon key never authorizes delivery.
import {createChatPushEdge} from './handler.mjs';
const unavailable=()=>new Response('{"error":"Unavailable"}',{status:503,headers:{'Content-Type':'application/json','Cache-Control':'no-store'}});
let handler:(r:Request)=>Response|Promise<Response>=unavailable;
try{
 const project=Deno.env.get('SUPABASE_URL'),serviceKey=Deno.env.get('SUPABASE_SERVICE_ROLE_KEY');
 // http_ece has a diagnostic ECE_KEYLOG option; never load it in that mode.
 if(project==='https://ueyiqauadzsghsvwchhj.supabase.co'&&serviceKey&&!Deno.env.get('ECE_KEYLOG')){
  const {default:webPush}=await import('npm:web-push@3.6.7');
  handler=createChatPushEdge({project,serviceKey,webPush});
 }
}catch{/* fail closed; no secret-bearing logs */}
Deno.serve(handler);
