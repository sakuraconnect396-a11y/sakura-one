// Deployed only to the isolated beta project. Standard Edge runtime secrets
// are read inside the server, never inspected or copied into artifacts.
import jpeg from "npm:jpeg-js@0.4.4";
import { createNoteImageEdgeV1 } from "./note-image-edge-v1.mjs";
import { createNoteImageJpegCodecV1 } from "./note-image-jpeg-codec-v1.mjs";
const APP="https://sakura-one-beta.sproutingchicory65.chatgpt.site";
const PROJECT="https://ueyiqauadzsghsvwchhj.supabase.co";
const url=Deno.env.get("SUPABASE_URL");
const publicKey=Deno.env.get("SUPABASE_ANON_KEY");
const storageServiceKey=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
const unavailable=()=>new Response('{"error":"Unavailable"}',{status:503,headers:{"Content-Type":"application/json","Cache-Control":"private, no-store"}});
let handler:(request:Request)=>Promise<Response>|Response=unavailable;
try{
 if(url===PROJECT&&publicKey&&storageServiceKey)handler=createNoteImageEdgeV1({appOrigin:APP,supabaseOrigin:PROJECT,publicKey,storageServiceKey,codec:createNoteImageJpegCodecV1(jpeg)});
}catch{/* keep disabled; no secret or detailed error in logs */}
Deno.serve(handler);
