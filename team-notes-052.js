/* Team-wide coach notes; never import local demo notes or legacy chat rooms. */
function focusTeamNotesHeading052(root) {
  const heading = root.querySelector('h2');
  if (!heading || !heading.getClientRects().length) return;
  heading.tabIndex = -1;
  heading.focus({preventScroll:true});
  heading.scrollIntoView({block:'start'});
}
function createTeamNotes052(root, request) {
  let generation = 0;
  let selected = '';
  let publishing = new Map();
  let noteWrites = new Map();
  let chatWrites = new Map();
  const el = (tag, value) => {
    const node = document.createElement(tag);
    if (value !== undefined) node.textContent = value;
    return node;
  };
  const button = (label) => Object.assign(el('button', label), {type: 'button', className: 'soft'});
  const endpoint = '/rest/v1/team_notes_052?';
  function clear(resetTeam = false) {
    generation++;
    root.replaceChildren();
    if (resetTeam) {
      selected = '';
      publishing = new Map();
      noteWrites = new Map();
      chatWrites = new Map();
    }
  }
  function open(memberships, isSession, checkChatCutover = false, focus = '') {
    clear();
    const current = generation, valid = () => current === generation && isSession();
    const membership = memberships.find(m => m.teams.id === selected) ?? memberships[0];
    const parent = membership?.role === 'parent';
    const heading = el('h2', parent ? 'チームからのお知らせ' : 'チームノート');
    root.append(heading);
    if (!memberships.length) {
      root.append(el('p', '参加中のチームがありません。'));
      return;
    }
    const label = el('label', parent ? '表示するチーム' : 'チーム'), select = el('select'), refresh = button('ノートを更新');
    for (const {teams} of memberships) select.add(new Option(teams.name, teams.id));
    select.value = memberships.some(m => m.teams.id === selected) ? selected : memberships[0].teams.id;
    selected = select.value;
    const rerender = (focus = '') => {
      if (!valid()) return;
      selected = select.value;
      open(memberships, isSession, checkChatCutover, focus);
    };
    select.onchange = () => rerender(parent ? 'team' : '');
    refresh.onclick = () => rerender();
    const status = el('p'), results = el('div');
    status.setAttribute('role', 'status');
    label.append(select);
    root.append(label, refresh, status);
    if (parent) {
      select.style.minHeight = refresh.style.minHeight = '44px';
      status.className = 'muted';
      root.append(el('p', 'コーチがチーム全体に伝えたいことをまとめています。'));
    }
    root.append(results);
    if (focus === 'team') select.focus({preventScroll:true});
    const team = selected;
    // An old session's completion must never unlock a newer session's form.
    const pendingNotes = noteWrites;
    const coach = membership?.role === 'coach';
    const pollArea = el('section');
    pollArea.id = 'teamPolls052';
    root.append(pollArea);
    renderTeamPolls052(pollArea, {request, team, coach, parent, valid, el, button, publishing});
    const chat = el('details');
    chat.id = 'teamChat052';
    const chatArea = el('section');
    const chatTitle=el('summary','全体チャット');
    if(parent)chatTitle.style.minHeight='44px';
    chat.append(chatTitle,chatArea);
    root.append(chat);
    chat.addEventListener('toggle',() => {
      if(chat.open && !chatArea.hasChildNodes() && valid()) renderTeamChat052(chatArea,{request,team,coach,parent,valid,el,button,chatWrites,checkChatCutover});
    });
    let invalidated = false, parentLoading = false, refreshed = false;
    const notesValid = () => !invalidated && valid();
    function invalidateNotes(message) {
      // Ignore outstanding page loads until the user refreshes the notes.
      invalidated = true;
      results.replaceChildren();
      status.textContent = message;
    }
    const dateFormat = parent ? new Intl.DateTimeFormat('ja-JP', {
      year: 'numeric', month: 'long', day: 'numeric', timeZone: 'Asia/Tokyo',
    }) : null;
    const failureCopy = 'お知らせを読み込めませんでした。通信を確認してから、もう一度お試しください。';
    const retryNotes = () => {
      status.textContent = failureCopy;
      refresh.textContent = 'お知らせをもう一度読み込む';
    };
    if (parent) refresh.textContent = 'お知らせを更新する';
    const params = {team_id: 'eq.' + team, archived:'eq.false', select:'id,title,body,pinned,revision,updated_at'};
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
      form.append(titleLabel,bodyLabel,pinLabel,save);
      const archive = row && button('ノートを取り下げ');
      if (archive) form.append(archive);
      form.append(feedback);
      const write = async (data) => {
        if (!notesValid() || save.disabled || (!row && pendingNotes.has(team))) return;
        save.disabled = true;
        if (archive) archive.disabled = true;
        feedback.textContent = '保存中…';
        try {
          const filter = row ? {team_id:'eq.' + team,id:'eq.'+row.id,revision:'eq.'+row.revision} : {};
          const operation = request(endpoint + new URLSearchParams({...filter,select:'id,revision'}), {
            method: row ? 'PATCH' : 'POST', prefer:'return=representation',
            body:JSON.stringify(row ? data : {...data,team_id:team})
          });
          if (!row) pendingNotes.set(team,operation);
          let result;
          try { result = await operation; }
          finally { if (!row) pendingNotes.delete(team); }
          if (!notesValid()) return;
          if (!Array.isArray(result) || result.length !== 1) {
            invalidateNotes('別の端末で変更されたか、権限が変わりました。「ノートを更新」で再確認してください。');
            return;
          }
          rerender();
        } catch (error) {
          if (!notesValid()) return;
          if (error?.isAccessError || error?.code === '42501') {
            invalidateNotes('ノートの権限を確認できません。「ノートを更新」で再確認してください。');
            return;
          }
          feedback.textContent = '保存結果を確認できません。入力を控え、一覧を更新してからやり直してください。';
        } finally {
          // A POST may have committed even when its response was lost.
          if (row) save.disabled = false;
          if (archive) archive.disabled = false;
        }
      };
      form.onsubmit = event => {
        event.preventDefault();
        if (!title.value.trim() || !body.value.trim()) {
          feedback.textContent = 'タイトルと本文を入力してください。';
          return;
        }
        if (!row && !confirm('このチームの選手・保護者全員に公開します。掲載しますか？')) return;
        write({title:title.value.trim(), body:body.value.trim(), pinned:pin.checked});
      };
      if (archive) archive.onclick = () => {
        if (notesValid() && confirm('このノートを選手・保護者の一覧から取り下げますか？')) write({archived:true});
      };
      return form;
    };
    const load = async (after = null) => {
      const paramsForPage = new URLSearchParams({...params,order:'pinned.desc,updated_at.desc,id.desc',limit:'51'});
      if (after) {
        const {pinned,updated_at,id} = after;
        const older = pinned ? 'pinned.eq.false,' : '';
        paramsForPage.set('or', '(' + older +
          'and(pinned.eq.'+pinned+',updated_at.lt.'+updated_at+'),' +
          'and(pinned.eq.'+pinned+',updated_at.eq.'+updated_at+',id.lt.'+id+'))');
      }
      const pending = pendingNotes.get(team);
      if (pending) {
        status.textContent = 'ノートを掲載中…';
        try { await pending; } catch { /* Reconcile by reading the current list. */ }
        if (!notesValid()) return;
      }
      status.textContent = parent ? 'お知らせを読み込んでいます…' : '取得中…';
      const rows = await request(endpoint + paramsForPage);
      if (!notesValid()) return;
      if (!Array.isArray(rows)) throw Error('Unexpected notes response');
      // The previous response included a lookahead row. An empty continuation
      // can mean that row-level access changed. Recheck from the first page.
      if (after && !rows.length) {
        results.replaceChildren();
        return load();
      }
      status.textContent = rows.length || after
        ? (parent && refreshed && !after ? 'お知らせを更新しました。' : '')
        : (parent ? 'コーチからのお知らせはまだありません。' : 'チームノートはまだありません。');
      if (coach && !after) {
        const create = el('details');
        create.append(el('summary','新しいノートを書く'),
          el('p','チーム全体に公開されます。選手個人に関する情報は書かないでください。'), formFor(null));
        results.append(create);
      }
      let firstHeading;
      for (const row of rows.slice(0,50)) {
        const card = el('article'), body = el('p', row.body);
        card.className = 'item';
        body.style.whiteSpace = 'pre-wrap';
        body.style.overflowWrap = 'anywhere';
        const title = el('h3', (!parent && row.pinned ? '【固定】' : '') + row.title);
        if (parent) {
          card.style.overflowWrap = 'anywhere';
          title.tabIndex = -1;
          firstHeading ??= title;
          if (row.pinned) {
            const pin = el('strong', '上に固定されたお知らせ');
            card.append(pin);
          }
        }
        card.append(title);
        if (parent && row.updated_at) {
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
        if (parent && typeof row.body === 'string') {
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
        if (coach) {
          const edit = el('details');
          edit.append(el('summary','ノートを編集'),formFor(row));
          card.append(edit);
        }
        results.append(card);
      }
      if (rows.length > 50) {
        const more = button(parent ? 'さらにお知らせを見る' : '続きのノートを表示');
        if (parent) more.style.minHeight = '44px';
        more.onclick = async () => {
          if (!notesValid() || more.disabled || parentLoading) return;
          const hadFocus = document.activeElement === more;
          if (parent) setParentLoading(true);
          more.disabled = true;
          try {
            const next = await load(rows[49]);
            if (!notesValid()) return;
            const active = document.activeElement;
            more.remove();
            if (parent && hadFocus && (active === more || active === document.body)) next?.focus();
          }
          catch {
            if (!notesValid()) return;
            results.replaceChildren();
            if (parent) {
              retryNotes();
              if (hadFocus && document.activeElement === document.body) refresh.focus();
            } else status.textContent = '続きのノートを取得できません。「ノートを更新」で再確認してください。';
          }
          finally { more.disabled = false; if (parent) setParentLoading(false); }
        };
        results.append(more);
      }
      return firstHeading;
    };
    function setParentLoading(busy) {
      parentLoading = busy;
      refresh.setAttribute('aria-disabled', String(busy));
    }
    function failed() {
      if (!notesValid()) return;
      results.replaceChildren();
      if (parent) retryNotes();
      else status.textContent = 'チームノートを取得できません。「ノートを更新」で再確認してください。';
    }
    const readParentNotes = () => {
      if (!notesValid() || parentLoading) return;
      setParentLoading(true);
      refresh.textContent = 'お知らせを更新する';
      results.replaceChildren();
      load().catch(failed).finally(() => setParentLoading(false));
    };
    if (parent) {
      refresh.onclick = () => {
        if (!notesValid() || parentLoading) return;
        refreshed = true;
        refresh.focus({preventScroll:true});
        readParentNotes();
      };
      readParentNotes();
    } else load().catch(failed);
  }
  return {clear, open};
}

/* Anonymous results are enforced and redacted by the server, not by this renderer. */
function renderTeamPolls052(root, {request, team, coach, parent = false, valid, el, button, publishing}) {
  const rpc = (action, fields = {}) => request('/rest/v1/rpc/team_poll_' + action + '_052', {
    method:'POST', body:JSON.stringify({p_team:team,...fields})
  });
  const field = (type, label, input) => {
    const wrapper = el('label', label);
    const node = el(type);
    Object.assign(node, input);
    wrapper.append(node);
    return [wrapper,node];
  };
  const status = el('p'), results = el('div');
  status.setAttribute('role','status');
  const refresh = button(parent ? '投票の状況を確認する' : '投票を更新');
  if(parent) refresh.style.minHeight='44px';
  root.append(el('h2',parent ? 'チームからの投票' : 'チーム投票'),refresh,status,results);
  let loadVersion = 0;
  let parentWritePending = false, parentNeedsRead = false;
  const syncParentActions = () => {
    if (!parent) return;
    refresh.disabled=parentWritePending;
    results.querySelectorAll('[data-parent-poll-action]').forEach(node=>{
      node.disabled=parentWritePending||parentNeedsRead;
    });
  };
  refresh.onclick = () => { if (valid()&&!parentWritePending) load(); };
  const write = async (action, payload, buttons, message) => {
    if (!valid() || buttons[0].disabled || parent&&(parentWritePending||parentNeedsRead)) return;
    if (parent) {
      ++loadVersion;
      parentWritePending=true;
      status.textContent='';
      syncParentActions();
    } else buttons.forEach(b=>b.disabled=true);
    message.textContent = '送信中…';
    try {
      const result = await rpc(action,payload);
      if (!valid()) return;
      if (result!==true) throw Error('Unexpected result');
      await load();
    } catch (error) {
      if (!valid()) return;
      if (error?.isAccessError || error?.code==='42501') {
        ++loadVersion;
        results.replaceChildren();
        status.textContent=parent ? '投票を表示できません。チームへの参加状況をご確認ください。'
          : '投票の権限を確認できません。「投票を更新」で再確認してください。';
        return;
      }
      if (parent) parentNeedsRead=true;
      message.textContent = parent
        ? '回答が反映されたか確認できません。「投票の状況を確認する」を押すと、送信済みの回答を確認できます。'
        : error?.code==='22023' && action==='vote'
          ? '締切済み、または回答内容を受け付けられません。更新してご確認ください。'
          : '操作結果を確認できません。投票一覧を更新してご確認ください。';
    } finally {
      if (parent) {
        parentWritePending=false;
        if (valid()) syncParentActions();
      } else buttons.forEach(b=>b.disabled=false);
    }
  };
  function createForm() {
    const box=el('details'), form=el('form'), msg=el('p');
    msg.setAttribute('role','status');
    const [lt,title]=field('input','投票タイトル',{required:true,maxLength:120});
    const [lo,options]=field('textarea','選択肢（1行に1つ、2〜10件）',{required:true,rows:4,maxLength:1210});
    const [ld,due]=field('input','締切日（日本時間・当日中）',{required:true,type:'date'});
    const [lm,multi]=field('input','複数回答を許可',{type:'checkbox'});
    const submit=button('匿名投票を掲載');submit.type='submit';
    box.append(el('summary','新しい投票を作る'),el('p','チーム全員への匿名投票です。締切後、3人以上の回答がある場合に合計だけを表示します。'),form);
    form.append(lt,lo,ld,lm,submit,msg);
    form.onsubmit = e => {
      e.preventDefault();
      const list=options.value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean);
      if (!title.value.trim()||list.length<2||list.length>10||list.some(x=>x.length>120)||
          new Set(list.map(x=>x.toLowerCase())).size!==list.length) {
        msg.textContent='タイトルと、異なる選択肢を2〜10件入力してください。';return;
      }
      const deadline=new Date(due.value+'T00:00:00+09:00');
      if (!Number.isFinite(deadline.getTime())||deadline.getTime()+86400000<=Date.now()) {
        msg.textContent='今日以降の締切日を選んでください。';return;
      }
      if (valid() && confirm('選手・保護者が回答できる匿名投票を掲載しますか？')) {
        if (publishing.has(team)) return;
        const publication=rpc('create',{p_title:title.value.trim(),p_options:list,p_multi:multi.checked,
          p_deadline:new Date(deadline.getTime()+86400000).toISOString()})
          .then(id=>{if (typeof id!=='string'||!id) throw Error('Unexpected poll ID');})
          .finally(()=>publishing.delete(team));
        publishing.set(team,publication);
        load();
      }
    };
    return box;
  }
  function cardFor(row) {
    const card=el('article'), form=el('form'), group=el('fieldset'), msg=el('p');
    card.className='item';msg.setAttribute('role','status');
    const deadline=new Date(new Date(row.deadline).getTime()-1)
      .toLocaleDateString('ja-JP',parent
        ? {year:'numeric',month:'long',day:'numeric',timeZone:'Asia/Tokyo'}
        : {timeZone:'Asia/Tokyo'});
    card.append(el('h3',row.title));
    if(parent) {
      card.style.overflowWrap='anywhere';
      const state=el('strong',row.closed?'締め切りました':row.myChoices.length?'回答済み':'まだ回答していません');
      card.append(state,el('p','回答期限：'+deadline+'（日本時間） ／ 匿名'));
      if(row.myChoices.length) card.append(el('p','送信済みの回答：'+row.myChoices.map(n=>row.options[n-1]).join('、')));
    } else card.append(el('p','匿名 ／ '+deadline+'まで（日本時間）'+(row.closed?' ／ 締切済み':'')));
    if(row.closed) {
      if(!parent&&row.myChoices.length) card.append(el('p','自分の回答：'+row.myChoices.map(n=>row.options[n-1]).join('、')));
      if(!Array.isArray(row.totals)) card.append(el('p','回答が3人未満のため、結果は表示されません。'));
      else {
        const list=el('ul');
        row.options.forEach((name,i)=>list.append(el('li',name+'：'+row.totals[i]+'票')));
        card.append(list);
      }
      return card;
    }
    group.append(el('legend',parent
      ? (row.multiple?'当てはまるものを選んでください（複数選べます）':'1つ選んでください')
      : (row.multiple?'複数回答可':'1つ選択')));
    if(parent)group.style.minWidth='0';
    const options=row.options.map((name,i)=>{
      const label=el('label'), input=el('input');
      input.type=row.multiple?'checkbox':'radio';input.name='poll-'+row.id;
      input.checked=row.myChoices.includes(i+1);
      if(parent){
        Object.assign(label.style,{display:'flex',alignItems:'center',gap:'.5em',minHeight:'44px'});
        Object.assign(input.style,{width:'auto',margin:'0',flexShrink:'0'});
      }
      label.append(input,' '+name);group.append(label);return input;
    });
    const save=button(parent ? (row.myChoices.length?'回答の変更を送信する':'回答を送信する') : '回答を保存');
    save.type='submit';
    const clear=button('回答を取り消す'),close=button('投票を締め切る');
    form.append(group);
    if(parent){
      save.style.minHeight=clear.style.minHeight='44px';
      save.dataset.parentPollAction=clear.dataset.parentPollAction='';
      const draft=el('p');draft.setAttribute('role','status');
      form.append(draft);
      group.onchange=()=>{
        const chosen=options.flatMap((node,i)=>node.checked?[i+1]:[]);
        draft.textContent=chosen.length!==row.myChoices.length||chosen.some(n=>!row.myChoices.includes(n))
          ? 'この選択はまだ送信されていません。' : '';
      };
    }
    form.append(save);
    if(row.myChoices.length)form.append(clear);
    if(coach)form.append(close);
    card.append(form,msg);
    const actions=[save,clear,close];
    form.onsubmit=e=>{
      e.preventDefault();
      const choices=options.flatMap((node,i)=>node.checked?[i+1]:[]);
      if(!choices.length){msg.textContent='選択肢を選んでください。';return;}
      write('vote',{p_poll:row.id,p_choices:choices},actions,msg);
    };
    clear.onclick=()=>{if(valid()&&confirm('この投票の自分の回答を取り消しますか？'))
      write('vote',{p_poll:row.id,p_choices:[]},actions,msg);};
    close.onclick=()=>{if(valid()&&confirm('回答の受け付けを終了しますか？'))
      write('close',{p_poll:row.id},actions,msg);};
    return card;
  }
  async function load(after=null, previous=null) {
    const step=++loadVersion;
    const pending=publishing.get(team);
    if (pending) {
      results.replaceChildren();
      status.textContent='投票を掲載中…';
      try { await pending; } catch {
        if (valid() && step===loadVersion)
          status.textContent='掲載結果を確認できません。「投票を更新」で確認してください。';
        return;
      }
      if (!valid() || step!==loadVersion) return;
    }
    status.textContent=parent?'投票を読み込んでいます…':'投票を取得中…';
    try {
      const rows=await rpc('list',after?{p_before:after.createdAt,p_cursor:after.id}:{});
      if (!valid()||step!==loadVersion) return;
      if (!Array.isArray(rows)) throw Error('Unexpected result');
      if (after && !rows.length) {
        results.replaceChildren();
        return load();
      }
      if (!after) {
        if (parent) parentNeedsRead=false;
        results.replaceChildren();
        if (coach) results.append(createForm());
      }
      previous?.remove();
      rows.slice(0,30).forEach(row=>results.append(cardFor(row)));
      if(rows.length>30){
        const more=button('続きの投票を表示');
        more.onclick=()=>{if(!valid()||more.disabled||parentWritePending||parentNeedsRead)return;more.disabled=true;load(rows[29],more).finally(()=>{more.disabled=false;});};
        if(parent) more.dataset.parentPollAction='';
        results.append(more);
      }
      syncParentActions();
      status.textContent=rows.length||after?'':parent?'回答できる投票はまだありません。':'チーム投票はまだありません。';
    } catch {
      if(valid()&&step===loadVersion){
        // A failed refresh may reflect revoked membership, even on later pages.
        results.replaceChildren();
        status.textContent=parent?'投票を読み込めませんでした。「投票の状況を確認する」からやり直せます。'
          : '投票を取得できません。「投票を更新」で再確認してください。';
      }
    }
  }
  load();
}

