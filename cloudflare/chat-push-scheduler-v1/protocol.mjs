// Public protocol only; key material never in source or outputs.
export const PROJECT='https://ueyiqauadzsghsvwchhj.supabase.co';
export const ENDPOINT=PROJECT+'/functions/v1/chat-push-v1';
export const UUID=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
export const NONCE=/^[0-9a-f]{64}$/;
export const COORD=/^[A-Za-z0-9_-]{43}$/;
export const SIGNATURE=/^[A-Za-z0-9_-]{86}$/;
export function encode64(buf){return btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');}
export function decode64(value){return Uint8Array.from(atob(value.replace(/-/g,'+').replace(/_/g,'/')+'='.repeat((4-value.length%4)%4)),c=>c.charCodeAt(0));}
export function signedMessage({revision,nonce,timestamp,purpose}){
 return new TextEncoder().encode('sakura-chat-external-v1\n'+ENDPOINT+'\n'+revision+'\n'+nonce+'\n'+timestamp+'\n'+purpose);
}
export function validEnvelope(e,now){
 return e&&typeof e==='object'&&Object.keys(e).sort().join(',')==='nonce,purpose,revision,signature,timestamp'
  &&UUID.test(e.revision??'')&&NONCE.test(e.nonce??'')&&SIGNATURE.test(e.signature??'')
  &&Number.isSafeInteger(e.timestamp)&&e.timestamp>=now-90&&e.timestamp<=now+15&&['probe','tick'].includes(e.purpose);
}
