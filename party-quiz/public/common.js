// 画面共通のユーティリティ
const COLOR_NAMES = ['青', '黄', '緑', '赤'];
const SYMBOLS = ['●', '▲', '■', '★']; // 色覚に頼らず区別できるよう記号も併用

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const qs = new URLSearchParams(location.search);

function toast(msg, ms = 2200) {
  const t = document.createElement('div');
  t.className = 'toast';
  t.textContent = msg;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), ms);
}

async function api(path, { method = 'GET', body, hostKey, raw, type } = {}) {
  const headers = {};
  if (hostKey) headers['x-host-key'] = hostKey;
  let payload;
  if (raw) {
    payload = raw;
    headers['content-type'] = type;
  } else if (body !== undefined) {
    payload = JSON.stringify(body);
    headers['content-type'] = 'application/json';
  }
  const res = await fetch(path, { method, headers, body: payload });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `エラー (${res.status})`);
  return data;
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const ta = document.createElement('textarea');
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand('copy');
    ta.remove();
  }
  toast('コピーしました');
}

// 画像をブラウザ側で縮小してからアップロード（スマホ写真でも軽くする）
async function resizeImage(file, maxSize = 1280, quality = 0.85) {
  if (file.type === 'image/gif') return file; // アニメGIFはそのまま
  const url = URL.createObjectURL(file);
  try {
    const img = await new Promise((ok, ng) => {
      const i = new Image();
      i.onload = () => ok(i);
      i.onerror = () => ng(new Error('画像を読み込めませんでした'));
      i.src = url;
    });
    const scale = Math.min(1, maxSize / Math.max(img.width, img.height));
    const c = document.createElement('canvas');
    c.width = Math.round(img.width * scale);
    c.height = Math.round(img.height * scale);
    c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
    return await new Promise((ok) => c.toBlob(ok, 'image/jpeg', quality));
  } finally {
    URL.revokeObjectURL(url);
  }
}
async function uploadImage(eventId, file) {
  if (file.size > 25 * 1024 * 1024) throw new Error('画像が大きすぎます');
  const blob = await resizeImage(file);
  if (blob.size > 3 * 1024 * 1024) throw new Error('画像が大きすぎます（3MBまで）');
  const { url } = await api(`/api/events/${eventId}/upload`, { method: 'POST', raw: blob, type: blob.type || 'image/jpeg' });
  return url;
}

// ---------------------------------------------------------- ChatGPT プロンプト
const PROMPT_SELF = `あなた（ChatGPT）が記憶している私についての情報をもとに、飲み会のクイズ大会で出題する「私に関する4択クイズ」の候補を5問つくってください。
回答者は職場の同僚や友人など、私のことを少し知っている人たちです。

【ルール】
- 趣味、好きな食べ物、休日の過ごし方、最近ハマっていること、意外な特技や経験など、みんなの前で明るく話せる話題にする
- 次の話題は絶対に使わない：健康・病気、お金・収入・借金、恋愛・家族の事情、宗教・政治、勤務先の機密や取引先、住所・学校名など個人が特定できる情報、他人の悪口
- 記憶にない事実を作らない。確信が持てない問題は "needs_check": true にする
- 記憶がほとんどない場合は、無理に作らず「クイズにできそうな質問」を私に3つほど聞いてから作る
- 不正解の3択も「ありそう」と思える、盛り上がる内容にする
- 「写真があると面白い問題」には image_idea に用意するとよい写真の例を書く

【出力形式】
説明文は不要です。以下の形式のJSONだけをコードブロックで出力してください。answer は正解の選択肢の番号（0〜3）です。
\`\`\`json
{"questions":[
  {"question":"問題文","choices":["選択肢1","選択肢2","選択肢3","選択肢4"],"answer":0,"note":"正解発表のときのひとこと解説","needs_check":false,"image_idea":""}
]}
\`\`\``;

