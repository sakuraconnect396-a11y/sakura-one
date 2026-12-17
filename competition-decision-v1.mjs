// A PATCH may be committed even if its response never arrives. Never replay it
// until a scoped read confirms the record is still pending.
export const competitionDecisionLabel={pending:'承認待ち',approved:'承認済',rejected:'未承認'};
export function mountCompetitionDecision(root,{current,write,read,onConfirmed}){
 const buttons=document.createElement('div'),approve=document.createElement('button'),reject=document.createElement('button'),
  retry=document.createElement('button'),status=document.createElement('p');
 approve.type=reject.type=retry.type='button';
 approve.textContent='承認';reject.textContent='差し戻し';retry.textContent='結果を再確認';
 status.setAttribute('role','status');retry.hidden=true;
 buttons.append(approve,reject,retry);root.append(buttons,status);
 let busy=false,verifyOnly=false,done=false;
 function draw(){
  approve.disabled=reject.disabled=busy||verifyOnly||done;
  retry.disabled=busy||done;retry.hidden=!verifyOnly||done;
 }
 async function run(choice){
  if(!current()||busy||done||(choice?verifyOnly:!verifyOnly))return;
  busy=true;verifyOnly=true;draw();
  status.textContent=choice?'更新中…':'最新の状態を確認中…';
  try{
   let latest;
   if(choice){
    try{if(await write(choice))latest=choice;}catch{/* The write may already have taken effect. */}
    if(!current())return;
   }
   if(!latest)latest=await read();
   if(!current())return;
   if(latest==='pending'){
    verifyOnly=false;status.textContent='まだ承認待ちです。必要なら、承認または差し戻しを選び直してください。';
   }else if(latest==='approved'||latest==='rejected'){
    done=true;const message='最新の状態：'+competitionDecisionLabel[latest]+'。';
    status.textContent=message;onConfirmed(message);
   }else{
    done=true;const message='この記録は表示できなくなりました。';status.textContent=message;onConfirmed(message);
   }
  }catch{
   if(current())status.textContent='更新結果を確認できません。再送せず、結果を再確認してください。';
  }finally{
   busy=false;if(current())draw();
  }
 }
 approve.onclick=()=>run('approved');reject.onclick=()=>run('rejected');retry.onclick=()=>run(null);draw();
}
