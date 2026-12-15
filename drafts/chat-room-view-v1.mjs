import {createChatRest} from './chat-rest-v1.mjs';
import {createChatRoomController} from './chat-room-controller-v1.mjs';
export function mountChatRoomView(root,request,active,team){
 const doc=root.ownerDocument;
 const el=(tag,text)=>{const n=doc.createElement(tag);if(text!==undefined)n.textContent=text;return n};
 const refresh=el('button','チャットを更新');refresh.type='button';
 const select=el('select'),list=el('div'),status=el('p'),form=el('form'),body=el('textarea'),send=el('button','送信');
 select.setAttribute('aria-label','チャットルーム');body.setAttribute('aria-label','メッセージ');body.required=true;body.maxLength=10000;send.type='submit';status.setAttribute('role','status');
 let alive=true,room=null,busy=false,rooms=[],selectionRevision=0;
 const valid=()=>alive&&active();
 const sync=()=>{send.disabled=!valid()||!room||busy;body.disabled=send.disabled};
 const controller=createChatRoomController(createChatRest(request,valid),patch=>{
  if(!valid())return;
  if('rooms' in patch){rooms=patch.rooms;select.replaceChildren();const placeholder=el('option','ルームを選択');placeholder.value='';select.append(placeholder);for(const row of rooms){const option=el('option',row.name);option.value=row.id;select.append(option)}}
  if('room' in patch){selectionRevision++;room=patch.room;busy=false;body.value='';}
  if('messages' in patch){list.replaceChildren();for(const row of patch.messages){const article=el('article');article.append(el('p',row.body),el('small',row.created_at));list.append(article)}}
  status.textContent=patch.error==='send-unconfirmed'?'送信結果を確認できません。再送前に一覧を確認してください。':patch.error?'取得できませんでした。':'';
  sync();
 },valid);
 select.onchange=()=>{if(valid()&&rooms.some(r=>r.id===select.value))controller.select(select.value);else{controller.clear();controller.open(team)}};
 form.onsubmit=async e=>{e.preventDefault();if(!valid()||busy||!room||!body.value.trim())return;const selected=room,revision=selectionRevision;busy=true;sync();const ok=await controller.send(body.value);if(!valid()||room!==selected||revision!==selectionRevision)return;if(ok)body.value='';busy=false;sync()};
 refresh.onclick=()=>{if(valid()&&!busy){if(room)controller.select(room);else controller.open(team)}};
 form.append(body,send);root.replaceChildren(select,refresh,status,list,form);sync();controller.open(team);
 return ()=>{alive=false;controller.clear();root.replaceChildren()};
}
