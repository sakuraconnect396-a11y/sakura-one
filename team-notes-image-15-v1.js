/* Team-wide coach notes; never import local demo notes or legacy chat rooms. */
function focusTeamNotesHeading052(root) {
  const heading = root.querySelector('h2');
  if (!heading || !heading.getClientRects().length) return;
  heading.tabIndex = -1;
  heading.focus({preventScroll:true});
  heading.scrollIntoView({block:'start'});
}
function createTeamNotes052(root, request, imageService = null, {requireAudience=false} = {}) {
  let imageDisposals = [];
  let generation = 0;
  let selected = '';
  let audienceFilters = new Map();
  let publishing = new Map();
  let pollWrites = new Map();
  let noteWrites = new Map();
  let noteDrafts = new Map(), uncertainNotes = new Map();
  let chatWrites = new Map(), chatChanges = new Map();
  const el = (tag, value) => {
    const node = document.createElement(tag);
    if (value !== undefined) node.textContent = value;
    return node;
  };
  const button = (label) => Object.assign(el('button', label), {type: 'button', className: 'soft'});
  const endpoint = '/rest/v1/team_notes_052?';
  function clear(resetTeam = false) {
    generation++;
    for(const dispose of imageDisposals)dispose();imageDisposals=[];
    root.replaceChildren();
    if (resetTeam) {
      selected = '';
      audienceFilters = new Map();
      publishing = new Map();
      pollWrites = new Map();
      noteWrites = new Map();
      noteDrafts = new Map(); uncertainNotes = new Map();
      chatWrites = new Map();chatChanges = new Map();
    }
  }
  function open(memberships, isSession, checkChatCutover = false, focus = '') {
    clear();
    const current = generation, valid = () => current === generation && isSession();
    const teamMemberships=memberships.filter(m=>m.teams.id===(memberships.some(x=>x.teams.id===selected)?selected:memberships[0]?.teams.id));
    const membership=teamMemberships.find(m=>m.role==='coach')??teamMemberships[0];
    const parent = membership?.role === 'parent';
    const heading = el('h2', parent ? 'チームからのお知らせ' : 'チームノート');
    root.append(heading);
    if (!memberships.length) {
      root.append(el('p', '参加中のチームがありません。'));
      return;
    }
    const label = el('label', parent ? '表示するチーム' : 'チーム'), select = el('select'), refresh = button('ノートを更新');
    for (const teams of new Map(memberships.map(m=>[m.teams.id,m.teams])).values()) select.add(new Option(teams.name, teams.id));
    select.value = memberships.some(m => m.teams.id === selected) ? selected : memberships[0].teams.id;
    selected = select.value;
    const rerender = (focus = '') => {
      if (!valid()) return;
      selected = select.value;
      open(memberships, isSession, checkChatCutover, focus);
    };
    select.onchange = () => rerender('team');
    refresh.onclick = () => rerender();
    const status = el('p'), shown=el('p'), results = el('div');
    shown.className='muted';
    status.setAttribute('role', 'status');
    label.append(select);
    root.append(label, refresh, status);
    {
      select.style.minHeight = refresh.style.minHeight = '44px';
      status.className = 'muted';
      root.append(el('p', 'コーチがチームに伝えたいことをまとめています。'));
    }
    root.append(shown,results);
    if (focus === 'team') select.focus({preventScroll:true});
    const team = selected;
    // An old session's completion must never unlock a newer session's form.
    const pendingNotes = noteWrites, drafts = noteDrafts, uncertain = uncertainNotes;
    const coach = membership?.role === 'coach';
    const pollArea = el('section');
    pollArea.id = 'teamPolls052';
    root.append(pollArea);
    renderTeamPolls052(pollArea, {request, team, coach, parent, valid, el, button, publishing, pollWrites});
    const chat = el('details');
    chat.id = 'teamChat052';
    const chatArea = el('section');
    const chatTitle=el('summary',checkChatCutover==='archive'?'以前の全体チャット（履歴）':'全体チャット');
    chatTitle.style.minHeight='44px';
    chat.append(chatTitle,chatArea);
    root.append(chat);
    chat.addEventListener('toggle',() => {
      if(chat.open && !chatArea.hasChildNodes() && valid()) renderTeamChat052(chatArea,{request,team,coach,parent,valid,el,button,chatWrites,chatChanges,checkChatCutover});
    });
    let invalidated = false, parentLoading = false, refreshed = false;
    let pageEpoch=0;
    const notesValid = () => !invalidated && valid();
    function invalidateNotes(message) {
      // Ignore outstanding page loads until the user refreshes the notes.
      invalidated = true;pageEpoch++;
      for(const dispose of imageDisposals)dispose();imageDisposals=[];
      results.replaceChildren();shown.textContent='';
      const rec=root.querySelector('[data-note-recovery]');if(rec)rec.replaceChildren();
      status.textContent = message;
    }
    const dateFormat = new Intl.DateTimeFormat('ja-JP', {
      year: 'numeric', month: 'long', day: 'numeric', timeZone: 'Asia/Tokyo',
    });
    const failureCopy = 'お知らせを読み込めませんでした。通信を確認してから、もう一度お試しください。';
    const retryNotes = (error) => {
      const denied=error?.isAccessError || error?.code==='42501';
      status.textContent = denied ? 'お知らせを見る権限を確認できません。所属をコーチにご確認ください。'
        : (parent ? failureCopy : 'チームノートを取得できません。通信を確認してから、もう一度お試しください。');
      refresh.textContent = parent ? 'お知らせをもう一度読み込む' : 'ノートを更新';
    };
    if (parent) refresh.textContent = 'お知らせを更新する';
    const params = {team_id: 'eq.' + team, archived:'eq.false', select:'id,team_id,archived,title,body,pinned,revision,updated_at'};
    const audiences = {all:'選手・保護者共通',athlete:'選手向け',parent:'保護者向け'};
    const roles = new Set(memberships.filter(m => m.teams.id === team).map(m => m.role));
    const readable = coach ? ['all','athlete','parent'] : ['all',...['athlete','parent'].filter(role=>roles.has(role))];
    let imageReady=null, imageAttempt=0, imagePanels=[], audienceReady = false, audienceChecked = false, audienceView = audienceFilters.get(team) || 'any';
    if(!coach&&!(roles.has('athlete')&&roles.has('parent')))audienceView='any';
    if(!['any','all','athlete','parent'].includes(audienceView))audienceView='any';
    async function verifyAudience() {
      if (audienceChecked) {
        if(audienceReady&&await request('/rest/v1/rpc/team_note_audience_ready_v1',{method:'POST',body:'{}'})!==true)throw Error('Audience authorization changed');
        return;
      }
      // Check the actual schema, not a client-side role toggle. Only the known
      // old schema may keep working as a shared notice board.
      try {
        const probe=await request(endpoint+new URLSearchParams({team_id:'eq.'+team,select:'audience',limit:'0'}));
        if (!Array.isArray(probe) || probe.length!==0) throw Error('Unexpected audience probe');
      } catch(error) {
        if (requireAudience || !['42703','PGRST204'].includes(error?.code)) throw error;
        if (!notesValid()) return;
        audienceChecked=true;
        root.insertBefore(el('p','現在は共通ノートです。選手・保護者別の公開は準備中です。'),results);
        return;
      }
      const ready=await request('/rest/v1/rpc/team_note_audience_ready_v1',{method:'POST',body:'{}'});
      if (ready!==true) throw Error('Audience authorization not verified');
      if (!notesValid()) return;
      audienceReady=true;audienceChecked=true;
      if (coach || (roles.has('athlete')&&roles.has('parent'))) {
        const filterLabel=el('label','表示するノート'), filter=el('select');
        filter.style.minHeight='44px';
        filter.append(new Option('すべて','any'),new Option('選手向け（共通を含む）','athlete'),
          new Option('保護者向け（共通を含む）','parent'),new Option('共通のみ','all'));
        filter.value=audienceView;
        filterLabel.append(filter);
        filter.onchange=()=>{if(notesValid()){audienceFilters.set(team,filter.value);rerender();}};
        root.insertBefore(filterLabel,results);
      } else {
        root.insertBefore(el('p',roles.has('parent')?'保護者向けと共通のノートを表示しています。':'選手向けと共通のノートを表示しています。'),results);
      }
    }
    function visibleAudience() {
      return audienceView==='any' ? readable : readable.filter(a=>a==='all'||a===audienceView);
    }

    const recoveryStatus=el('p');recoveryStatus.setAttribute('role','status');
    const recoveryControls=el('div'),recovery=el('div');recovery.dataset.noteRecovery='';recovery.append(recoveryStatus,recoveryControls);root.insertBefore(recovery,shown);
    const exactFields=['id','team_id','archived','title','body','pinned','revision','updated_at','audience'];
    const safeId=id=>typeof id==='string'&&/^[A-Za-z0-9_-]+$/.test(id);
    const sameNote=(actual,expected)=>actual&&expected&&
      ['id','team_id','archived','title','body','pinned','revision','audience'].every(k=>actual[k]===expected[k]);
    async function exactNote(id){
      if(!safeId(id))throw Error('Invalid note id');
      const got=await request(endpoint+new URLSearchParams({team_id:'eq.'+team,id:'eq.'+id,select:exactFields.join(','),limit:'2'}));
      if(!Array.isArray(got)||got.length!==1)throw Error('Note unavailable');
      const row=got[0];
      if(!row||row.id!==id||row.team_id!==team||typeof row.archived!=='boolean'||typeof row.title!=='string'||typeof row.body!=='string'||
       typeof row.pinned!=='boolean'||!Number.isSafeInteger(row.revision)||row.revision<1||!Object.hasOwn(audiences,row.audience))throw Error('Invalid note');
      return row;
    }
    async function reconcileNotes(){
      if(!coach||!audienceReady)return;
      recoveryStatus.textContent='';recoveryControls.replaceChildren();
      const messages=[];
      for(const [key,op] of uncertain){
        if(!key.startsWith(team+'|')||!op.audienceOperation)continue;
        op.reviewed=false;
        if(op.id){
          try{
            const actual=await exactNote(op.id);if(!notesValid())return;
            if(sameNote(actual,op.expected)){uncertain.delete(key);drafts.delete(key);messages.push('現在のノートが選択内容と一致することを確認しました。');continue;}
            op.reviewed=true;messages.push(sameNote(actual,op.base)?'現在のノートは変更前と一致しています。保持した入力を確認してください。':'別の内容・版が見つかりました。上書きせず最新の状態を確認してください。');
            const discard=button('確認した未保存の入力を破棄');discard.onclick=()=>{if(notesValid()&&uncertain.get(key)===op&&op.reviewed&&confirm('未確認の入力を破棄しますか？ 保存済みノートは変更しません。')){uncertain.delete(key);drafts.delete(key);rerender();}};recoveryControls.append(discard);
          }catch(e){if(!notesValid())return;messages.push('ノートの保存結果を確認できません。自動で再送しません。');if(e?.isAccessError||e?.code==='42501')throw e;}
        }else messages.push('新規掲載の応答がないため同じノートを特定できません。すべての公開先の一覧を最後まで確認してください。');
      }
      recoveryStatus.textContent=messages.join(' ');
    }
    const text = (tag, caption, max, val) => {
      const label = el('label', caption), field = el(tag);
      field.value = val;
      field.required = true;
      field.maxLength = max;
      if (tag === 'textarea') field.rows = 5;
      label.append(field);
      return [label, field];
    };
    const formFor = (row) => {
      const form = el('form'), [titleLabel,title] = text('input','タイトル',100,row?.title ?? '');
      const [bodyLabel,body] = text('textarea','本文',4000,row?.body ?? '');
      const pinLabel = el('label'), pin = Object.assign(el('input'), {type:'checkbox',checked:row?.pinned ?? false});
      pinLabel.append(pin, ' 上に固定');
      const save = button(row ? '変更を保存' : 'ノートを掲載');
      save.type = 'submit';
      const feedback = el('p');
      feedback.setAttribute('role','status');
      let audience;
      if (audienceReady) {
        const audienceLabel=el('label','公開先（必須）');
        audience=el('select');audience.required=true;audience.style.minHeight='44px';
        audience.append(new Option('公開先を選択',''),...Object.entries(audiences).map(([value,label])=>new Option(label,value)));
        audience.value=row?.audience||'';
        audienceLabel.append(audience);form.append(audienceLabel);
      }
      form.append(titleLabel,bodyLabel,pinLabel,save);
      const archive = row && button('ノートを取り下げ');
      if (archive) form.append(archive);
      const draftKey=team+'|'+(row ? row.id : 'new');
      const revision=row?.revision??0;
      const currentInput=()=>({title:title.value,body:body.value,pinned:pin.checked,audience:audience?.value??''});
      const initial=currentInput();
      const restore=drafts.get(draftKey);
      if(restore?.revision===revision){
        title.value=restore.value.title;body.value=restore.value.body;pin.checked=restore.value.pinned;
        if(audience)audience.value=restore.value.audience;
        form.dataset.restoreDraft='true';
      }
      const discard=button('未保存の入力を破棄');discard.style.minHeight='44px';discard.hidden=true;
      const fields=[title,body,pin,...(audience?[audience]:[])];
      function syncDraft(){
        if(!notesValid())return;
        const value=currentInput();
        if(JSON.stringify(value)===JSON.stringify(initial)){drafts.delete(draftKey);discard.hidden=true;}
        else{drafts.set(draftKey,{revision,value});discard.hidden=false;}
      }
      function syncUnknown(){
        const waiting=uncertain.has(draftKey);
        if(waiting){
          form.dataset.restoreDraft='true';
          save.disabled=true;if(archive)archive.disabled=true;
          for(const field of fields)field.disabled=true;
          feedback.textContent='保存結果を確認できません。ノートを更新し、一覧で掲載・変更の有無を確認してください。自動で再送しません。';
          discard.textContent='一覧を確認したので入力を破棄';
          discard.hidden=false;
          // A fresh read is required before the coach can explicitly release the lock.
          discard.disabled=!uncertain.get(draftKey).reviewed;
          discard.dataset.noteUnknownDiscard=draftKey;
        }else{
          save.disabled=false;if(archive)archive.disabled=false;
          for(const field of fields)field.disabled=false;
          discard.disabled=false;discard.textContent='未保存の入力を破棄';
        }
      }
      if(restore&&restore.revision!==revision){
        feedback.textContent='別の端末でノートが更新されたため、以前の未保存入力は反映していません。';
        discard.hidden=false;
      }else syncDraft();
      syncUnknown();
      form.addEventListener('input',syncDraft);form.addEventListener('change',syncDraft);
      discard.onclick=()=>{
        if(!notesValid()||discard.disabled||!confirm('未保存の入力を破棄しますか？'))return;
        drafts.delete(draftKey);uncertain.delete(draftKey);
        fields.forEach(field=>field.disabled=false);
        title.value=initial.title;body.value=initial.body;pin.checked=initial.pinned;
        if(audience)audience.value=initial.audience;
        feedback.textContent='入力を破棄しました。';syncUnknown();syncDraft();
      };
      save.style.minHeight='44px';if(archive)archive.style.minHeight='44px';
      form.append(discard,feedback);
      const writeAudience = async data=>{
        if(!notesValid()||save.disabled||uncertain.has(draftKey)||pendingNotes.has(draftKey))return;
        save.disabled=true;if(archive)archive.disabled=true;for(const field of fields)field.disabled=true;discard.disabled=true;
        feedback.textContent='現在のノートを確認中…';
        const op={audienceOperation:true,id:row?.id??null,base:row??null,expected:{...(row??{team_id:team,archived:false}),...data,revision:revision+1},reviewed:false};
        const operation=(async()=>{
          try{
            await verifyAudience();if(!notesValid())return;
            if(row){const current=await exactNote(row.id);if(!notesValid())return;if(!sameNote(current,row)){invalidateNotes('別の端末でノートが更新されました。ノートを更新してください。');return;}}
            feedback.textContent='保存中…';uncertain.set(draftKey,op);
            const filter=row?{team_id:'eq.'+team,id:'eq.'+row.id,revision:'eq.'+row.revision}:{};
            let acknowledged=false;
            try{
              const got=await request(endpoint+new URLSearchParams({...filter,select:'id,revision'}),{method:row?'PATCH':'POST',prefer:'return=representation',body:JSON.stringify(row?data:{...data,team_id:team})});
              if(Array.isArray(got)&&got.length===1&&safeId(got[0]?.id)&&(!row||got[0].id===row.id)&&got[0].revision===revision+1){
                acknowledged=true;op.id=got[0].id;op.expected.id=op.id;
              }
            }catch(e){if(e?.isAccessError||e?.code==='42501')throw e;/* read only if exact ID known */}
            if(!notesValid())return;
            if(!op.id)throw Error('Unknown new note ID');
            const result=await exactNote(op.id);if(!notesValid())return;
            if(!sameNote(result,op.expected))throw Error('Unconfirmed note');
            if(uncertain.get(draftKey)!==op)return;
            uncertain.delete(draftKey);drafts.delete(draftKey);
            feedback.textContent=acknowledged?'保存したノートを確認しました。':'現在のノートが選択内容と一致することを確認しました。';
            return true;
          }catch(e){
            if(!notesValid())return;
            if(e?.isAccessError||e?.code==='42501'){invalidateNotes('ノートの権限を確認できません。「ノートを更新」で再確認してください。');return;}
            if(uncertain.has(draftKey)){syncUnknown();return;}
            invalidateNotes('現在のノート・公開先を確認できません。保存せず、ノートを更新してください。');
          }
        })();
        pendingNotes.set(draftKey,operation);
        try{const done=await operation;if(done&&notesValid()){
          if(!row&&imageService&&op.id){
            // The newly verified note may not match the current filter.
            // Only after exact server read-back, reveal it and focus its title.
            audienceFilters.set(team,'any');rerender('note:'+op.id);
          }else rerender();
        }}
        finally{if(pendingNotes.get(draftKey)===operation)pendingNotes.delete(draftKey);if(notesValid())syncUnknown();}
      };
      const write = async (data) => {
        if(audienceReady)return writeAudience(data);
        if (!notesValid() || save.disabled || uncertain.has(draftKey) || pendingNotes.has(draftKey)) return;
        save.disabled = true;
        if (archive) archive.disabled = true;
        feedback.textContent = '保存中…';
        fields.forEach(field=>field.disabled=true); discard.disabled=true;
        try {
          const filter = row ? {team_id:'eq.' + team,id:'eq.'+row.id,revision:'eq.'+row.revision} : {};
          const operation = request(endpoint + new URLSearchParams({...filter,select:'id,revision'}), {
            method: row ? 'PATCH' : 'POST', prefer:'return=representation',
            body:JSON.stringify(row ? data : {...data,team_id:team})
          });
          pendingNotes.set(draftKey,operation);
          let result;
          try { result = await operation; }
          finally { pendingNotes.delete(draftKey); }
          if(Array.isArray(result)&&result.length===1&&typeof result[0]?.id==='string'&&(!row||result[0].id===row.id)&&Number(result[0].revision)===revision+1){drafts.delete(draftKey);uncertain.delete(draftKey);}
          if(!Array.isArray(result)||(!row&&result.length===0)||(result.length!==0&&(result.length!==1||typeof result[0]?.id!=='string'||(row&&result[0].id!==row.id)||Number(result[0].revision)!==revision+1)))uncertain.set(draftKey,{reviewed:false});
          if (!notesValid()) return;
          if (!Array.isArray(result) || result.length !== 1 || typeof result[0]?.id!=='string' || (row&&result[0].id!==row.id) || Number(result[0].revision)!==revision+1) {
            if(!Array.isArray(result)||!row||result.length!==0)uncertain.set(draftKey,{reviewed:false});
            invalidateNotes('別の端末で変更されたか、権限が変わりました。「ノートを更新」で再確認してください。');
            return;
          }
          rerender();
        } catch (error) {
          if(!error?.isAccessError&&error?.code!=='42501')uncertain.set(draftKey,{reviewed:false});
          if (!notesValid()) return;
          if (error?.isAccessError || error?.code === '42501') {
            invalidateNotes('ノートの権限を確認できません。「ノートを更新」で再確認してください。');
            return;
          }
          syncUnknown();
        } finally {
          // A POST may have committed even when its response was lost.
          if(notesValid())syncUnknown();
        }
      };
      form.onsubmit = event => {
        event.preventDefault();
        if (!title.value.trim() || !body.value.trim()) {
          feedback.textContent = 'タイトルと本文を入力してください。';
          return;
        }
        if (audienceReady&&!Object.hasOwn(audiences,audience.value)) {
          feedback.textContent='公開先を選んでください。';return;
        }
        const nextAudience=audienceReady?audience.value:'all';
        if ((!row||audienceReady&&row.audience!==nextAudience)&&!confirm(audiences[nextAudience]+'に公開します。'+(row?'公開先を変更しますか？':'掲載しますか？'))) return;
        write({title:title.value.trim(), body:body.value.trim(), pinned:pin.checked,
          ...(audienceReady?{audience:nextAudience}:{})});
      };
      if (archive) archive.onclick = () => {
        if (notesValid() && confirm('このノートを選手・保護者の一覧から取り下げますか？')) write({archived:true});
      };
      return form;
    };
    const imageStatus=el('p');imageStatus.setAttribute('role','status');imageStatus.className='muted';imageStatus.hidden=true;
    root.insertBefore(imageStatus,shown);
    function mountImagePanel(entry){
      if(!notesValid()||!entry.card.isConnected||entry.mounted||imageReady!==true||typeof mountNoteImagesV1!=='function')return;
      entry.mounted=true;imageDisposals.push(mountNoteImagesV1(entry.area,{service:imageService,team,note:entry.row,coach,valid:()=>notesValid()&&entry.card.isConnected}));
    }
    function startImageReadiness(){
      const attempt=++imageAttempt;imageStatus.hidden=false;imageStatus.textContent='画像添付の接続を確認中…（本文は先に表示します）';
      // Never wait for the image API to show text. All later image mounts
      // are bound to this precise team/session and still-visible card.
      Promise.resolve().then(()=>typeof imageService.ready==='function'?imageService.ready():!requireAudience)
        .then(ready=>ready===true&&typeof mountNoteImagesV1==='function',()=>false)
        .then(ready=>{
          if(!notesValid()||attempt!==imageAttempt)return;
          imageReady=ready;imageStatus.hidden=ready;
          imageStatus.textContent=ready?'':'画像添付を確認できません。本文は表示できます。「ノートを更新」で再確認してください。';
          if(ready)for(const entry of imagePanels)mountImagePanel(entry);
        });
    }
    const seenParentNotes = new Set();
    let lookahead=null;
    const load = async (after = null) => {
      const epoch=pageEpoch;
      await verifyAudience();
      if (!notesValid()) return;
      const paramsForPage = new URLSearchParams({...params,order:'pinned.desc,updated_at.desc,id.desc',limit:'51'});
      const allowed=visibleAudience();
      if(audienceReady){
        paramsForPage.set('select',params.select+',audience');
        if(allowed.length!==3)paramsForPage.set('audience','in.('+allowed.join(',')+')');
      }
      if (after) {
        const {pinned,updated_at,id} = after;
        const older = pinned ? 'pinned.eq.false,' : '';
        paramsForPage.set('or', '(' + older +
          'and(pinned.eq.'+pinned+',updated_at.lt.'+updated_at+'),' +
          'and(pinned.eq.'+pinned+',updated_at.eq.'+updated_at+',id.lt.'+id+'))');
      }
      const pending = [...pendingNotes].filter(([key])=>key.startsWith(team+'|')).map(([,op])=>op);
      if (pending.length) {
        status.textContent = 'ノートを掲載中…';
        await Promise.allSettled(pending);
        if (!notesValid()) return;
      }
      if(!after){
        await reconcileNotes();
        if(!notesValid())return;
        imagePanels=[];imageReady=null;
        if(audienceReady&&imageService)startImageReadiness();
        else imageReady=false;
      }
      if(!notesValid())return;
      status.textContent = parent ? 'お知らせを読み込んでいます…' : '取得中…';
      const rows = await request(endpoint + paramsForPage);
      if (!notesValid()||epoch!==pageEpoch) return;
      if (!Array.isArray(rows)) throw Error('Unexpected notes response');
      if(!after){seenParentNotes.clear();lookahead=null;}
      const ids=new Set();
      const stamp=value=>{
        const match=typeof value==='string'&&value.match(/^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,6}))?(Z|[+-]\d{2}:\d{2})$/);
        if(!match)return NaN;
        return Date.parse(match[1]+match[3])*1000+Number((match[2]||'').padEnd(6,'0'));
      };
      const older=(a,b)=>Number(a.pinned)<Number(b.pinned)||a.pinned===b.pinned&&(stamp(a.updated_at)<stamp(b.updated_at)||stamp(a.updated_at)===stamp(b.updated_at)&&a.id<b.id);
      let prev=after;
      if(rows.length>51||rows.some(row=>{
        if(!row||row.team_id!==team||row.archived!==false||typeof row.title!=='string'||typeof row.body!=='string'||
          typeof row.pinned!=='boolean'||typeof row.id!=='string'||! /^[A-Za-z0-9_-]+$/.test(row.id)||
          !Number.isSafeInteger(row.revision)||row.revision<1||!Number.isSafeInteger(stamp(row.updated_at))||
          ids.has(row.id)||seenParentNotes.has(row.id)||(prev&&!older(row,prev)))return true;
        ids.add(row.id);prev=row;return false;
      }))throw Error('Unexpected notes page');
      if(after&&rows.length&&(!lookahead||rows[0].id!==lookahead.id||rows[0].pinned!==lookahead.pinned||stamp(rows[0].updated_at)!==stamp(lookahead.updated_at)))throw Error('Unexpected notes continuation');
      rows.slice(0,50).forEach(row=>seenParentNotes.add(row.id));
      lookahead=rows[50]??null;
      shown.textContent=seenParentNotes.size+'件のお知らせを表示中'+(lookahead?'（続きあり）':'');
      if (audienceReady && rows.some(row=>!allowed.includes(row.audience))) {
        invalidateNotes('ノートの公開先を確認できません。もう一度更新してください。');return;
      }
      // The previous response included a lookahead row. An empty continuation
      // can mean that row-level access changed. Recheck from the first page.
      if (after && !rows.length) {
        for(const dispose of imageDisposals)dispose();imageDisposals=[];
        results.replaceChildren();
        return load();
      }
      if(!audienceReady&&!after){for(const [key,value] of uncertain)if(key.startsWith(team+'|'))value.reviewed=true;}
      if(audienceReady&&coach&&audienceView==='any'&&!lookahead){for(const [key,value] of uncertain)if(key.startsWith(team+'|')&&value.audienceOperation&&!value.id)value.reviewed=true;
        for(const b of results.querySelectorAll('[data-note-unknown-discard]'))if(uncertain.get(b.dataset.noteUnknownDiscard)?.reviewed)b.disabled=false;}
      status.textContent = rows.length || after
        ? (refreshed && !after ? 'お知らせを更新しました。' : '')
        : (parent ? 'コーチからのお知らせはまだありません。' : 'チームノートはまだありません。');
      if (coach && !after) {
        const create = el('details'), createSummary=el('summary','新しいノートを書く');
        createSummary.style.minHeight='44px';
        create.append(createSummary,
          el('p',audienceReady?'公開先を選んで掲載します。選手個人の情報は書かないでください。':'チーム全体に公開されます。選手個人に関する情報は書かないでください。'), formFor(null));
        if(audienceReady&&imageService){const tip=el('p','画像を添付するには、ノートを掲載し、そのノートの「画像を追加・確認」を押してください。1つのノートに最大15枚。一度に複数選択できます。');tip.className='muted';create.insertBefore(tip,create.querySelector('form'));}
        if(create.querySelector('[data-restore-draft]'))create.open=true;
        results.append(create);
      }
      let firstHeading;
      for (const row of rows.slice(0,50)) {
        const card = el('article'), body = el('p', row.body);
        card.className = 'item';
        if (audienceReady) {
          const badge=el('strong',audiences[row.audience]);badge.dataset.noteAudience=row.audience;
          badge.style.cssText='display:inline-block;background:#fcecf2;color:#8a164b;padding:4px 9px;border-radius:8px;font-size:.85rem';
          card.append(badge);
        }
        body.style.whiteSpace = 'pre-wrap';
        body.style.overflowWrap = 'anywhere';
        const title = el('h3', row.title);
        {
          card.style.overflowWrap = 'anywhere';
          title.tabIndex = -1;
          firstHeading ??= title;
          if (row.pinned) {
            const pin = el('strong', '上に固定されたお知らせ');
            card.append(pin);
          }
        }
        card.append(title);
        if (row.updated_at) {
          const date = new Date(row.updated_at);
          if (Number.isFinite(date.getTime())) {
            const updated = el('p', '更新：');
            const time = el('time', dateFormat.format(date));
            time.dateTime = date.toISOString();
            updated.className = 'muted';
            updated.append(time);
            card.append(updated);
          }
        }
        if (typeof row.body === 'string') {
          const lines = row.body.trim().split(/\r\n?|\n/);
          const intro = Array.from(lines.slice(0, 3).join('\n').trimEnd());
          if (lines.length > 3 || intro.length > 100) {
            const preview = el('p', intro.slice(0, 100).join('').trimEnd() + '…');
            preview.style.cssText = 'white-space:pre-wrap;overflow-wrap:anywhere';
            const disclosure = el('details'), summary = el('summary', '本文を読む');
            summary.style.cssText = 'min-height:44px;padding-block:.55rem;box-sizing:border-box;cursor:pointer';
            summary.setAttribute('aria-label', '本文を読む：' + row.title);
            disclosure.append(summary, body);
            disclosure.addEventListener('toggle', () => {
              const label = disclosure.open ? '本文を閉じる' : '本文を読む';
              summary.textContent = label;
              summary.setAttribute('aria-label', label + '：' + row.title);
              preview.hidden = disclosure.open;
            });
            card.append(preview, disclosure);
          } else card.append(body);
        } else card.append(body);
        // Image capability is never inferred from the audience table alone.
        // Only an independently verified backend (or synthetic fixture) may supply it.
        let imageEntry=null;
        if (audienceReady && imageService && imageReady!==false) {
          const imageArea=el('section');card.append(imageArea);
          imageEntry={card,area:imageArea,row,mounted:false};imagePanels.push(imageEntry);
        }
        if (coach) {
          const edit = el('details'), editSummary=el('summary','ノートを編集');
          editSummary.style.minHeight='44px';
          edit.append(editSummary,formFor(row));
          if(edit.querySelector('[data-restore-draft]'))edit.open=true;
          card.append(edit);
        }
        results.append(card);
        if(imageEntry)mountImagePanel(imageEntry);
        if(!after&&focus==='note:'+row.id){title.focus({preventScroll:true});title.scrollIntoView({block:'start'});}
      }
      if (rows.length > 50) {
        const more = button(parent ? 'さらにお知らせを見る' : '続きのノートを表示');
        more.style.minHeight = '44px';
        more.onclick = async () => {
          if (!notesValid() || more.disabled || parentLoading) return;
          const hadFocus = document.activeElement === more;
          setParentLoading(true);
          more.disabled = true;
          try {
            const next = await load(rows[49]);
            if (!notesValid()) return;
            const active = document.activeElement;
            more.remove();
            if (hadFocus && (active === more || active === document.body)) next?.focus();
          }
          catch (error) {
            if (!notesValid()) return;
            invalidateNotes('');
            {
              retryNotes(error);
              if (hadFocus && document.activeElement === document.body) refresh.focus();
            }
          }
          finally { more.disabled = false; setParentLoading(false); }
        };
        results.append(more);
      }
      if(!after&&focus.startsWith('note:')){
        const id=focus.slice(5);
        if(!rows.slice(0,50).some(r=>r.id===id))status.textContent='掲載しました。画像を追加するには、続きの一覧から掲載したノートを開いてください。';
        else status.textContent='掲載したノートを確認しました。画像はノート内のボタンから追加できます。';
      }
      return firstHeading;
    };
    function setParentLoading(busy) {
      parentLoading = busy;
      refresh.setAttribute('aria-disabled', String(busy));
    }
    function failed(error) {
      if (!notesValid()) return;
      invalidateNotes('');
      retryNotes(error);
    }
    const readParentNotes = () => {
      if (!notesValid() || parentLoading) return;
      setParentLoading(true);
      refresh.textContent = parent ? 'お知らせを更新する' : 'ノートを更新';
      for(const dispose of imageDisposals)dispose();imageDisposals=[];
      results.replaceChildren();shown.textContent='';
      load().catch(failed).finally(() => setParentLoading(false));
    };
    {
      refresh.onclick = () => {
        if (!valid() || parentLoading) return;
        if(invalidated&&audienceReady){rerender();return;}
        if(invalidated){invalidated=false; refreshed=true; refresh.focus({preventScroll:true});readParentNotes();return;}
        refreshed = true;
        refresh.focus({preventScroll:true});
        readParentNotes();
      };
      readParentNotes();
    }
  }
  return {clear, open};
}

