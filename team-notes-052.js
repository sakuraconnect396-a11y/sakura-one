/* Team-wide coach notes; never import local demo notes or legacy chat rooms. */
function createTeamNotes052(root, request) {
  let generation = 0;
  let selected = '';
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
    if (resetTeam) selected = '';
  }
  function open(memberships, isSession) {
    clear();
    const current = generation, valid = () => current === generation && isSession();
    const heading = el('h2', 'チームノート');
    root.append(heading);
    if (!memberships.length) {
      root.append(el('p', '参加中のチームがありません。'));
      return;
    }
    const label = el('label', 'チーム'), select = el('select'), refresh = button('ノートを更新');
    for (const {teams} of memberships) select.add(new Option(teams.name, teams.id));
    select.value = memberships.some(m => m.teams.id === selected) ? selected : memberships[0].teams.id;
    selected = select.value;
    const rerender = () => {
      if (!valid()) return;
      selected = select.value;
      open(memberships, isSession);
    };
    select.onchange = rerender;
    refresh.onclick = rerender;
    const status = el('p'), results = el('div');
    status.setAttribute('role', 'status');
    label.append(select);
    root.append(label, refresh, status, results);
    const team = selected;
    const coach = memberships.find(m => m.teams.id === team)?.role === 'coach';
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
        if (!valid() || save.disabled) return;
        save.disabled = true;
        if (archive) archive.disabled = true;
        feedback.textContent = '保存中…';
        try {
          const filter = row ? {team_id:'eq.' + team,id:'eq.'+row.id,revision:'eq.'+row.revision} : {};
          const result = await request(endpoint + new URLSearchParams({...filter,select:'id,revision'}), {
            method: row ? 'PATCH' : 'POST', prefer:'return=representation',
            body:JSON.stringify(row ? data : {...data,team_id:team})
          });
          if (!valid()) return;
          if (!Array.isArray(result) || result.length !== 1) {
            feedback.textContent = '別の端末で変更されたか、権限が変わりました。入力を控えてから一覧を更新してください。';
            return;
          }
          rerender();
        } catch {
          if (valid()) feedback.textContent = '保存結果を確認できません。入力を控え、一覧を更新してからやり直してください。';
        } finally {
          save.disabled = false;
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
        if (valid() && confirm('このノートを選手・保護者の一覧から取り下げますか？')) write({archived:true});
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
      status.textContent = '取得中…';
      const rows = await request(endpoint + paramsForPage);
      if (!valid()) return;
      if (!Array.isArray(rows)) throw Error('Unexpected notes response');
      status.textContent = rows.length || after ? '' : 'チームノートはまだありません。';
      if (coach && !after) {
        const create = el('details');
        create.append(el('summary','新しいノートを書く'),
          el('p','チーム全体に公開されます。選手個人に関する情報は書かないでください。'), formFor(null));
        results.append(create);
      }
      for (const row of rows.slice(0,50)) {
        const card = el('article'), body = el('p', row.body);
        card.className = 'item';
        body.style.whiteSpace = 'pre-wrap';
        body.style.overflowWrap = 'anywhere';
        card.append(el('h3', (row.pinned ? '【固定】' : '') + row.title),body);
        if (coach) {
          const edit = el('details');
          edit.append(el('summary','ノートを編集'),formFor(row));
          card.append(edit);
        }
        results.append(card);
      }
      if (rows.length > 50) {
        const more = button('続きのノートを表示');
        more.onclick = async () => {
          if (!valid() || more.disabled) return;
          more.disabled = true;
          try { await load(rows[49]); more.remove(); }
          catch { if (valid()) status.textContent = '続きのノートを取得できませんでした。'; }
          finally { more.disabled = false; }
        };
        results.append(more);
      }
    };
    load().catch(() => {
      if (valid()) status.textContent = 'チームノートを取得できません。「ノートを更新」で再確認してください。';
    });
  }
  return {clear, open};
}
