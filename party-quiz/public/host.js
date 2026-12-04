const eventId = (qs.get('e') || '').toUpperCase();
const hostKey = new URLSearchParams(location.hash.slice(1)).get('k') || '';
let ev = null;
let saveTimer = null;

const submitUrl = () => `${location.origin}/submit?e=${eventId}`;

function setSaveState(t) { $('#saveState').textContent = t; }

function scheduleSave() {
  setSaveState('保存中…');
  clearTimeout(saveTimer);
  saveTimer = setTimeout(save, 700);
}
async function save() {
  clearTimeout(saveTimer);
  try {
    const res = await api(`/api/events/${eventId}`, {
      method: 'PUT', hostKey,
      body: { title: ev.title, settings: ev.settings, questions: ev.questions, acceptSubmissions: ev.acceptSubmissions },
    });
    // サーバー側で付与されたIDを反映
    res.questions.forEach((q, i) => { if (ev.questions[i]) ev.questions[i].id = q.id; });
    setSaveState('保存済み ✓');
  } catch (e) {
    setSaveState('保存に失敗：' + e.message);
  }
}
window.addEventListener('beforeunload', (e) => { if (saveTimer) { save(); e.preventDefault(); } });

function newQuestion(partial = {}) {
  return { text: '', image: '', choices: ['', '', '', ''], answer: 0, timeLimit: ev.settings.defaultTime, note: '', author: '', enabled: true, ...partial };
}

// ----------------------------------------------------------- 問題リスト描画
function renderQuestions() {
  const list = $('#qList');
  list.innerHTML = '';
  $('#qCount').textContent = `(${ev.questions.filter((q) => q.enabled).length}/${ev.questions.length})`;
  if (!ev.questions.length) {
    list.innerHTML = '<div class="card muted">まだ問題がありません。「＋ 問題を追加」か「ChatGPTで作る」から追加しましょう。</div>';
  }
  ev.questions.forEach((q, i) => list.appendChild(questionCard(q, i)));
  autoGrowAll(list);
}

function questionCard(q, i) {
  const el = $('#qTpl').content.firstElementChild.cloneNode(true);
  const refresh = () => el.classList.toggle('disabled', !q.enabled);
  $('.num', el).textContent = `Q${i + 1}`;
  const au = $('.author', el);
  if (q.author) au.textContent = `by ${q.author}`; else au.remove();
  $('.enabled', el).checked = q.enabled;
  $('.enabled', el).onchange = (e) => { q.enabled = e.target.checked; refresh(); $('#qCount').textContent = `(${ev.questions.filter((x) => x.enabled).length}/${ev.questions.length})`; scheduleSave(); };
  $('.text', el).value = q.text;
  $('.text', el).oninput = (e) => { q.text = e.target.value; scheduleSave(); };
  $('.note', el).value = q.note || '';
  $('.note', el).oninput = (e) => { q.note = e.target.value; scheduleSave(); };
  $('.time', el).value = q.timeLimit;
  $('.time', el).onchange = (e) => { q.timeLimit = Number(e.target.value) || ev.settings.defaultTime; scheduleSave(); };

  const ch = $('.choices', el);
  const name = 'ans' + Math.random().toString(36).slice(2);
  q.choices.forEach((c, ci) => {
    const row = document.createElement('div');
    row.className = `choice-input c${ci}`;
    row.innerHTML = `<input type="radio" name="${name}" ${q.answer === ci ? 'checked' : ''} aria-label="${COLOR_NAMES[ci]}を正解にする">
      <span class="sym">${SYMBOLS[ci]}</span><textarea class="autogrow" rows="1" maxlength="60" placeholder="${COLOR_NAMES[ci]}の選択肢"></textarea>`;
    const t = row.querySelector('textarea');
    t.value = c;
    t.oninput = () => { q.choices[ci] = t.value; scheduleSave(); };
    row.querySelector('input[type=radio]').onchange = () => { q.answer = ci; scheduleSave(); };
    ch.appendChild(row);
  });

  const thumb = $('.thumb', el), rm = $('.rmimg', el);
  const showImg = () => {
    thumb.classList.toggle('hidden', !q.image);
    rm.classList.toggle('hidden', !q.image);
    $('.imglabel', el).textContent = q.image ? '画像を変更' : '画像を追加';
    if (q.image) thumb.src = q.image;
  };
  showImg();
  $('.file', el).onchange = async (e) => {
    const f = e.target.files[0];
    if (!f) return;
    try {
      setSaveState('画像アップロード中…');
      q.image = await uploadImage(eventId, f);
      showImg();
      scheduleSave();
    } catch (err) { toast(err.message); setSaveState(''); }
    e.target.value = '';
  };
  rm.onclick = () => { q.image = ''; showImg(); scheduleSave(); };

  $('.del', el).onclick = () => {
    if (!confirm(`Q${i + 1} を削除しますか？`)) return;
    ev.questions.splice(i, 1); renderQuestions(); scheduleSave();
  };
  $('.up', el).disabled = i === 0;
  $('.down', el).disabled = i === ev.questions.length - 1;
  $('.up', el).onclick = () => { [ev.questions[i - 1], ev.questions[i]] = [ev.questions[i], ev.questions[i - 1]]; renderQuestions(); scheduleSave(); };
  $('.down', el).onclick = () => { [ev.questions[i + 1], ev.questions[i]] = [ev.questions[i], ev.questions[i + 1]]; renderQuestions(); scheduleSave(); };
  refresh();
  return el;
}

