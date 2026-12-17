import {createChatRest} from './chat-rest-v1.mjs';
import {createChatRoomController} from './chat-room-controller-v1.mjs';
export function mountChatRoomView(root,request,active,team,userId=null,{checkCutover=false}={}){
 const doc=root.ownerDocument;
 const el=(tag,text)=>{const n=doc.createElement(tag);if(text!==undefined)n.textContent=text;return n};
 const refresh=el('button','チャットを更新');refresh.type='button';
 const select=el('select'),list=el('div'),status=el('p'),form=el('form'),body=el('textarea'),send=el('button','送信');
 const archive=el('p','旧ルームは履歴のみ表示します。新しい連絡をご利用ください。');
 select.setAttribute('aria-label','チャットルーム');body.setAttribute('aria-label','メッセージ');body.required=true;body.maxLength=10000;send.type='submit';status.setAttribute('role','status');
 let alive=true,room=null,busy=false,rooms=[],selectionRevision=0, rendered=[], readIds=new Set(), readOnly=checkCutover?null:false;
 const valid=()=>alive&&active();
 const guard=()=>{if(valid())return true;if(alive)root.replaceChildren();return false};
 const sync=()=>{
  form.hidden=checkCutover&&readOnly!==false;
  archive.hidden=readOnly!==true;
  send.disabled=!valid()||!room||busy||readOnly!==false;body.disabled=send.disabled;
  for(const button of list.querySelectorAll('button'))button.disabled=!valid()||!room||busy;
 };
 const api=createChatRest(request,valid);
 let receiptRevision=0;
 const controller=createChatRoomController(api,patch=>{
  if(!guard())return;
  if('rooms' in patch){rooms=patch.rooms;select.replaceChildren();const placeholder=el('option','ルームを選択');placeholder.value='';select.append(placeholder);for(const row of rooms){const option=el('option',row.name);option.value=row.id;select.append(option)}}
  if('room' in patch){if(checkCutover)readOnly=null;selectionRevision++;room=patch.room;busy=false;body.value='';readIds.clear();}
  if('readOnly' in patch)readOnly=patch.readOnly;
  if('messages' in patch){rendered=patch.messages;render();const token=++receiptRevision,rev=selectionRevision;
   if(userId&&room&&rendered.length)api.readIds(team,room,userId,rendered.map(row=>row.id)).then(ids=>{if(guard()&&token===receiptRevision&&rev===selectionRevision){for(const id of ids)readIds.add(id);render()}}).catch(()=>{if(guard()&&token===receiptRevision&&rev===selectionRevision)status.textContent='既読情報を取得できませんでした。'});}
  function render(){list.replaceChildren();for(const row of rendered){const article=el('article');article.append(el('p',row.body),el('small',row.created_at));
   const action=(label,fn)=>{const button=el('button',label),rev=selectionRevision;button.type='button';button.onclick=()=>{if(rev===selectionRevision&&list.contains(button))return perform(fn)};article.append(button)};
   if(userId&&row.sender_id===userId){
    if(readOnly===false)action('編集',()=>{if(readOnly!==false)return false;const value=doc.defaultView.prompt('メッセージを編集',row.body);return value===null||!value.trim()?false:controller.edit(row.id,value)});
    action(checkCutover?'取り下げる':'削除',()=>doc.defaultView.confirm(checkCutover?'このメッセージを取り下げますか？':'このメッセージを削除しますか？')?controller.remove(row.id):false);
   }else if(userId){if(readIds.has(row.id))article.append(el('small','既読'));else action('既読にする',async()=>{const rev=selectionRevision;const ok=await controller.markRead(row.id);if(ok&&valid()&&rev===selectionRevision){readIds.add(row.id);render()}return ok})}
   list.append(article)}sync()}
  async function perform(fn){if(!guard()||busy||!room)return;const rev=selectionRevision;busy=true;sync();try{await fn()}catch{if(valid()&&rev===selectionRevision)status.textContent='操作できませんでした。'}finally{if(guard()&&rev===selectionRevision){busy=false;sync()}}}
  status.textContent=patch.error==='send-unconfirmed'?'送信結果を確認できません。再送前に一覧を確認してください。':patch.error==='action-unconfirmed'?'操作結果を確認できません。更新して確認してください。':patch.error?'取得できませんでした。':'';
  sync();
 },valid,{checkCutover});
 select.onchange=()=>{if(!guard())return;if(rooms.some(r=>r.id===select.value))controller.select(select.value);else{controller.clear();controller.open(team)}};
 form.onsubmit=async e=>{e.preventDefault();if(!guard()||busy||!room||readOnly!==false||!body.value.trim())return;const selected=room,revision=selectionRevision;busy=true;sync();const ok=await controller.send(body.value);if(!guard()||room!==selected||revision!==selectionRevision)return;if(ok)body.value='';busy=false;sync()};
 refresh.onclick=()=>{if(guard()&&!busy){if(room)controller.refresh();else controller.open(team)}};
 form.append(body,send);root.replaceChildren(select,refresh,status,list,form,archive);sync();controller.open(team);
 return ()=>{if(!alive)return;alive=false;controller.clear();root.replaceChildren()};
}
