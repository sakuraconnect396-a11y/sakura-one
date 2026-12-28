// Server-only composition. A host must explicitly approve verified isolated
// catalog/Storage contract and supply a dedicated DB pool, codec and limiter.
// This module neither reads environment secrets nor starts a network listener.
import {createNoteImagePgExecutorV1,createNoteImageSupabaseAdapterV1} from './note-image-supabase-adapter-v1.mjs';
import {createNoteImageServiceV1} from './note-image-service-v1.mjs';
import {createNoteImageHttpHandlerV1} from './note-image-http-v1.mjs';
export function createNoteImageSupabaseHandlerV1({enabled=false,verifiedCatalog=false,verifiedStorageContract=false,appOrigin,supabaseOrigin,publicKey,storageServiceKey,pool,codec,allowRequest,fetcher=fetch,now=()=>Date.now()}={}){
 if(enabled!==true||verifiedCatalog!==true||verifiedStorageContract!==true)throw Error('Note images have not been authorized for this environment');
 const executePrivate=createNoteImagePgExecutorV1({pool});
 const adapter=createNoteImageSupabaseAdapterV1({enabled,verifiedCatalog,verifiedStorageContract,origin:supabaseOrigin,publicKey,storageServiceKey,executePrivate,fetcher,now});
 const service=createNoteImageServiceV1({...adapter,codec});
 return createNoteImageHttpHandlerV1({enabled,origin:appOrigin,service,verifyUser:adapter.auth.verifyUser,allowRequest});
}
