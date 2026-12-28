const $=id=>document.getElementById(id);
const team='sample',form=$('planner'),feedback=$('feedback'),view=$('view'),save=$('add');
const locations=[{id:'east',name:'東クラス'},{id:'west',name:'西クラス'}];
const athletes=['小4','中2','高1','小6','中1','高2'].map((grade,i)=>({grade,id:String(i),name:'架空選手 '+('ABCDEF'[i]),status:'active'}));
const links=athletes.map((a,i)=>({athlete_id:a.id,location_id:locations[Math.floor(i/3)].id}));
const people=new Map(athletes.map(a=>[a.id,a.name]));
const profileGrade157=g=>g;
const scheduleRows037=async table=>({athletes,athlete_locations:links,team_locations:locations})[table];
function scheduleElement037(tag,text=''){const el=document.createElement(tag);el.textContent=text;return el}
const trainingToday039=()=>new Date(Date.now()+32400000).toISOString().slice(0,10);
const store=new Map();
let serial=0,loadedYear;
const current=()=>!view.value;
for(const a of athletes)for(const role of ['選手','保護者'])view.add(new Option(role+' ／ '+a.name,role+a.id));
async function request(path,{body}){
 const p=JSON.parse(body);
 if(!current()||p.p_team!==team||p.p_ids.some(id=>!people.has(id)))throw Error();
 if(path.endsWith('/create_joint_v1')){
  if(p.p_dates.some(d=>[...store.values()].some(x=>x.start_date===d&&x.start_time===p.p_event.start_time&&x.joint_ids_v1.some(i=>p.p_ids.includes(i)))))throw {code:'23505'};
  return p.p_dates.map(d=>{
   const id='sample-'+(++serial);
   store.set(id,{id,start_date:d,...p.p_event,joint_ids_v1:p.p_ids});
   return {id,event_date:d,team_id:team,athlete_ids:p.p_ids};
  });
 }
 if(!path.endsWith('/change_joint_v1'))throw Error();
 const row=store.get(p.p_id);
 if(p.p_cancel)store.delete(p.p_id);else row.joint_ids_v1=p.p_ids;
 return {id:p.p_id,team_id:team,cancelled:p.p_cancel,athlete_ids:p.p_ids};
}
function refresh(){
 const coach=current(),list=$('events');list.replaceChildren();
 form.hidden=!coach;$('memo').style.display=coach?'inline-block':'none';
 for(const r of [...store.values()].sort((a,b)=>(a.start_date+a.start_time).localeCompare(b.start_date+b.start_time))){
  if(!coach&&!r.joint_ids_v1.includes(view.value.slice(-1)))continue;
  const card=scheduleElement037('article');
  card.append(scheduleElement037('strong',r.title),scheduleElement037('p',r.start_date+'　'+r.start_time+'〜'+r.end_time));
  // JOINT_EDITOR
  list.append(card);
 }
 if(!list.children.length)list.textContent=coach?'下のフォームから参加選手を選んでください。':'対象の合同練習はありません。';
}
view.onchange=refresh;
form.elements.start.min=form.elements.start.value=dates120.add(trainingToday039(),1);
const picker=scheduleTargetsV1({team,form,venue:{wrap:$('venue'),select:{}},note:{},roster:{box:{}},save,feedback,valid:current,syncKind(){},kind:{select:Object.assign(document.createElement('input'),{value:'joint'})},locations,athletes});
form.onsubmit=e=>{
 e.preventDefault();
 const {start,from,to,title}=form.elements;
 if(from.value>=to.value){feedback.textContent='終了を開始より後にしてください。';return}
 const name=title.value.trim();
 picker.submit(e,{title:name?'合同練習 ／ '+name:'合同練習',event_type:'practice',event_date:start.value,end_date:start.value,start_time:from.value,end_time:to.value},'','','',async()=>{
  refresh();feedback.textContent='確認用の予定に追加しました。';view.scrollIntoView({block:'start'});
 });
};
refresh();
