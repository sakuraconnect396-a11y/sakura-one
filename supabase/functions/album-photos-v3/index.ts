// Beta-only entry point. The actual album gate is enforced by the service SQL,
// initially OFF. No storage access or album requests are allowed until then.
import jpeg from "npm:jpeg-js@0.4.4";
import { createAlbumPhotoEdgeV3 } from "./album-photo-edge-v3.mjs";
const APP="https://sakura-one-beta.sproutingchicory65.chatgpt.site";
const PROJECT="https://ueyiqauadzsghsvwchhj.supabase.co";
const url=Deno.env.get("SUPABASE_URL");
const publicKey=Deno.env.get("SUPABASE_ANON_KEY");
const storageServiceKey=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
const unavailable=()=>new Response('{"error":"Unavailable"}',{status:503,headers:{"Content-Type":"application/json","Cache-Control":"private, no-store"}});
type Handler=(request:Request)=>Promise<Response>|Response;
type Config={enabled:boolean;appOrigin:string;supabaseOrigin:string;publicKey:string;storageServiceKey:string;jpeg:typeof jpeg};
// The imported JS factory has required destructured fields; Deno's inferred
// optional-default-only signature does not capture them.
const create=createAlbumPhotoEdgeV3 as unknown as (config:Config)=>Handler;
let handler:Handler=unavailable;
try{
 if(url===PROJECT&&publicKey&&storageServiceKey)handler=create({enabled:true,appOrigin:APP,supabaseOrigin:PROJECT,publicKey,storageServiceKey,jpeg});
}catch{/* Fail closed; never log secrets or provider details. */}
Deno.serve(handler);