function renderTeamChat052(root, {request, team, coach, parent=false, valid, el, button, chatWrites, checkChatCutover}) {
  const rpc = (method,payload={}) => request('/rest/v1/rpc/team_messages_'+method+'_052',{
    method:'POST',body:JSON.stringify({p_team:team,...payload})
  });
  const input = (tag, caption, settings={}) => {
    const label=el('label',caption), node=Object.assign(el(tag),settings);
    label.append(node);return [label,node];
  };
  const touch = node => {if(parent)node.style.minHeight='44px';return node;};
  const status=el('p'), list=el('div'), form=el('form'), refresh=touch(button(parent?'チャットを読み直す':'チャットを更新'));
  const dateFormat=parent?new Intl.DateTimeFormat('ja-JP',{
    month:'long',day:'numeric',year:'numeric',hour:'2-digit',minute:'2-digit',timeZone:'Asia/Tokyo'
  }):null;
  status.setAttribute('role','status');
  const [nameLabel,name]=input('input','投稿に表示する名前（任意）',{maxLength:40});
  const [bodyLabel,body]=input('textarea','メッセージ',{rows:3,required:true,maxLength:2000});
  const send=touch(button('チーム全体に送信')),feedback=el('p');
  send.type='submit';feedback.setAttribute('role','status');
  form.append(el('p','在籍中の選手と紐付け済みの保護者を含む、チーム全体に表示されます。連絡先などの個人情報は書かないでください。'),
    nameLabel,bodyLabel,send,feedback);
  const archiveNote=el('p',parent?'ここでは以前のメッセージだけ読めます。新しく送るときは「新しい連絡」を開いてください。':'旧チャットは履歴のみ表示します。新規投稿は「新しい連絡」をお使いください。');
  let readOnly=checkChatCutover?null:false;
  archiveNote.hidden=true;
  form.hidden=readOnly!==false;
  root.append(archiveNote,form);
  if(parent)root.append(el('p','メッセージは新しい順です。下に進むと以前のメッセージを読めます。時刻は日本時間です。'));
  root.append(refresh,status,list);
  let generation=0;
  refresh.onclick=()=>{if(valid())load();};
  const focusAfterMore=(origin,target)=>{
    if(parent&&origin?.focused&&valid()&&root.closest('details')?.open&&
       (document.activeElement===origin.node||document.activeElement===document.body))target?.focus();
  };
  const changing=new Map();
  async function write(args,controls) {
    const id=args.p_id;
    if(!valid()||changing.has(id)||(args.p_action==='edit'&&readOnly!==false))return;
    changing.set(id,controls);
    controls.buttons.forEach(b=>b.disabled=true);
    controls.msg.textContent='保存中…';
    try{
      const result=await rpc('write',args);
      if(!valid())return;
      changing.delete(id);
      if(result!==true){
        list.replaceChildren();
        feedback.textContent='投稿が変更または取り下げられたため、操作を反映できませんでした。';
      }
      await load();
    }catch(error){
      if(!valid())return;
      const current=changing.get(id);
      changing.delete(id);
      if(error?.isAccessError||error?.code==='42501'){
        ++generation;
        list.replaceChildren();
        if(checkChatCutover)return load();
        status.textContent=parent?'チャットを表示できません。「チャットを読み直す」で確認できます。':'チャットの閲覧権限を確認できません。「チャットを更新」で再確認してください。';
        return;
      }
      current.buttons.forEach(b=>b.disabled=false);
      current.msg.textContent='保存結果を確認できません。更新してご確認ください。';
    }
  }
  async function followSend(entry){
    send.disabled=true;
    feedback.textContent='送信中…';
    const sent=await entry.operation;
    if(!valid())return;
    send.disabled=false;
    if(sent){
      if(body.value.trim()===entry.message)body.value='';
      feedback.textContent='送信しました。';
    }else{
      feedback.textContent=parent?'送れたか確認できませんでした。もう一度送る前に「チャットを読み直す」で確認してください。':'送信結果を確認できません。チャットを更新してご確認ください。';
    }
    await load();
  }
  form.onsubmit=e=>{
    e.preventDefault();
    const message=body.value.trim(),label=name.value.trim();
    if(!message){feedback.textContent='メッセージを入力してください。';return;}
    const previous=chatWrites.get(team);
    if(!valid()||readOnly!==false||send.disabled||previous?.operation)return;
    // Reuse the server's idempotency key after a lost response, even on re-entry.
    const entry=previous&&previous.message===message&&previous.label===label
      ? previous : {message,label,id:crypto.randomUUID()};
    chatWrites.set(team,entry);
    entry.operation=rpc('write',{p_id:entry.id,p_action:'send',p_body:message,p_label:label})
      .then(result=>result===true,()=>false)
      .then(sent=>{
        entry.operation=null;
        if(sent)chatWrites.delete(team);
        return sent;
      });
    followSend(entry);
  };
  function card(row){
    const box=el('article'), head=el('p'), message=el('p',row.body), msg=el('p');
    box.className='item';message.style.whiteSpace='pre-wrap';message.style.overflowWrap='anywhere';
    msg.setAttribute('role','status');
    head.append(el('strong',({coach:'コーチ',athlete:'選手',parent:'保護者'})[row.role]??'チームメンバー'));
    if(row.label)head.append(' ／ 投稿名：'+row.label);
    if(row.mine)head.append('（自分）');
    if(parent){
      const date=new Date(row.sentAt);
      if(Number.isFinite(+date)){
        const time=el('time',dateFormat.format(date));time.dateTime=date.toISOString();
        time.style.display='block';head.append(time);
      }
      if(row.revision>1)head.append('編集済み');
      head.style.overflowWrap='anywhere';
    }else head.append(' ／ '+new Date(row.sentAt).toLocaleString('ja-JP',{timeZone:'Asia/Tokyo'})+(row.revision>1?' ／ 編集済み':''));
    box.append(head,message);
    const controls={buttons:[],msg};
    if(row.mine&&readOnly===false){
      const editor=el('details'),editForm=el('form');
      const [editLabel,edit]=input('textarea','編集するメッセージ',{rows:3,required:true,maxLength:2000,value:row.body});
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
      changing.set(row.id,controls);
      controls.buttons.forEach(b=>b.disabled=true);
      msg.textContent='保存中…';
    }
    box.append(msg);return box;
  }
  async function load(cursor=null, previous=null){
    const step=++generation;
    status.textContent=parent?'メッセージを読み込んでいます…':'チャットを取得中…';
    try{
      const page=cursor?{p_before:cursor.sentAt,p_cursor:cursor.id}:{};
      const state=checkChatCutover
        ?await request('/rest/v1/rpc/list_legacy_team_chat_v1',{method:'POST',body:JSON.stringify({p_team:team,...page})})
        :{read_only:false,messages:await rpc('list',page)};
      if(!valid()||step!==generation)return;
      if(typeof state?.read_only!=='boolean'||!Array.isArray(state.messages))throw Error('Unexpected legacy history');
      const {messages:rows,read_only:flag}=state;
      const changed=readOnly!==null&&readOnly!==flag;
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
      const cards=rows.slice(0,30).map(card);list.append(...cards);
      if(rows.length>30){
        const more=touch(button(parent?'以前のメッセージを読む':'前のメッセージを表示'));
        more.onclick=()=>{
          if(!valid()||more.disabled)return;
          const focused=more===document.activeElement;more.disabled=true;
          load(rows[29],{node:more,focused}).finally(()=>{more.disabled=false;});
        };
        list.append(more);
      }
      status.textContent=parent&&cursor?'以前のメッセージを'+cards.length+'件表示しました。'
        :rows.length?'':parent?'このチームのチャットには、まだメッセージがありません。':'メッセージはまだありません。';
      if(parent&&cursor&&cards[0]){cards[0].tabIndex=-1;focusAfterMore(previous,cards[0]);}
    }catch(error){
      if(valid()&&step===generation){
        // Do not leave older private content or an unverified editor on refresh failure.
        if(checkChatCutover){readOnly=null;form.hidden=true;archiveNote.hidden=true;}
        list.replaceChildren();
        focusAfterMore(previous,refresh);
        status.textContent=parent
          ?error?.isAccessError||error?.code==='42501'
            ?'チャットを表示できません。チームの登録状況を確認してください。'
            :'メッセージを読み込めませんでした。「チャットを読み直す」でお試しください。'
          :'チャットを取得できません。「チャットを更新」でご確認ください。';
      }
    }
  }
  const pending=chatWrites.get(team);
  if(pending?.operation)followSend(pending);
  else load();
}