/* Anonymous results are enforced and redacted by the server, not by this renderer. */
function renderTeamPolls052(root, {request, team, coach, parent = false, valid, el, button, publishing, pollWrites = new Map()}) {
  const rpc = (action, fields = {}) => request('/rest/v1/rpc/team_poll_' + action + '_052', {
    method:'POST', body:JSON.stringify({p_team:team,...fields})
  });
  const touch=node=>{node.style.minHeight='44px';return node;};
  const field = (type, label, input) => {
    const wrapper = el('label', label), node = el(type);
    Object.assign(node, input);wrapper.append(node);return [wrapper,node];
  };
  const status=el('p'), count=el('p'), results=el('div');
  status.setAttribute('role','status');count.className='muted';
  const refresh=touch(button(parent?'投票の状況を確認する':'投票を更新'));
  const dateFormat=new Intl.DateTimeFormat('ja-JP',{year:'numeric',month:'long',day:'numeric',timeZone:'Asia/Tokyo'});
  root.append(el('h2',parent?'チームからの投票':'チーム投票'),refresh,status,count,results);
  let loadVersion=0,reading=false,writing=false,lookahead=null;
  const key=id=>JSON.stringify([team,id]);
  const seen=new Set();
  const stamp=value=>{
    const m=typeof value==='string'&&value.match(/^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,6}))?(Z|[+-]\d{2}:\d{2})$/);
    return m?Date.parse(m[1]+m[3])*1000+Number((m[2]||'').padEnd(6,'0')):NaN;
  };
  const older=(a,b)=>stamp(a.createdAt)<stamp(b.createdAt)||stamp(a.createdAt)===stamp(b.createdAt)&&a.id<b.id;
  const sameChoices=(a,b)=>a.length===b.length&&a.every(n=>b.includes(n));
  const denied=error=>error?.isAccessError||error?.code==='42501';
  const resetResults=()=>{results.replaceChildren();count.textContent='';};
  const pendingText=entry=>!entry?'':entry.action==='close'
    ? entry.phase==='sending'?'投票を締め切っています…':entry.phase==='rejected'?'締切を受け付けられませんでした。状況を確認してください。':'締切の状態を確認できません。一覧を更新して確認してください。再送はできません。'
    : entry.phase==='sending'?'回答を送信しています…':entry.phase==='rejected'?'回答を受け付けられませんでした。状況を確認してください。':'回答が反映されたか確認できません。一覧を更新して確認してください。再送はできません。';
  function syncActions(){
    refresh.disabled=writing||reading;
    results.querySelectorAll('[data-parent-poll-action]').forEach(node=>{
      const card=node.closest('[data-poll-id]');
      node.disabled=writing||reading||!!(card&&pollWrites.has(key(card.dataset.pollId)));
    });
    results.querySelectorAll('[data-poll-id]').forEach(card=>{
      const msg=card.querySelector('[data-poll-pending]');
      if(msg)msg.textContent=pendingText(pollWrites.get(key(card.dataset.pollId)));
    });
    const create=results.querySelector('[data-poll-create]');
    if(create){
      const entry=publishing.get(team);
      const locked=entry&&entry.phase!=='draft';
      create.querySelectorAll('input,textarea,button[type=submit]').forEach(node=>node.disabled=writing||reading||!!locked);
      const release=create.querySelector('[data-poll-discard]');
      if(release)release.disabled=writing||reading||!!(locked&&!entry.reviewed);
    }
  }
  refresh.onclick=()=>{if(valid()&&!writing&&!reading)load();};
  async function write(action,payload,buttons,message){
    if(!valid()||buttons[0].disabled||writing||reading||pollWrites.has(key(payload.p_poll)))return;
    const entry={action,phase:'sending',choices:action==='vote'?[...payload.p_choices].sort((a,b)=>a-b):[]};
    pollWrites.set(key(payload.p_poll),entry);++loadVersion;writing=true;status.textContent='';syncActions();
    let reload=false;
    try{
      const result=await rpc(action,payload);
      if(result!==true)throw Error('Unexpected result');
      entry.phase='acknowledged';reload=true;
    }catch(error){
      entry.phase=denied(error)||error?.code==='22023'?'rejected':'unknown';
      if(valid()&&denied(error)){
        ++loadVersion;resetResults();status.textContent='投票を表示できません。チームへの参加状況をご確認ください。';
      }else if(valid()&&entry.phase==='rejected')message.textContent='操作を受け付けられませんでした。投票の状態を確認してください。';
    }finally{
      writing=false;
      if(valid()){syncActions();if(reload)await load();}
    }
  }
  function createForm(){
    const box=el('details'), form=el('form'), msg=el('p');
    box.dataset.pollCreate='';msg.setAttribute('role','status');
    const [lt,title]=field('input','投票タイトル',{required:true,maxLength:120});
    const [lo,options]=field('textarea','選択肢（1行に1つ、2〜10件）',{required:true,rows:4,maxLength:1210});
    const [ld,due]=field('input','締切日（日本時間・当日中）',{required:true,type:'date'});
    const [lm,multi]=field('input','複数回答を許可',{type:'checkbox'});
    const submit=touch(button('匿名投票を掲載'));submit.type='submit';
    const discard=touch(button('未保存の入力を破棄'));discard.dataset.pollDiscard='';
    box.append(touch(el('summary','新しい投票を作る')),el('p','チーム全員への匿名投票です。締切後、3人以上の回答がある場合に合計だけを表示します。'),form);
    form.append(lt,lo,ld,lm,submit,discard,msg);
    for(const input of [title,options,due]){input.style.maxWidth='100%';input.style.boxSizing='border-box';}
    const restored=publishing.get(team);
    const values=()=>({title:title.value,options:options.value,due:due.value,multi:multi.checked});
    if(restored?.draft){
      Object.assign(title,{value:restored.draft.title});options.value=restored.draft.options;due.value=restored.draft.due;multi.checked=restored.draft.multi;box.open=true;
      if(restored.phase!=='draft'){
        msg.textContent='掲載結果を確認できません。一覧の掲載内容を確認してください。自動で再送しません。';
        discard.textContent='一覧を確認したので入力を破棄';
      }
    }
    discard.hidden=!restored;
    const saveDraft=()=>{if(!valid()||publishing.has(team)&&publishing.get(team).phase!=='draft')return;publishing.set(team,{phase:'draft',draft:values()});discard.hidden=false;};
    form.addEventListener('input',saveDraft);form.addEventListener('change',saveDraft);
    discard.onclick=()=>{
      if(!valid()||discard.disabled||!confirm('未保存の入力を破棄しますか？'))return;
      publishing.delete(team);form.reset();discard.hidden=true;discard.textContent='未保存の入力を破棄';msg.textContent='入力を破棄しました。';syncActions();
    };
    form.onsubmit=e=>{
      e.preventDefault();
      if(!valid()||submit.disabled||writing||reading||(publishing.has(team)&&publishing.get(team).phase!=='draft'))return;
      const list=options.value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean);
      if(!title.value.trim()||list.length<2||list.length>10||list.some(x=>x.length>120)||new Set(list.map(x=>x.toLowerCase())).size!==list.length){
        msg.textContent='タイトルと、異なる選択肢を2〜10件入力してください。';return;
      }
      const deadline=new Date(due.value+'T00:00:00+09:00');
      if(!Number.isFinite(deadline.getTime())||deadline.getTime()+86400000<=Date.now()){msg.textContent='今日以降の締切日を選んでください。';return;}
      if(!confirm('選手・保護者が回答できる匿名投票を掲載しますか？'))return;
      const payload={p_title:title.value.trim(),p_options:list,p_multi:multi.checked,p_deadline:new Date(deadline.getTime()+86400000).toISOString()};
      const entry={phase:'sending',draft:values(),payload,reviewed:false};
      publishing.set(team,entry);syncActions();
      entry.promise=(async()=>{
        try{
          const id=await rpc('create',payload);
          if(typeof id!=='string'||! /^[A-Za-z0-9_-]+$/.test(id))throw Error('Unexpected poll ID');
          entry.id=id;entry.phase='acknowledged';
        }catch(error){entry.phase=denied(error)||error?.code==='22023'?'rejected':'unknown';}
      })();
      load();
    };
    return box;
  }
  function cardFor(row){
    const card=el('article'),form=el('form'),group=el('fieldset'),msg=el('p');
    card.className='item';card.dataset.pollId=row.id;card.style.overflowWrap='anywhere';msg.setAttribute('role','status');
    const heading=el('h3',row.title);heading.tabIndex=-1;card.append(heading);
    card.append(el('strong',row.closed?'締め切りました':row.myChoices.length?'回答済み':'まだ回答していません'),
      el('p','回答期限：'+dateFormat.format(new Date(Date.parse(row.deadline)-1))+'（日本時間） ／ 匿名'),
      el('p','掲載：'+dateFormat.format(new Date(row.createdAt))));
    if(row.myChoices.length)card.append(el('p','送信済みの回答：'+row.myChoices.map(n=>row.options[n-1]).join('、')));
    const pending=el('p');pending.dataset.pollPending='';pending.setAttribute('role','status');card.append(pending);
    if(row.closed){
      if(!Array.isArray(row.totals))card.append(el('p','回答が3人未満のため、結果は表示されません。'));
      else{const list=el('ul');row.options.forEach((name,i)=>list.append(el('li',name+'：'+row.totals[i]+'票')));card.append(list);}
      return card;
    }
    group.append(el('legend',row.multiple?'当てはまるものを選んでください（複数選べます）':'1つ選んでください'));group.style.minWidth='0';
    const options=row.options.map((name,i)=>{
      const label=el('label'), input=el('input');input.type=row.multiple?'checkbox':'radio';input.name='poll-'+row.id;input.checked=row.myChoices.includes(i+1);
      Object.assign(label.style,{display:'flex',alignItems:'center',gap:'.5em',minHeight:'44px'});
      Object.assign(input.style,{width:'auto',margin:'0',flexShrink:'0'});input.dataset.parentPollAction='';
      label.append(input,' '+name);group.append(label);return input;
    });
    const save=touch(button(row.myChoices.length?'回答の変更を送信する':'回答を送信する'));save.type='submit';
    const clear=touch(button('回答を取り消す')),close=touch(button('投票を締め切る'));
    save.dataset.parentPollAction=clear.dataset.parentPollAction=close.dataset.parentPollAction='';
    const draft=el('p');draft.setAttribute('role','status');form.append(group,draft,save);
    group.onchange=()=>{const chosen=options.flatMap((node,i)=>node.checked?[i+1]:[]);draft.textContent=sameChoices(chosen,row.myChoices)?'':'この選択はまだ送信されていません。';};
    if(row.myChoices.length)form.append(clear);
    if(coach)form.append(close);
    card.append(form,msg);const actions=[save,clear,close];
    form.onsubmit=e=>{e.preventDefault();const choices=options.flatMap((node,i)=>node.checked?[i+1]:[]);if(!choices.length){msg.textContent='選択肢を選んでください。';return;}write('vote',{p_poll:row.id,p_choices:choices},actions,msg);};
    clear.onclick=()=>{if(valid()&&confirm('この投票の自分の回答を取り消しますか？'))write('vote',{p_poll:row.id,p_choices:[]},actions,msg);};
    close.onclick=()=>{if(coach&&valid()&&confirm('回答の受け付けを終了しますか？'))write('close',{p_poll:row.id},actions,msg);};
    return card;
  }
  async function load(after=null,previous=null){
    if(reading||writing)return;
    const hadFocus=previous&&document.activeElement===previous;
    const step=++loadVersion;reading=true;syncActions();
    try{
      const pending=publishing.get(team);
      if(pending?.phase==='sending'){
        resetResults();status.textContent='投票を掲載中…';
        await pending.promise;
        if(!valid()||step!==loadVersion)return;
      }
      status.textContent='投票を読み込んでいます…';
      const rows=await rpc('list',after?{p_before:after.createdAt,p_cursor:after.id}:{});
      if(!valid()||step!==loadVersion)return;
      if(!Array.isArray(rows))throw Error('Unexpected result');
      if(!after){seen.clear();lookahead=null;}
      const ids=new Set();let prev=after;
      if(rows.length>31||rows.some(row=>{
        if(!row||typeof row.id!=='string'||! /^[A-Za-z0-9_-]+$/.test(row.id)||
          ('team_id' in row&&row.team_id!==team)||typeof row.title!=='string'||!row.title.trim()||
          !Number.isSafeInteger(stamp(row.deadline))||!Number.isSafeInteger(stamp(row.createdAt))||
          typeof row.closed!=='boolean'||typeof row.multiple!=='boolean'||!Array.isArray(row.options)||row.options.length<2||row.options.length>10||
          row.options.some(x=>typeof x!=='string'||!x.trim())||!Array.isArray(row.myChoices)||
          row.myChoices.some(n=>!Number.isInteger(n)||n<1||n>row.options.length)||
          new Set(row.myChoices).size!==row.myChoices.length||(!row.multiple&&row.myChoices.length>1)||
          (!row.closed&&row.totals!=null)||(row.closed&&row.totals!=null&&(!Array.isArray(row.totals)||row.totals.length!==row.options.length||row.totals.some(n=>!Number.isSafeInteger(n)||n<0)||row.totals.reduce((a,b)=>a+b,0)<3))||
          ids.has(row.id)||seen.has(row.id)||(prev&&!older(row,prev)))return true;
        ids.add(row.id);prev=row;return false;
      }))throw Error('Unexpected poll page');
      if(after&&rows.length&&(!lookahead||lookahead.id!==rows[0].id||stamp(lookahead.createdAt)!==stamp(rows[0].createdAt)))throw Error('Unexpected continuation');
      if(after&&!rows.length){resetResults();reading=false;return load();}
      for(const row of rows.slice(0,30)){
        seen.add(row.id);
        const entry=pollWrites.get(key(row.id));
        if(entry&&entry.phase!=='sending'&&(entry.phase==='rejected'||(entry.action==='close'?row.closed:sameChoices(row.myChoices,entry.choices))))pollWrites.delete(key(row.id));
      }
      lookahead=rows[30]??null;
      if(coach&&pending&&pending.phase!=='draft'&&pending.phase!=='sending'){
        const match=rows.find(row=>row.id===pending.id);
        if(pending.phase==='acknowledged'&&match&&match.title===pending.payload.p_title&&match.multiple===pending.payload.p_multi&&stamp(match.deadline)===stamp(pending.payload.p_deadline)&&JSON.stringify(match.options)===JSON.stringify(pending.payload.p_options)){
          publishing.delete(team);
          if(after)results.querySelector('[data-poll-create]')?.replaceWith(createForm());
        }
        else pending.reviewed=true;
      }
      if(!after){resetResults();if(coach)results.append(createForm());}
      previous?.remove();
      let firstHeading;
      rows.slice(0,30).forEach(row=>{const card=cardFor(row);firstHeading??=card.querySelector('h3');results.append(card);});
      if(lookahead){
        const more=touch(button('続きの投票を表示'));more.dataset.parentPollAction='';
        more.onclick=()=>{if(valid()&&!more.disabled&&!reading&&!writing)load(rows[29],more);};results.append(more);
      }
      if(hadFocus)firstHeading?.focus();
      count.textContent=seen.size+'件の投票を表示中'+(lookahead?'（続きあり）':'');
      status.textContent=rows.length||after?'':parent?'回答できる投票はまだありません。':'チーム投票はまだありません。';
      if([...pollWrites.keys()].some(k=>JSON.parse(k)[0]===team))status.textContent='確認できていない操作があります。投票の状態を確認してください。';
    }catch(error){
      if(valid()&&step===loadVersion){resetResults();status.textContent=denied(error)?'投票を見る権限を確認できません。所属をコーチにご確認ください。':'投票を読み込めませんでした。もう一度更新してご確認ください。';}
    }finally{if(step===loadVersion){reading=false;if(valid())syncActions();}}
  }
  load();
}