// ------------------------------------------------------------- 集まった候補
function renderSubs() {
  const list = $('#subList');
  const subs = ev.submissions || [];
  $('#sCount').textContent = subs.length ? `(${subs.reduce((n, s) => n + s.items.length, 0)})` : '';
  if (!subs.length) {
    list.innerHTML = '<div class="card muted">まだ提出はありません。「ChatGPTで作る」タブから問題提出リンクを参加者に送りましょう。</div>';
    return;
  }
  list.innerHTML = '';
  subs.slice().reverse().forEach((s) => {
    const card = document.createElement('div');
    card.className = 'card';
    card.innerHTML = `<div class="row" style="justify-content:space-between"><h2 style="margin:0">${esc(s.name)} さん <span class="muted small">${new Date(s.createdAt).toLocaleString('ja-JP')}</span></h2>
      <span class="row"><button class="primary all">全部採用</button><button class="danger rm">削除</button></span></div>`;
    s.items.forEach((q) => {
      const used = ev.questions.some((x) => x.text === q.text && x.author === q.author);
      const it = document.createElement('div');
      it.className = 'sub-item';
      it.innerHTML = `<div class="row" style="justify-content:space-between;align-items:flex-start">
          <div class="grow"><b>${esc(q.text)}</b>
          ${q.image ? `<img class="thumb" src="${esc(q.image)}">` : ''}
          <div class="small" style="margin-top:6px">${q.choices.map((c, ci) => `<span class="c${ci}" style="margin-right:10px;${ci === q.answer ? 'font-weight:900;text-decoration:underline' : 'opacity:.8'}"><span style="color:var(--c)">${SYMBOLS[ci]}</span> ${esc(c)}${ci === q.answer ? ' ✔' : ''}</span>`).join('')}</div>
          ${q.note ? `<div class="muted small">💬 ${esc(q.note)}</div>` : ''}</div>
          <button class="${used ? 'ghost' : 'primary'} add" ${used ? 'disabled' : ''}>${used ? '採用済み' : '採用'}</button></div>`;
      it.querySelector('.add').onclick = (e) => { adopt(q); e.target.disabled = true; e.target.textContent = '採用済み'; e.target.className = 'ghost add'; };
      card.appendChild(it);
    });
    card.querySelector('.all').onclick = () => { s.items.forEach((q) => { if (!ev.questions.some((x) => x.text === q.text && x.author === q.author)) adopt(q, true); }); renderQuestions(); renderSubs(); scheduleSave(); toast('採用しました'); };
    card.querySelector('.rm').onclick = async () => {
      if (!confirm(`${s.name} さんの提出を削除しますか？`)) return;
      await api(`/api/events/${eventId}/submissions/${s.id}`, { method: 'DELETE', hostKey });
      ev.submissions = ev.submissions.filter((x) => x.id !== s.id);
      renderSubs();
    };
    list.appendChild(card);
  });
}
function adopt(q, silent) {
  ev.questions.push(newQuestion({ text: q.text, image: q.image, choices: q.choices.slice(), answer: q.answer, note: q.note, author: q.author, timeLimit: q.timeLimit || ev.settings.defaultTime }));
  if (!silent) { renderQuestions(); scheduleSave(); toast('問題リストに追加しました'); }
}