const PROMPT_HOST = `忘年会のクイズ大会用に、4択クイズを10問つくってください。
テーマ：【ここにテーマを書く 例：今年のニュース／会社あるある／〇〇部の1年】
参加者：【例：30代中心の会社員30人】

【ルール】
- 誰でも参加しやすい難易度にし、後半ほど少し難しくする
- 特定の人を傷つける内容、下ネタ、宗教・政治の話題は避ける
- 事実関係があやしいものは "needs_check": true にする
- 不正解の3択も「ありそう」と思える内容にする

【出力形式】
説明文は不要です。以下の形式のJSONだけをコードブロックで出力してください。answer は正解の選択肢の番号（0〜3）です。
\`\`\`json
{"questions":[
  {"question":"問題文","choices":["選択肢1","選択肢2","選択肢3","選択肢4"],"answer":0,"note":"解説","needs_check":false,"image_idea":""}
]}
\`\`\``;

// ChatGPT の出力（前後に文章やコードブロックがあってもOK）から問題を取り出す
function parseQuestions(text) {
  const src = String(text || '').trim();
  const candidates = [];
  const fence = src.match(/```(?:json)?\s*([\s\S]*?)```/i);
  if (fence) candidates.push(fence[1]);
  const o1 = src.indexOf('{'), o2 = src.lastIndexOf('}');
  if (o1 >= 0 && o2 > o1) candidates.push(src.slice(o1, o2 + 1));
  const a1 = src.indexOf('['), a2 = src.lastIndexOf(']');
  if (a1 >= 0 && a2 > a1) candidates.push(src.slice(a1, a2 + 1));
  let data = null;
  for (const c of candidates) {
    try {
      data = JSON.parse(c.replace(/[“”]/g, '"').replace(/,\s*([}\]])/g, '$1'));
      break;
    } catch {}
  }
  if (!data) throw new Error('JSONを読み取れませんでした。ChatGPTの回答をそのまま全部貼り付けてください');
  const list = Array.isArray(data) ? data : data.questions || data.quiz || data.items || [];
  const out = [];
  for (const q of list) {
    if (!q || typeof q !== 'object') continue;
    const text = String(q.question || q.text || q.q || '').trim();
    let choices = (q.choices || q.options || []).map((c) => String(typeof c === 'object' ? c.text ?? '' : c).trim()).slice(0, 4);
    if (!text || choices.length < 2) continue;
    while (choices.length < 4) choices.push('');
    let ans = q.answer ?? q.correct ?? q.answer_index ?? 0;
    if (typeof ans === 'string' && !/^\d+$/.test(ans)) {
      const idx = choices.findIndex((c) => c === ans.trim());
      ans = idx >= 0 ? idx : 0;
    }
    ans = Math.min(3, Math.max(0, Number(ans) || 0));
    out.push({
      text,
      choices,
      answer: ans,
      note: String(q.note || q.explanation || '').trim(),
      needsCheck: !!(q.needs_check || q.needsCheck),
      imageIdea: String(q.image_idea || q.imageIdea || '').trim(),
      image: '',
    });
  }
  if (!out.length) throw new Error('問題が見つかりませんでした');
  return out;
}

// チームの色（回答の4色と混同しないように別系統の色を使う）
const TEAM_COLORS = ['#b37bff', '#ff8a3d', '#22c7d6', '#ff6fb5', '#a6e05a', '#e9e9e9', '#7c95ff', '#d1a171'];
const teamColor = (i) => TEAM_COLORS[i % TEAM_COLORS.length];

// テキスト欄を中身に合わせて自動で伸ばす（スマホで長い選択肢が切れないように）
function autoGrow(el) {
  el.style.height = 'auto';
  el.style.height = el.scrollHeight + 2 + 'px';
}
function autoGrowAll(root = document) {
  requestAnimationFrame(() => $$('textarea.autogrow', root).forEach(autoGrow));
}
document.addEventListener('input', (e) => { if (e.target.matches && e.target.matches('textarea.autogrow')) autoGrow(e.target); });
window.addEventListener('resize', () => autoGrowAll());
