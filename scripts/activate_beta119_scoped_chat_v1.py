"""Beta118 → beta119. New scoped chat on the exact live beta origin/backend.
Legacy history remains readable; no operator cutover or record mutation."""
from pathlib import Path
import hashlib,sys
root=Path(__file__).resolve().parent.parent;dist=Path(sys.argv[1]).resolve()/'dist'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for f,d in {
'index.html':'69c1ec1edef2ce659e9a0ec00805fbba8641a2acbcb8131d8ea6948d5fcac1bf',
'sw.js':'87c1e94a526a1f92cbe4c85c9c50aea3bc62b64fbc430d61389c720f65e67549',
'team-notes-052.js':'246f69135a7f68f600b68d97277c176ee1d9938143e458f29c57f73e0841ccb7',
'note-images-edge-v1.js':'ab2ae8c8d7a47572b89ce72f808cea9b9bb775704f44ea847a5ca7d8312cc4b4',
'note-image-edge-client-v1.js':'56d7fd42ed0e300cc97554c0da5d96b5d984eef9274218e802b5814797f6c89f',
'coach-sibling-fees-v1.mjs':'9785fbb8fd6702d536483316f55036f4750f7b6045bbc84bfb7caf6d449ed87d',
'coach-fee-enrollment-v1.mjs':'0d7a3d794ed0fe6770523647ad8d2d6ecdd5178d98ab06f411e08bbd42f32819',
'ranking-share-v1.mjs':'5686e0614fc538babb831d49005ffe2ee687e3633a726aacbe6907582eb3ceee'
}.items():assert h(dist/f)==d,f
p=dist/'index.html';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace("async function openScopedChatRehearsalV1(){\n if(!scopedChatRehearsalEnabledV1()||!token)return;","""function scopedChatLiveEnabledV1(){return location.origin==='https://sakura-one-beta.sproutingchicory65.chatgpt.site'&&base==='https://ueyiqauadzsghsvwchhj.supabase.co';}
async function openScopedChatRehearsalV1(){
 const live=scopedChatLiveEnabledV1();
 if((!live&&!scopedChatRehearsalEnabledV1())||!token)return;""")
replace("const panel=document.createElement('section');panel.id='scopedChatV1';$('tabContent49').append(panel);", "const panel=document.createElement('section');panel.id='scopedChatV1';if(live)$('teamNotes052').before(panel);else $('tabContent49').append(panel);")
replace("try{const {mountScopedChatRehearsal}=await import('./chat-scoped-rehearsal-v1.mjs');", "try{const mount=live?(await import('./chat-scoped-live-v1.mjs')).mountScopedChatLive:(await import('./chat-scoped-rehearsal-v1.mjs')).mountScopedChatRehearsal;")
replace("scopedChatDisposeV1=mountScopedChatRehearsal(panel,", "scopedChatDisposeV1=mount(panel,")
replace("()=>session===token,scopedChatRehearsalEnabledV1());", "()=>session===token,scopedChatLiveEnabledV1()?'archive':scopedChatRehearsalEnabledV1());")
replace('</head>',"""<style>
#scopedChatV1.scoped-chat-live-v1{min-width:0;margin:12px 0;padding:16px;background:#fff;border:1px solid #eed8e3;border-radius:16px;overflow-wrap:anywhere}
#scopedChatV1 :is(button,select,textarea){min-height:44px;max-width:100%;font-size:inherit}
#scopedChatV1 label{display:block;margin:10px 0;max-width:100%;overflow-wrap:anywhere}
#scopedChatV1 label>select,#scopedChatV1 label>textarea{display:block;width:100%;box-sizing:border-box}
#scopedChatV1 label>input[type=checkbox]{width:auto;min-width:24px;margin:0 8px 0 0;vertical-align:middle}
#scopedChatV1 .scoped-chat-compose-v1,#scopedChatV1 .scoped-chat-card-v1{border:1px solid #eed8e3;border-radius:12px;margin:12px 0;padding:12px;min-width:0}
#scopedChatV1 .scoped-chat-compose-v1 h4,#scopedChatV1 .scoped-chat-card-v1 h4{margin:0 0 8px;color:#9b1851}
#scopedChatV1 form button[type=submit]{width:100%;background:#a91957;color:#fff;font-weight:700}
#scopedChatV1 form button[type=submit]:disabled{background:#e8e5e6;color:#666}
</style></head>""")
replace('SAKURA ONE · β版 0.52（更新118）','SAKURA ONE · β版 0.52（更新119）')
p.write_text(s);sw=dist/'sw.js';t=sw.read_text();assert t.count('-ui118')==1;sw.write_text(t.replace('-ui118','-ui119'))
for src,dest in [('team-notes-scoped-chat-v1.js','team-notes-052.js'),('chat-scoped-live-v1.mjs','chat-scoped-live-v1.mjs')]:
 (dist/dest).write_bytes((root/src).read_bytes())
for f in ['index.html','sw.js','team-notes-052.js','chat-scoped-live-v1.mjs']:print(f,h(dist/f))
