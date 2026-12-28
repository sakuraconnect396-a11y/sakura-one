"""Beta170 -> compact compose and clear received/sent history; no transport changes."""
from pathlib import Path
import hashlib,sys
dist=Path(sys.argv[1])/'dist';p=dist/'index.html';m=dist/'chat-scoped-foreground-162.mjs'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='369ea1b4c0cf9890fdb0485c72ffe400a1164fa81c606542dfb2d958d92c6d7b'
assert hashlib.sha256(m.read_bytes()).hexdigest()=='a92b340b1496421a4ef2d8c6ba783aaabe4df1848c34aba4c3dd7ba2624a40ef'
s=m.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:110],s.count(a))
 s=s.replace(a,b)
replace("const form=el('form'),scope=select('送信先の種類'),target=select('個人または拠点'),moreTargets=button('次の候補を読み込む');", """const form=el('form'),scope=select('送信先の種類'),target=select('個人または拠点'),moreTargets=button('次の候補を読み込む');
   const compose=el('details'),composeTitle=el('summary'),composeBadge=el('small','新規');compose.className='chatCompose171';composeBadge.className='chatComposeBadge171';composeBadge.setAttribute('aria-live','polite');
   composeTitle.append(el('strong','連絡を書く'),composeBadge);compose.append(composeTitle);
   form.setAttribute('aria-label','新しい連絡');""")
replace("send.disabled=!canSend();","""send.disabled=!canSend();
    const state=busy?'送信中':blocked()?'送信結果確認待ち':checking?'宛先確認中':stamp?'宛先確認済み':message.value.trim()?'入力中':result.textContent==='送信しました。'?'送信済み':scope.value?'宛先選択中':'新規';
    composeBadge.textContent=state;composeBadge.dataset.state=busy||blocked()?'pending':stamp?'ready':message.value.trim()?'draft':'normal';""")
replace("scope.onchange=()=>{allow.checked=false;allowLabel.hidden=!groupScope(scope.value);clearAudience();result.textContent='';loadTargets();};","scope.onchange=()=>{allow.checked=false;allowLabel.hidden=!groupScope(scope.value);result.textContent='';clearAudience();loadTargets();};")
replace("target.onchange=()=>{clearAudience();result.textContent='';};","target.onchange=()=>{result.textContent='';clearAudience();};")
replace("form.className='scoped-chat-compose-v1';form.append(el('h4','連絡を書く'),scopeLabel,targetLabel,moreTargets,allowLabel,verify,info,rosterInfo,messageLabel,send,result);frame.append(form);controlsListeners.add(controls);controls();","""form.className='scoped-chat-compose-v1';form.append(scopeLabel,targetLabel,moreTargets,allowLabel,verify,info,rosterInfo,messageLabel,send,result);compose.append(form);frame.append(compose);controlsListeners.add(controls);controls();""")
replace("""card.append(el('h4',kind+(row.target_label?' ／ '+row.target_label:'')),el('p',(row.mine?'自分':row.author_label??({coach:'コーチ',athlete:'選手',parent:'保護者'})[row.author_role]??'送信者')+' ／ '+timestamp.format(new Date(row.created_at))),
      text);""","""const direction=el('span',row.mine?'送信':'受信');direction.className='chatDirection171';
     const heading=el('h4',kind+(row.target_label?' ／ '+row.target_label:''));heading.prepend(direction,doc.createTextNode(' '));
     card.append(heading,el('p',(row.mine?'自分':row.author_label??({coach:'コーチ',athlete:'選手',parent:'保護者'})[row.author_role]??'送信者')+' ／ '+timestamp.format(new Date(row.created_at))),text);""")
new=dist/'chat-scoped-foreground-171.mjs'
assert not new.exists();new.write_text(s)
s=p.read_text()
replace("import('./chat-scoped-foreground-162.mjs')","import('./chat-scoped-foreground-171.mjs')")
replace('</head>','''<style id="chatCompact171">
#scopedChatV1 .chatCompose171{margin:8px 0 12px;border:1px solid #e9c7d7;border-radius:12px;background:#fae9f1;min-width:0}
#scopedChatV1 .chatCompose171>summary{display:flex;align-items:center;gap:8px;min-height:44px;padding:10px;color:#84244b;cursor:pointer;list-style:none;box-sizing:border-box}
#scopedChatV1 .chatCompose171>summary:before{content:'▸';font-size:.9em}
#scopedChatV1 .chatCompose171[open]>summary:before{content:'▾'}
#scopedChatV1 .chatCompose171>summary::-webkit-details-marker{display:none}
#scopedChatV1 .chatCompose171>summary strong{flex:1;min-width:0}
#scopedChatV1 .chatComposeBadge171{font-size:.76rem;line-height:1.4;max-width:52%;padding:4px 7px;border-radius:10px;background:#fff5f9;color:#84244b;overflow-wrap:anywhere}
#scopedChatV1 .chatComposeBadge171[data-state=pending]{background:#fff0d6;color:#865408}
#scopedChatV1 .chatComposeBadge171[data-state=ready]{background:#e6f6ed;color:#176648}
#scopedChatV1 .chatCompose171 .scoped-chat-compose-v1{margin:0;border:0;border-top:1px solid #e9c7d7;border-radius:0 0 12px 12px;min-width:0}
#scopedChatV1 .chatMessage161 .chatDirection171{display:inline-block;font-size:.76rem;font-weight:700;border-radius:7px;padding:3px 7px;margin-inline-end:4px;background:#f9e0ed;color:#84244b;vertical-align:middle}
#scopedChatV1 .chatMessage161[data-chat-mine161=true] .chatDirection171{background:#eac6db;color:#732048}
</style></head>''')
replace('更新170','更新171');p.write_text(s)
print('index',hashlib.sha256(p.read_bytes()).hexdigest(),'js',hashlib.sha256(new.read_bytes()).hexdigest())