// ------------------------------------------------------------------ init
async function init() {
  if (!eventId || !hostKey) { $('#fatal').textContent = 'URLが正しくありません。作成時のURLを開いてください。'; return; }
  try {
    ev = await api(`/api/events/${eventId}`, { hostKey });
  } catch (e) { $('#fatal').textContent = e.message; return; }
  $('#app').classList.remove('hidden');
  document.title = `${ev.title}｜幹事ページ`;
  $('#code').textContent = eventId;
  $('#qr').src = `/api/events/${eventId}/qr.svg`;
  $('#screenLink').href = `/screen?e=${eventId}#k=${hostKey}`;
  $('#testLink').href = `/screen?e=${eventId}#k=${hostKey}&bots=8`;
  $('#remoteLink').href = `/screen?e=${eventId}&mode=remote#k=${hostKey}`;
  $('#remoteLink').onclick = () => toast('スクリーンはPCで開き、このスマホで進行を操作できます');
  $('#testLink').onclick = () => toast('ボット8人が参加したテスト画面を開きます。自分のスマホで参加して一緒に遊べます');
  $('#title').value = ev.title;
  $('#title').oninput = (e) => { ev.title = e.target.value; scheduleSave(); };

  $('#copySubmit').onclick = $('#copySubmit2').onclick = () => copyText(submitUrl());
  $('#copyHost').onclick = () => copyText(location.href);
  $('#copyInvite').onclick = () => copyText(
`【${ev.title}】クイズの問題募集🍻
あなたにまつわる4択クイズを当日出題します！
下のリンクを開いて、表示されるプロンプトをいつも使っているChatGPTに貼るだけで候補が作れます（3分くらい）。
内容は送信前に自分で確認・修正できます。
${submitUrl()}`);

  $('#promptSelf').textContent = PROMPT_SELF;
  $('#promptHost').textContent = PROMPT_HOST;
  $('#copyHostPrompt').onclick = () => copyText(PROMPT_HOST);
  $('#importPaste').onclick = () => {
    $('#pasteErr').textContent = '';
    try {
      const qsList = parseQuestions($('#paste').value);
      qsList.forEach((q) => ev.questions.push(newQuestion({ text: q.text, choices: q.choices, answer: q.answer, note: q.note, author: '幹事' })));
      $('#paste').value = '';
      renderQuestions(); scheduleSave();
      toast(`${qsList.length}問を追加しました`);
      const check = qsList.filter((q) => q.needsCheck).length;
      if (check) alert(`${check}問は ChatGPT が「要確認」としています。事実関係をチェックしてください。`);
    } catch (e) { $('#pasteErr').textContent = e.message; }
  };

  $('#accept').checked = ev.acceptSubmissions !== false;
  $('#accept').onchange = (e) => { ev.acceptSubmissions = e.target.checked; scheduleSave(); };

  const s = ev.settings;
  $('#defaultTime').value = s.defaultTime;
  $('#rankingEvery').value = s.rankingEvery;
  $('#shuffle').checked = s.shuffleChoices;
  $('#speed').checked = s.speedBonus;
  $('#defaultTime').onchange = (e) => { s.defaultTime = Number(e.target.value) || 15; scheduleSave(); };
  $('#rankingEvery').onchange = (e) => { s.rankingEvery = Number(e.target.value) || 0; scheduleSave(); };
  $('#shuffle').onchange = (e) => { s.shuffleChoices = e.target.checked; scheduleSave(); };
  $('#speed').onchange = (e) => { s.speedBonus = e.target.checked; scheduleSave(); };
  // BGM・効果音
  s.sounds = s.sounds || {};
  const SLOT_LABELS = { lobby: '待機画面', question: '回答中（シンキングタイム）', ranking: '途中ランキング', final: '最終結果' };
  const syncVol = () => { $('#volLabel').textContent = `${s.soundVolume}%`; Sound.setVolume(s.soundVolume / 100); };
  $('#volume').value = s.soundVolume ?? 70;
  s.soundVolume = Number($('#volume').value);
  syncVol();
  $('#volume').oninput = (e) => { s.soundVolume = Number(e.target.value); syncVol(); scheduleSave(); };
  const renderSlots = () => {
    Sound.setCustom(s.sounds);
    $('#soundSlots').innerHTML = Object.entries(SLOT_LABELS).map(([k, label]) => `
      <div class="slot">
        <div><b>${label}</b> <span class="muted small">${s.sounds[k] ? '🎵 アップロードした音源' : '内蔵BGM（オリジナル）'}</span></div>
        <div class="btngrid">
          <button class="ghost" data-play="${k}">▶ 試聴</button>
          <label class="filebtn"><input type="file" accept="audio/*" data-up="${k}">差し替え</label>
          ${s.sounds[k] ? `<button class="danger" data-rm="${k}">内蔵に戻す</button>` : ''}
        </div>
      </div>`).join('') + `<div class="btngrid" style="margin-top:12px"><button class="ghost" id="sfxTest">🔔 効果音を試す</button><button class="ghost" id="stopSound">■ 停止</button></div>`;
    $$('[data-play]').forEach((b) => b.onclick = () => { Sound.unlock(); Sound.preview(b.dataset.play, 8000); });
    $$('[data-rm]').forEach((b) => b.onclick = () => { s.sounds[b.dataset.rm] = ''; renderSlots(); scheduleSave(); });
    $$('[data-up]').forEach((inp) => inp.onchange = async () => {
      const f = inp.files[0];
      if (!f) return;
      if (f.size > 10 * 1024 * 1024) return toast('10MBまでのファイルにしてください');
      try {
        setSaveState('音源をアップロード中…');
        const { url } = await api(`/api/events/${eventId}/upload-audio`, { method: 'POST', hostKey, raw: f, type: f.type || 'application/octet-stream' });
        s.sounds[inp.dataset.up] = url;
        renderSlots(); scheduleSave();
      } catch (err) { toast(err.message); setSaveState(''); }
    });
    $('#sfxTest').onclick = () => {
      Sound.unlock(); Sound.bgm(null);
      const seq = [['question', 0], ['tick', 1200, 3], ['tick', 2200, 2], ['tick', 3200, 1], ['close', 4200], ['reveal', 5400], ['fanfare', 7600]];
      seq.forEach(([n, ms, a]) => setTimeout(() => Sound.play(n, a), ms));
    };
    $('#stopSound').onclick = () => Sound.bgm(null);
  };
  renderSlots();

  $('#authorEx').checked = s.authorExclude;
  $('#authorEx').onchange = (e) => { s.authorExclude = e.target.checked; scheduleSave(); };
  const syncTeamBox = () => $('#teamBox').classList.toggle('hidden', !s.teamMode);
  $('#teamMode').checked = s.teamMode;
  $('#teams').value = s.teams.join('\n');
  $('#teamAssign').value = s.teamAssign;
  syncTeamBox();
  $('#teamMode').onchange = (e) => {
    s.teamMode = e.target.checked;
    if (s.teamMode && s.teams.length < 2) { toast('チーム名を2つ以上入力してください'); }
    syncTeamBox(); scheduleSave();
  };
  $('#teams').oninput = (e) => { s.teams = e.target.value.split('\n').map((t) => t.trim()).filter(Boolean).slice(0, 8); scheduleSave(); };
  $('#teamAssign').onchange = (e) => { s.teamAssign = e.target.value; scheduleSave(); };

  $('#exportBtn').onclick = () => {
    const blob = new Blob([JSON.stringify({ title: ev.title, settings: ev.settings, questions: ev.questions }, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `quiz-${eventId}.json`;
    a.click();
  };
  $('#importFile').onchange = async (e) => {
    const f = e.target.files[0];
    if (!f) return;
    try {
      const data = JSON.parse(await f.text());
      const list = Array.isArray(data) ? data : data.questions;
      if (!Array.isArray(list)) throw new Error('問題が見つかりません');
      if (!confirm(`${list.length}問を追加します。よろしいですか？`)) return;
      list.forEach((q) => ev.questions.push(newQuestion({ ...q, id: undefined })));
      renderQuestions(); scheduleSave();
    } catch (err) { toast('読み込み失敗：' + err.message); }
    e.target.value = '';
  };

  $('#addQ').onclick = () => {
    ev.questions.push(newQuestion());
    renderQuestions(); scheduleSave();
    const cards = $$('.q-card');
    cards[cards.length - 1].scrollIntoView({ behavior: 'smooth' });
  };

  $$('#tabs button').forEach((b) => b.onclick = async () => {
    $$('#tabs button').forEach((x) => x.classList.toggle('on', x === b));
    $$('[data-pane]').forEach((p) => p.classList.toggle('hidden', p.dataset.pane !== b.dataset.tab));
    if (b.dataset.tab === 'subs') {
      // 最新の提出を取り直す
      try { const fresh = await api(`/api/events/${eventId}`, { hostKey }); ev.submissions = fresh.submissions; } catch {}
      renderSubs();
    }
  });

  renderQuestions();
  renderSubs();
}
init();