function renderTeamChat052(root, {request, team, coach, parent=false, valid, el, button, chatWrites, chatChanges, checkChatCutover}) {
  const rpc = (method,payload={}) => request('/rest/v1/rpc/team_messages_'+method+'_052',{
    method:'POST',body:JSON.stringify({p_team:team,...payload})
  });
  const input = (tag, caption, settings={}) => {
    const label=el('label',caption), node=Object.assign(el(tag),settings);
    label.append(node);return [label,node];
  };
  const touch = node => {node.style.minHeight='44px';node.style.maxWidth='100%';return node;};
  const status=el('p'), list=el('div'), form=el('form'), refresh=touch(button('チャットを読み直す'));
  const dateFormat=new Intl.DateTimeFormat('ja-JP',{
    month:'long',day:'numeric',year:'numeric',hour:'2-digit',minute:'2-digit',timeZone:'Asia/Tokyo'
  });
  status.setAttribute('role','status');
  const [nameLabel,name]=input('input','投稿に表示する名前（任意）',{maxLength:40});
  const [bodyLabel,body]=input('textarea','メッセージ',{rows:3,required:true,maxLength:2000});
  const send=touch(button('チーム全体に送信')),feedback=el('p');
  send.type='submit';feedback.setAttribute('role','status');
  form.append(el('p','在籍中の選手と紐付け済みの保護者を含む、チーム全体に表示されます。連絡先などの個人情報は書かないでください。'),
    nameLabel,bodyLabel,send,feedback);
  const archiveNote=el('p',parent?'ここでは以前のメッセージだけ読めます。新しく送るときは「チームチャット」を開いてください。':'旧チャットは履歴のみ表示します。新規投稿は「チームチャット」をお使いください。');
  let readOnly=null, reading=false;
  archiveNote.hidden=true;
  form.hidden=readOnly!==false;
  root.append(archiveNote,form);
  root.append(el('p','メッセージは新しい順です。下に進むと以前のメッセージを読めます。時刻は日本時間です。'));
  const pendingStatus=el('p');
  pendingStatus.setAttribute('role','status');
  const count=el('p'), discard=touch(button('未確認の送信内容を破棄'));
  count.className='muted';discard.hidden=true;
  root.append(refresh,status,pendingStatus,discard,count,list);
  const seen = new Set();
  let lookahead=null, sendConfirmed=false;
  function syncSend(){
    const entry=chatWrites.get(team);
    send.disabled=reading||readOnly!==false||!!entry?.operation;
    send.textContent=entry&&!entry.operation?'同じメッセージを再送する':'チーム全体に送信';
    discard.hidden=!entry||!!entry.operation||reading||readOnly!==false;
  }
  function clarifyPending(rows=[]){
    const entry=chatWrites.get(team);
    if(entry&&!entry.operation&&rows.some(row=>row.mine===true&&row.id===entry.id&&row.body===entry.message&&(row.label||'')===entry.label)){
      if(body.value.trim()===entry.message&&name.value.trim()===entry.label)body.value='';
      chatWrites.delete(team);sendConfirmed=true;feedback.textContent='';
    }
    const pending=chatWrites.get(team);
    pendingStatus.textContent=pending?.operation?'メッセージを送信しています…'
      :pending?'送信結果がまだ確認できません。履歴を読み直し、同じ内容だけ再送できます。'
      :sendConfirmed?'送信したメッセージを履歴で確認しました。':'';
    syncSend();
  }
  discard.onclick=()=>{
    const entry=chatWrites.get(team);
    if(!valid()||reading||readOnly!==false||!entry||entry.operation)return;
    if(!confirm('送信済みかは確認できていません。未確認の内容を破棄しますか？'))return;
    chatWrites.delete(team);sendConfirmed=false;
    if(body.value.trim()===entry.message&&name.value.trim()===entry.label)body.value='';
    feedback.textContent='未確認の内容を破棄しました。履歴に送信済みのメッセージが残っている場合があります。';
    clarifyPending();
  };
  const stamp=value=>{
    const m=typeof value==='string'&&value.match(/^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,6}))?(Z|[+-]\d{2}:\d{2})$/);
    return m?Date.parse(m[1]+m[3])*1000+Number((m[2]||'').padEnd(6,'0')):NaN;
  };
  const later=(a,b)=>stamp(a.sentAt)>stamp(b.sentAt)||(stamp(a.sentAt)===stamp(b.sentAt)&&a.id>b.id);
  let generation=0;
  refresh.onclick=()=>{if(valid())load();};
  const focusAfterMore=(origin,target)=>{
    if(origin?.focused&&valid()&&root.closest('details')?.open&&
       (document.activeElement===origin.node||document.activeElement===document.body))target?.focus();
  };
  const changing=chatChanges.get(team)||new Map();
  chatChanges.set(team,changing);
  const changeStatus=el('div');changeStatus.setAttribute('role','status');root.insertBefore(changeStatus,list);
  function showChanges(rows=[]){
    changeStatus.replaceChildren();
    for(const [id,entry] of changing){
      if(entry.saving)continue;
      const row=rows.find(r=>r.id===id);
      if(entry.args.p_action==='edit'&&row?.mine===true&&row.revision===entry.args.p_revision+1&&row.body===entry.args.p_body){
        changing.delete(id);changeStatus.append(el('p','編集した内容を履歴で確認しました。'));continue;
      }
      if(row)entry.verified=true;
      const notice=el('p',entry.args.p_action==='archive'
        ?'取り下げの結果が未確認です。一覧にない場合も結果を確定できません。'
        :'編集結果が未確認です。読み直した内容を確認してください。');
      const forget=touch(button('未確認の表示を閉じる'));
      forget.disabled=reading||readOnly===null;
      forget.onclick=()=>{
        if(!valid()||reading||readOnly===null||changing.get(id)!==entry||entry.saving)return;
        if(!confirm('操作結果は確定していません。未確認の表示を消しますか？'))return;
        changing.delete(id);load();
      };
      changeStatus.append(notice,forget);
    }
  }
  async function write(args,controls) {
    const id=args.p_id, previous=changing.get(id);
    if(!valid()||reading||readOnly===null||previous||(args.p_action==='edit'&&readOnly!==false))return;
    const entry={args,saving:true};
    changing.set(id,entry);
    controls.buttons.forEach(b=>b.disabled=true);
    controls.msg.textContent='保存中…';
    try{
      const result=await rpc('write',args);
      if(changing.get(id)===entry)changing.delete(id);
      if(!valid())return;
      if(result!==true){
        list.replaceChildren();
        feedback.textContent='投稿が変更または取り下げられたため、操作を反映できませんでした。';
      }
      await load();
    }catch(error){
      entry.saving=false;
      if(!valid())return;
      ++generation;reading=false;refresh.disabled=false;
      list.replaceChildren();count.textContent='';readOnly=null;form.hidden=true;archiveNote.hidden=true;syncSend();
      if(error?.isAccessError||error?.code==='42501'){
        if(checkChatCutover)return load();
        status.textContent='チャットを表示できません。チームの登録状況を確認してください。';
      }else status.textContent='保存結果を確認できません。読み直してメッセージの内容を確認してください。再送はしていません。';
      showChanges();
    }
  }
  async function followSend(entry){
    send.disabled=true;
    feedback.textContent='送信中…';
    const sent=await entry.operation;
    if(!valid())return;
    if(sent){
      if(body.value.trim()===entry.message&&name.value.trim()===entry.label)body.value='';
      feedback.textContent='送信しました。';
    }else{
      feedback.textContent='送信結果を確認できません。もう一度送る前に「チャットを読み直す」で確認してください。';
    }
    await load();
  }
  form.onsubmit=e=>{
    e.preventDefault();
    const message=body.value.trim(),label=name.value.trim();
    if(!message){feedback.textContent='メッセージを入力してください。';return;}
    const previous=chatWrites.get(team);
    if(!valid()||reading||readOnly!==false||send.disabled||previous?.operation)return;
    if(previous&&(previous.message!==message||previous.label!==label)){feedback.textContent='先に未確認の送信内容を確認してください。別の内容はまだ送れません。';return;}
    sendConfirmed=false;
    // Reuse the server's idempotency key after a lost response, even on re-entry.
    const entry=previous&&previous.message===message&&previous.label===label
      ? previous : {message,label,id:crypto.randomUUID()};
    chatWrites.set(team,entry);
    entry.operation=rpc('write',{p_id:entry.id,p_action:'send',p_body:message,p_label:label})
      .then(result=>result===true,()=>false)
      .then(sent=>{
        entry.operation=null;
        if(sent&&chatWrites.get(team)===entry)chatWrites.delete(team);
        return sent;
      });
    followSend(entry);
  };
  function card(row){
    const box=el('article'), head=el('p'), message=el('p',row.body), msg=el('p');
    box.className='item';box.style.minWidth='0';box.tabIndex=-1;message.style.whiteSpace='pre-wrap';message.style.overflowWrap='anywhere';
    msg.setAttribute('role','status');
    head.append(el('strong',({coach:'コーチ',athlete:'選手',parent:'保護者'})[row.role]??'チームメンバー'));
    if(row.label)head.append(' ／ 投稿名：'+row.label);
    if(row.mine)head.append('（自分）');
    {
      const date=new Date(row.sentAt);
      if(Number.isFinite(+date)){
        const time=el('time',dateFormat.format(date));time.dateTime=date.toISOString();
        time.style.display='block';head.append(time);
      }
      if(row.revision>1)head.append('編集済み');
      head.style.overflowWrap='anywhere';
    }
    box.append(head,message);
    const controls={buttons:[],msg};
    if(row.mine&&readOnly===false){
      const editor=el('details'),editForm=el('form');
      const [editLabel,edit]=input('textarea','編集するメッセージ',{rows:3,required:true,maxLength:2000,value:changing.get(row.id)?.args.p_action==='edit'&&changing.get(row.id)?.args.p_revision===row.revision?changing.get(row.id).args.p_body:row.body});
      const save=touch(button('編集を保存'));save.type='submit';
      controls.buttons.push(save);
      editForm.append(editLabel,save);editor.append(el('summary','メッセージを編集'),editForm);box.append(editor);
      editForm.onsubmit=e=>{
        e.preventDefault();
        if(edit.value.trim())write({p_id:row.id,p_action:'edit',p_body:edit.value.trim(),p_revision:row.revision},controls);
        else msg.textContent='メッセージを入力してください。';
      };
    }
    if(row.mine||coach){
      const withdraw=touch(button('メッセージを取り下げ'));
      withdraw.onclick=()=>{
        if(valid()&&confirm('チーム全体のチャットから取り下げますか？'))
          write({p_id:row.id,p_action:'archive',p_revision:row.revision},controls);
      };
      controls.buttons.push(withdraw);
      box.append(withdraw);
    }
    if(changing.has(row.id)){
      controls.buttons.forEach(b=>b.disabled=true);
      msg.textContent=changing.get(row.id).saving?'保存中…':'操作結果が未確認です。先に確認してください。';
    }
    box.append(msg);return box;
  }
  async function load(cursor=null, previous=null){
    const step=++generation;
    reading=true;clarifyPending();refresh.disabled=true;showChanges();
    if(!cursor){list.replaceChildren();count.textContent='';}
    status.textContent='メッセージを読み込んでいます…';
    try{
      const page=cursor?{p_before:cursor.sentAt,p_cursor:cursor.id}:{};
      const state=checkChatCutover
        ?await request('/rest/v1/rpc/list_legacy_team_chat_v1',{method:'POST',body:JSON.stringify({p_team:team,...page})})
        :{read_only:false,messages:await rpc('list',page)};
      if(!valid()||step!==generation)return;
      if(typeof state?.read_only!=='boolean'||!Array.isArray(state.messages))throw Error('Unexpected legacy history');
      const {messages:rows,read_only:serverFlag}=state;
      const flag=serverFlag||checkChatCutover==='archive';
      const changed=readOnly!==null&&readOnly!==flag;
      // Preserve the original RPC and cutover behavior. Validate the history before showing it.
      {
        if(!cursor||changed){seen.clear();lookahead=null;}
        const ids=new Set();
        if(rows.length>31||rows.some(row=>!row||typeof row.id!=='string'||!/^[A-Za-z0-9_-]+$/.test(row.id)
          ||typeof row.body!=='string'||!['coach','athlete','parent'].includes(row.role)||typeof row.mine!=='boolean'
          ||(row.label!=null&&typeof row.label!=='string')||!Number.isInteger(row.revision)||row.revision<1
          ||!Number.isFinite(stamp(row.sentAt))||(row.team_id!=null&&row.team_id!==team)
          ||seen.has(row.id)||ids.has(row.id)||(ids.add(row.id),false)))throw Error('Unexpected history page');
        if(rows.some((row,i)=>i>0&&!later(rows[i-1],row)))throw Error('Unexpected history order');
        if(cursor&&!changed&&rows.length&&(!lookahead||lookahead.id!==rows[0].id||stamp(lookahead.sentAt)!==stamp(rows[0].sentAt)||!later(cursor,rows[0])))throw Error('Unexpected continuation');
        lookahead=rows[30]??null;
        rows.slice(0,30).forEach(row=>seen.add(row.id));
      }
      readOnly=flag;
      form.hidden=flag;
      archiveNote.hidden=!flag;
      if(cursor&&(changed||!rows.length)){
        list.replaceChildren();
        focusAfterMore(previous,refresh);
        return load();
      }
      if(!cursor)list.replaceChildren();
      previous?.node.remove();
      reading=false;showChanges(rows.slice(0,30));
      const cards=rows.slice(0,30).map(card);list.append(...cards);
      if(rows.length>30){
        const more=touch(button('以前のメッセージを読む'));
        more.onclick=()=>{
          if(!valid()||more.disabled)return;
          const focused=more===document.activeElement;more.disabled=true;
          load(rows[29],{node:more,focused}).finally(()=>{more.disabled=false;});
        };
        list.append(more);
      }
      reading=false;refresh.disabled=false;clarifyPending(rows.slice(0,30));
      count.textContent=seen.size+'件のメッセージを表示中'+(lookahead?'（続きあり）':'');
      status.textContent=cursor?'以前のメッセージを'+cards.length+'件表示しました。':rows.length?'':'このチームのチャットには、まだメッセージがありません。';
      if(cursor&&cards[0]){cards[0].tabIndex=-1;focusAfterMore(previous,cards[0]);}
    }catch(error){
      if(valid()&&step===generation){
        // Do not leave older private content or an unverified editor on refresh failure.
        readOnly=null;form.hidden=true;archiveNote.hidden=true;reading=false;refresh.disabled=false;clarifyPending();count.textContent='';showChanges();
        list.replaceChildren();
        focusAfterMore(previous,refresh);
        status.textContent=error?.isAccessError||error?.code==='42501'
          ?'チャットを表示できません。チームの登録状況を確認してください。'
          :'メッセージを読み込めませんでした。「チャットを読み直す」でお試しください。';
      }
    }
  }
  const pending=chatWrites.get(team);
  if(pending){body.value=pending.message;name.value=pending.label;}
  clarifyPending();
  if(pending?.operation){load();followSend(pending);}
  else load();
}
