'use strict';
/**
 * カンパイクイズ サーバー
 * - Express: 画面配信・問題編集API・画像アップロード
 * - Socket.IO: ゲーム進行（スクリーン / プレイヤー間のリアルタイム同期）
 * - 保存先: storage.js（PostgreSQL またはファイル）
 */
const express = require('express');
const http = require('http');
const path = require('path');
const crypto = require('crypto');
const { Server } = require('socket.io');
const QRCode = require('qrcode');
const createStore = require('./storage');

const PORT = Number(process.env.PORT) || 3000;
const MAX_PLAYERS = Number(process.env.MAX_PLAYERS) || 100;
const MAX_QUESTIONS = 200;
const MAX_SUBMISSIONS = 1000;
const MAX_TEAMS = 8;
const HOST_AUTHOR = '幹事';

const store = createStore();

// ---------------------------------------------------------------- utilities
const CODE_CHARS = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
function genCode(len = 6) {
  const bytes = crypto.randomBytes(len);
  let s = '';
  for (let i = 0; i < len; i++) s += CODE_CHARS[bytes[i] % CODE_CHARS.length];
  return s;
}
const genId = () => crypto.randomBytes(8).toString('hex');
const str = (v, max) => (typeof v === 'string' ? v : v == null ? '' : String(v)).trim().slice(0, max);
const clampInt = (v, min, max, def) => {
  const n = Math.round(Number(v));
  return Number.isFinite(n) ? Math.min(max, Math.max(min, n)) : def;
};
const isEventId = (id) => typeof id === 'string' && /^[A-Z0-9]{6}$/.test(id);
const isPlayerId = (id) => typeof id === 'string' && /^[a-f0-9]{16}$/.test(id);
const safeEqual = (a, b) => {
  const ba = Buffer.from(String(a || ''));
  const bb = Buffer.from(String(b || ''));
  return ba.length === bb.length && crypto.timingSafeEqual(ba, bb);
};
const IMAGE_NAME = /^[a-f0-9]{16,40}\.(jpg|png|webp|gif)$/;
const AUDIO_NAME = /^[a-f0-9]{16,40}\.(mp3|m4a|ogg|wav)$/;
const isImageUrl = (u) => typeof u === 'string' && u.startsWith('/uploads/') && IMAGE_NAME.test(u.slice(9));
const isAudioUrl = (u) => typeof u === 'string' && u.startsWith('/uploads/') && AUDIO_NAME.test(u.slice(9));
const SOUND_SLOTS = ['lobby', 'question', 'ranking', 'final'];

// ----------------------------------------------------------------- storage
const events = new Map(); // id -> event（一度読み込んだらメモリに保持）
const saveTimers = new Map();

async function loadEvent(rawId) {
  const id = String(rawId || '').toUpperCase().trim();
  if (!isEventId(id)) return null;
  if (events.has(id)) return events.get(id);
  const ev = await store.getEvent(id);
  if (!ev) return null;
  ev.settings = sanitizeSettings(ev.settings);
  if (!events.has(id)) events.set(id, ev);
  return events.get(id);
}
function saveEvent(ev) {
  clearTimeout(saveTimers.get(ev.id));
  saveTimers.set(ev.id, setTimeout(() => flushSave(ev.id), 300));
}
async function flushSave(id) {
  clearTimeout(saveTimers.get(id));
  saveTimers.delete(id);
  const ev = events.get(id);
  if (!ev) return;
  try {
    await store.saveEvent(ev);
  } catch (e) {
    console.error('save failed, retrying', e.message);
    saveTimers.set(id, setTimeout(() => flushSave(id), 3000));
  }
}

function sanitizeQuestion(q, fallbackTime) {
  q = q || {};
  const choices = Array.isArray(q.choices) ? q.choices.slice(0, 4).map((c) => str(c, 60)) : [];
  while (choices.length < 4) choices.push('');
  return {
    id: isPlayerId(q.id) ? q.id : genId(),
    text: str(q.text, 200),
    image: isImageUrl(q.image) ? q.image : '',
    choices,
    answer: clampInt(q.answer, 0, 3, 0),
    timeLimit: clampInt(q.timeLimit, 5, 120, fallbackTime || 15),
    note: str(q.note, 200),
    author: str(q.author, 30),
    enabled: q.enabled !== false,
  };
}
function sanitizeSettings(s = {}) {
  const teams = (Array.isArray(s.teams) ? s.teams : []).map((t) => str(t, 16)).filter(Boolean).slice(0, MAX_TEAMS);
  return {
    defaultTime: clampInt(s.defaultTime, 5, 120, 15),
    shuffleChoices: !!s.shuffleChoices,
    rankingEvery: clampInt(s.rankingEvery, 0, 50, 3),
    speedBonus: s.speedBonus !== false,
    authorExclude: s.authorExclude !== false,
    teamMode: !!s.teamMode && teams.length >= 2,
    teams: teams.length ? teams : ['Aチーム', 'Bチーム'],
    teamAssign: s.teamAssign === 'choose' ? 'choose' : 'auto',
    // 場面ごとの自前BGM（未設定なら内蔵のオリジナルBGM）
    sounds: Object.fromEntries(SOUND_SLOTS.map((k) => [k, s.sounds && isAudioUrl(s.sounds[k]) ? s.sounds[k] : ''])),
    soundVolume: clampInt(s.soundVolume, 0, 100, 70),
  };
}
// 参加者が「自分は出題者◯◯です」と選べる名前の一覧（幹事は回答しないので除外）
function authorList(ev) {
  const set = new Set();
  for (const q of ev.questions) if (q.enabled && q.author && q.author !== HOST_AUTHOR) set.add(q.author);
  return [...set].sort((a, b) => a.localeCompare(b, 'ja'));
}

// ---------------------------------------------------------------- rate limit
const hits = new Map();
function rateLimit(key, limit, windowMs) {
  const now = Date.now();
  const h = hits.get(key);
  if (!h || now > h.reset) {
    hits.set(key, { n: 1, reset: now + windowMs });
    return true;
  }
  h.n++;
  return h.n <= limit;
}
setInterval(() => {
  const now = Date.now();
  for (const [k, v] of hits) if (now > v.reset) hits.delete(k);
}, 60_000).unref();

// --------------------------------------------------------------------- http
const app = express();
app.set('trust proxy', 1);
app.disable('x-powered-by');
app.use((req, res, next) => {
  res.setHeader('X-Content-Type-Options', 'nosniff');
  res.setHeader('Referrer-Policy', 'no-referrer'); // 幹事用キー入りURLを外部に漏らさない
  next();
});
app.use(express.static(path.join(__dirname, 'public'), { extensions: ['html'] }));

const json = express.json({ limit: '1mb' });
const wrap = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

const requireEvent = wrap(async (req, res, next) => {
  const ev = await loadEvent(req.params.id);
  if (!ev) return res.status(404).json({ error: 'イベントが見つかりません。コードを確認してください' });
  req.ev = ev;
  next();
});
const requireHost = wrap(async (req, res, next) => {
  const ev = await loadEvent(req.params.id);
  if (!ev) return res.status(404).json({ error: 'イベントが見つかりません' });
  if (!safeEqual(req.get('x-host-key'), ev.hostKey)) return res.status(403).json({ error: '幹事用キーが違います' });
  req.ev = ev;
  next();
});
const hostView = (ev) => {
  const { hostKey, ...rest } = ev;
  return rest;
};

app.post('/api/events', json, wrap(async (req, res) => {
  if (!rateLimit('create:' + req.ip, 20, 60 * 60_000)) return res.status(429).json({ error: '作成回数が多すぎます' });
  let id;
  do id = genCode(); while (events.has(id) || (await store.exists(id)));
  const ev = {
    id,
    hostKey: crypto.randomBytes(18).toString('base64url'),
    title: str(req.body && req.body.title, 60) || '忘年会クイズ大会',
    createdAt: new Date().toISOString(),
    settings: sanitizeSettings(),
    questions: [],
    submissions: [],
    acceptSubmissions: true,
  };
  events.set(id, ev);
  await flushSave(id);
  res.json({ id, hostKey: ev.hostKey });
}));

// 参加者向け（公開情報のみ）
app.get('/api/events/:id/public', requireEvent, (req, res) => {
  const ev = req.ev;
  res.json({
    id: ev.id,
    title: ev.title,
    acceptSubmissions: ev.acceptSubmissions !== false,
    authors: ev.settings.authorExclude ? authorList(ev) : [],
    teams: ev.settings.teamMode ? ev.settings.teams : [],
    teamAssign: ev.settings.teamAssign,
  });
});

// 幹事向け
app.get('/api/events/:id', requireHost, (req, res) => res.json(hostView(req.ev)));
app.put('/api/events/:id', json, requireHost, (req, res) => {
  const ev = req.ev;
  const b = req.body || {};
  if (b.title !== undefined) ev.title = str(b.title, 60) || ev.title;
  if (b.settings) ev.settings = sanitizeSettings(b.settings);
  if (b.acceptSubmissions !== undefined) ev.acceptSubmissions = !!b.acceptSubmissions;
  if (Array.isArray(b.questions)) {
    ev.questions = b.questions.slice(0, MAX_QUESTIONS).map((q) => sanitizeQuestion(q, ev.settings.defaultTime));
  }
  saveEvent(ev);
  if (games.has(ev.id)) broadcast(ev.id);
  res.json(hostView(ev));
});
app.delete('/api/events/:id/submissions/:sid', requireHost, (req, res) => {
  req.ev.submissions = req.ev.submissions.filter((s) => s.id !== req.params.sid);
  saveEvent(req.ev);
  res.json({ ok: true });
});

// 参加者からの問題候補の提出
app.post('/api/events/:id/submissions', json, requireEvent, (req, res) => {
  const ev = req.ev;
  if (ev.acceptSubmissions === false) return res.status(403).json({ error: '現在、問題の受付は締め切られています' });
  if (!rateLimit('sub:' + req.ip, 30, 10 * 60_000)) return res.status(429).json({ error: '送信回数が多すぎます。少し待ってください' });
  if (ev.submissions.length >= MAX_SUBMISSIONS) return res.status(400).json({ error: '受付上限に達しました' });
  const b = req.body || {};
  const name = str(b.name, 30);
  if (!name) return res.status(400).json({ error: '名前を入力してください' });
  if (name === HOST_AUTHOR) return res.status(400).json({ error: `「${HOST_AUTHOR}」以外の名前にしてください` });
  const items = (Array.isArray(b.items) ? b.items : [])
    .slice(0, 20)
    .map((q) => sanitizeQuestion({ ...q, author: name, id: undefined }, ev.settings.defaultTime));
  const valid = items.filter((q) => q.text && q.choices.every((c) => c));
  if (!valid.length) return res.status(400).json({ error: '有効な問題がありません（問題文と4つの選択肢が必要です）' });
  ev.submissions.push({ id: genId(), name, createdAt: new Date().toISOString(), items: valid });
  saveEvent(ev);
  res.json({ ok: true, count: valid.length });
});

// 画像アップロード（ブラウザ側で縮小済みのものを想定）
const MAGIC = [
  { ext: 'jpg', mime: 'image/jpeg', test: (b) => b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff },
  { ext: 'png', mime: 'image/png', test: (b) => b.subarray(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])) },
  { ext: 'gif', mime: 'image/gif', test: (b) => b.subarray(0, 4).toString('latin1') === 'GIF8' },
  { ext: 'webp', mime: 'image/webp', test: (b) => b.subarray(0, 4).toString('latin1') === 'RIFF' && b.subarray(8, 12).toString('latin1') === 'WEBP' },
];
app.post('/api/events/:id/upload', requireEvent, express.raw({ type: 'image/*', limit: '3mb' }), wrap(async (req, res) => {
  if (!rateLimit('up:' + req.ip, 60, 10 * 60_000)) return res.status(429).json({ error: 'アップロードが多すぎます' });
  const buf = req.body;
  if (!Buffer.isBuffer(buf) || buf.length < 12) return res.status(400).json({ error: '画像を送信してください' });
  const kind = MAGIC.find((m) => m.test(buf));
  if (!kind) return res.status(400).json({ error: '対応していない画像形式です' });
  const name = `${crypto.randomBytes(12).toString('hex')}.${kind.ext}`;
  await store.putImage(name, kind.mime, buf, req.ev.id);
  res.json({ url: `/uploads/${name}` });
}));

const AUDIO_MAGIC = [
  { ext: 'mp3', mime: 'audio/mpeg', test: (b) => b.subarray(0, 3).toString('latin1') === 'ID3' || (b[0] === 0xff && (b[1] & 0xe0) === 0xe0) },
  { ext: 'm4a', mime: 'audio/mp4', test: (b) => b.subarray(4, 8).toString('latin1') === 'ftyp' },
  { ext: 'ogg', mime: 'audio/ogg', test: (b) => b.subarray(0, 4).toString('latin1') === 'OggS' },
  { ext: 'wav', mime: 'audio/wav', test: (b) => b.subarray(0, 4).toString('latin1') === 'RIFF' && b.subarray(8, 12).toString('latin1') === 'WAVE' },
];
app.post('/api/events/:id/upload-audio', requireHost, express.raw({ type: '*/*', limit: '10mb' }), wrap(async (req, res) => {
  if (!rateLimit('upa:' + req.ip, 30, 10 * 60_000)) return res.status(429).json({ error: 'アップロードが多すぎます' });
  const buf = req.body;
  if (!Buffer.isBuffer(buf) || buf.length < 12) return res.status(400).json({ error: '音声ファイルを送信してください' });
  const kind = AUDIO_MAGIC.find((m) => m.test(buf));
  if (!kind) return res.status(400).json({ error: '対応していない形式です（mp3 / m4a / ogg / wav）' });
  const name = `${crypto.randomBytes(12).toString('hex')}.${kind.ext}`;
  await store.putImage(name, kind.mime, buf, req.ev.id);
  res.json({ url: `/uploads/${name}` });
}));

const imageCache = new Map(); // 出題中の画像をDBから毎回読まないための小さなキャッシュ
app.get('/uploads/:name', wrap(async (req, res) => {
  const name = req.params.name;
  if (!IMAGE_NAME.test(name) && !AUDIO_NAME.test(name)) return res.sendStatus(404);
  let img = imageCache.get(name);
  if (!img) {
    img = await store.getImage(name);
    if (!img) return res.sendStatus(404);
    imageCache.set(name, img);
    if (imageCache.size > 200) imageCache.delete(imageCache.keys().next().value);
  }
  const kind = [...MAGIC, ...AUDIO_MAGIC].find((m) => name.endsWith('.' + m.ext));
  res.set('Cache-Control', 'public, max-age=604800, immutable').type(img.mime || kind.mime).send(img.buf);
}));

// 参加用QRコード
app.get('/api/events/:id/qr.svg', requireEvent, wrap(async (req, res) => {
  const url = `${req.protocol}://${req.get('host')}/play?e=${req.ev.id}`;
  const svg = await QRCode.toString(url, { type: 'svg', margin: 1, color: { dark: '#000', light: '#fff' } });
  res.type('image/svg+xml').send(svg);
}));

app.get('/healthz', (req, res) => res.send(`ok (${store.kind}) v3`));
app.use((err, req, res, next) => {
  console.error(err);
  res.status(500).json({ error: 'サーバーエラーが発生しました' });
});

// -------------------------------------------------------------------- game
const server = http.createServer(app);
const io = new Server(server, { maxHttpBufferSize: 1e5, pingInterval: 10000, pingTimeout: 20000 });

const games = new Map(); // eventId -> game

function getGame(eventId) {
  let g = games.get(eventId);
  if (!g) {
    g = { eventId, phase: 'lobby', qIndex: -1, questions: [], players: new Map(), answers: new Map(), deadline: 0, startedAt: 0, timer: null, botTimers: [], lastReveal: null };
    games.set(eventId, g);
  }
  return g;
}

function shuffled(arr) {
  const a = arr.slice();
  for (let i = a.length - 1; i > 0; i--) {
    const j = crypto.randomInt(i + 1);
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

function prepareQuestions(ev) {
  return ev.questions
    .filter((q) => q.enabled && q.text && q.choices.every((c) => c))
    .map((q) => {
      if (!ev.settings.shuffleChoices) return { ...q };
      const order = shuffled([0, 1, 2, 3]);
      return { ...q, choices: order.map((i) => q.choices[i]), answer: order.indexOf(q.answer) };
    });
}

const currentQ = (g) => g.questions[g.qIndex] || null;
// この問題の出題者本人か（本人は回答できない）
const isAuthorOf = (ev, p, q) => !!(ev.settings.authorExclude && q && p.author && q.author && p.author === q.author);

function rankedPlayers(g) {
  const list = [...g.players.values()].sort((a, b) => b.score - a.score || b.correct - a.correct || a.totalMs - b.totalMs);
  let prevScore = null;
  let rank = 0;
  list.forEach((p, i) => {
    if (p.score !== prevScore) rank = i + 1;
    p.rank = rank;
    prevScore = p.score;
  });
  return list;
}

// チーム得点 = メンバーの平均点（人数差があっても公平になるように）
function teamStandings(g, ev) {
  if (!ev.settings.teamMode) return [];
  const teams = ev.settings.teams.map((name, i) => ({ index: i, name, members: 0, total: 0, score: 0, rank: 0 }));
  for (const p of g.players.values()) {
    const t = teams[p.team];
    if (!t) continue;
    t.members++;
    t.total += p.score;
  }
  teams.forEach((t) => (t.score = t.members ? Math.round(t.total / t.members) : 0));
  const sorted = teams.slice().sort((a, b) => b.score - a.score || b.members - a.members);
  let prev = null;
  let rank = 0;
  sorted.forEach((t, i) => {
    if (t.score !== prev) rank = i + 1;
    t.rank = rank;
    prev = t.score;
  });
  return sorted;
}

function pickTeam(g, ev) {
  const counts = ev.settings.teams.map(() => 0);
  for (const p of g.players.values()) if (counts[p.team] !== undefined) counts[p.team]++;
  const min = Math.min(...counts);
  const candidates = counts.map((c, i) => (c === min ? i : -1)).filter((i) => i >= 0);
  return candidates[crypto.randomInt(candidates.length)];
}

function counts(g) {
  const c = [0, 0, 0, 0];
  for (const a of g.answers.values()) c[a.choice]++;
  return c;
}

const isOnline = (p) => p.bot || p.sockets.size > 0;
function eligibleCount(g, ev) {
  const q = currentQ(g);
  return [...g.players.values()].filter((p) => isOnline(p) && !isAuthorOf(ev, p, q)).length;
}

// ---- テストモード用のボット
const BOT_NAMES = ['ボットのたろう', 'ボットのはなこ', 'ボットのじろう', 'ボットのさくら', 'ボットのけんた', 'ボットのゆい', 'ボットのしょう', 'ボットのみき', 'ボットのだいき', 'ボットのあや'];
function addBots(g, ev, count) {
  const existing = [...g.players.values()].filter((p) => p.bot).length;
  const n = Math.max(0, Math.min(count, MAX_PLAYERS - g.players.size));
  for (let i = 0; i < n; i++) {
    const k = existing + i;
    const name = `🤖${BOT_NAMES[k % BOT_NAMES.length]}${k >= BOT_NAMES.length ? Math.floor(k / BOT_NAMES.length) + 1 : ''}`;
    const p = { id: genId(), name, bot: true, skill: 0.35 + Math.random() * 0.5, score: 0, correct: 0, totalMs: 0, lastDelta: 0, rank: null, team: null, author: '', sockets: new Set() };
    if (ev.settings.teamMode) p.team = pickTeam(g, ev);
    g.players.set(p.id, p);
  }
  return n;
}
function scheduleBots(g, ev) {
  const q = currentQ(g);
  const qIndex = g.qIndex;
  const limit = q.timeLimit * 1000;
  for (const p of g.players.values()) {
    if (!p.bot || isAuthorOf(ev, p, q)) continue;
    if (Math.random() < 0.05) continue; // たまに答え忘れる
    const delay = g.startedAt - Date.now() + 700 + Math.random() ** 1.6 * limit * 0.85;
    const choice = Math.random() < p.skill ? q.answer : [0, 1, 2, 3].filter((c) => c !== q.answer)[crypto.randomInt(3)];
    g.botTimers.push(setTimeout(() => {
      if (g.phase === 'question' && g.qIndex === qIndex && g.players.has(p.id)) recordAnswer(g, ev, p, choice);
    }, delay));
  }
}

// 回答を記録して、回答できる全員が答えたら締め切る
function recordAnswer(g, ev, p, c) {
  if (g.answers.has(p.id)) return false;
  g.answers.set(p.id, { choice: c, ms: Math.max(0, Date.now() - g.startedAt) });
  const eligible = eligibleCount(g, ev);
  io.to(`screen:${g.eventId}`).emit('answered', { answered: g.answers.size, eligible });
  if (eligible > 0 && g.answers.size >= eligible) setTimeout(() => closeQuestion(g), 800);
  return true;
}

function screenState(g, ev) {
  const q = currentQ(g);
  const showAnswer = g.phase === 'reveal';
  const ranked = rankedPlayers(g);
  const inGame = g.phase !== 'lobby' && g.phase !== 'final';
  return {
    title: ev.title,
    eventId: ev.id,
    phase: g.phase,
    qIndex: g.qIndex,
    total: g.questions.length || prepareQuestions(ev).length,
    now: Date.now(),
    deadline: g.deadline,
    timeLimit: q ? q.timeLimit : 0,
    question: q && inGame ? { text: q.text, image: q.image, choices: q.choices, author: q.author, note: showAnswer ? q.note : '' } : null,
    authorExcluded: !!(q && inGame && ev.settings.authorExclude && q.author && q.author !== HOST_AUTHOR),
    answer: showAnswer && q ? q.answer : null,
    counts: showAnswer ? counts(g) : null,
    answered: g.answers.size,
    eligible: eligibleCount(g, ev),
    fastest: showAnswer && g.lastReveal ? g.lastReveal.fastest : [],
    players: [...g.players.values()].map((p) => ({ id: p.id, name: p.name, connected: isOnline(p), team: p.team, bot: !!p.bot })),
    bots: [...g.players.values()].filter((p) => p.bot).length,
    sounds: ev.settings.sounds,
    soundVolume: ev.settings.soundVolume,
    ranking: g.phase === 'ranking' || g.phase === 'final' ? ranked.slice(0, 10).map((p) => ({ name: p.name, score: p.score, rank: p.rank, correct: p.correct, delta: p.lastDelta, team: p.team })) : [],
    teamMode: ev.settings.teamMode,
    teamNames: ev.settings.teamMode ? ev.settings.teams : [],
    teams: teamStandings(g, ev).map(({ index, name, members, score, rank }) => ({ index, name, members, score, rank })),
    isLast: g.qIndex >= g.questions.length - 1,
  };
}

function playerState(g, ev, p, standings) {
  const q = currentQ(g);
  const a = g.answers.get(p.id);
  const team = ev.settings.teamMode && ev.settings.teams[p.team] !== undefined ? standings.find((t) => t.index === p.team) : null;
  const base = {
    title: ev.title,
    phase: g.phase,
    qIndex: g.qIndex,
    total: g.questions.length,
    now: Date.now(),
    deadline: g.deadline,
    timeLimit: q ? q.timeLimit : 0,
    me: {
      name: p.name,
      score: p.score,
      rank: p.rank || null,
      players: g.players.size,
      team: team ? { index: team.index, name: team.name, rank: team.rank, score: team.score, count: standings.length } : null,
    },
    myChoice: a ? a.choice : null,
    isAuthor: false,
    question: null,
    result: null,
  };
  if (q && (g.phase === 'question' || g.phase === 'closed' || g.phase === 'reveal')) {
    base.question = { text: q.text, choices: q.choices };
    base.isAuthor = isAuthorOf(ev, p, q);
  }
  if (g.phase === 'reveal' && q) {
    base.result = { answer: q.answer, correct: !!a && a.choice === q.answer, delta: p.lastDelta, ms: a ? a.ms : null };
  }
  return base;
}

let broadcastTimer = null;
const dirty = new Set();
function broadcast(eventId, immediate) {
  dirty.add(eventId);
  if (immediate) return flush();
  if (!broadcastTimer) broadcastTimer = setTimeout(flush, 120);
}
function flush() {
  clearTimeout(broadcastTimer);
  broadcastTimer = null;
  for (const id of dirty) {
    const ev = events.get(id);
    const g = games.get(id);
    if (!ev || !g) continue;
    rankedPlayers(g);
    const standings = teamStandings(g, ev);
    io.to(`screen:${id}`).emit('state', screenState(g, ev));
    for (const p of g.players.values()) {
      if (!p.sockets.size) continue;
      const st = playerState(g, ev, p, standings);
      for (const sid of p.sockets) io.to(sid).emit('state', st);
    }
  }
  dirty.clear();
}

function setPhase(g, phase) {
  g.phase = phase;
  clearTimeout(g.timer);
  g.timer = null;
  g.botTimers.forEach(clearTimeout);
  g.botTimers = [];
}

function startQuestion(g, ev, index) {
  setPhase(g, 'question');
  g.qIndex = index;
  g.answers = new Map();
  g.lastReveal = null;
  for (const p of g.players.values()) p.lastDelta = 0;
  const q = currentQ(g);
  g.startedAt = Date.now() + 600; // 表示までの猶予
  g.deadline = g.startedAt + q.timeLimit * 1000;
  g.timer = setTimeout(() => closeQuestion(g), g.deadline - Date.now() + 300);
  scheduleBots(g, ev);
  broadcast(g.eventId, true);
}

function closeQuestion(g) {
  if (g.phase !== 'question') return;
  setPhase(g, 'closed');
  g.deadline = Date.now();
  broadcast(g.eventId, true);
}

function reveal(g, ev) {
  if (g.phase === 'question') closeQuestion(g);
  if (g.phase !== 'closed') return;
  const q = currentQ(g);
  const limitMs = q.timeLimit * 1000;
  const correctOnes = [];
  let sum = 0;
  for (const [pid, a] of g.answers) {
    const p = g.players.get(pid);
    if (!p || a.choice !== q.answer) continue;
    const speed = Math.max(0, 1 - a.ms / limitMs);
    const pts = ev.settings.speedBonus ? Math.round(500 + 500 * speed) : 1000;
    p.score += pts;
    p.correct += 1;
    p.totalMs += a.ms;
    p.lastDelta = pts;
    sum += pts;
    correctOnes.push({ name: p.name, ms: a.ms, team: p.team });
  }
  // 出題者本人は回答できない代わりに「正解者の平均点」をもらう（チーム戦で不利にならないように）
  const bonus = correctOnes.length ? Math.round(sum / correctOnes.length) : 0;
  for (const p of g.players.values()) {
    if (isAuthorOf(ev, p, q)) {
      p.score += bonus;
      p.lastDelta = bonus;
    }
  }
  correctOnes.sort((x, y) => x.ms - y.ms);
  g.lastReveal = { fastest: correctOnes.slice(0, 5), correctCount: correctOnes.length };
  setPhase(g, 'reveal');
  broadcast(g.eventId, true);
}

function advance(g, ev) {
  switch (g.phase) {
    case 'lobby': {
      g.questions = prepareQuestions(ev);
      if (!g.questions.length) return 'ゲームで使える問題がありません（問題文と4つの選択肢が必要です）';
      for (const p of g.players.values()) Object.assign(p, { score: 0, correct: 0, totalMs: 0, lastDelta: 0 });
      startQuestion(g, ev, 0);
      return;
    }
    case 'question':
      return closeQuestion(g);
    case 'closed':
      return reveal(g, ev);
    case 'reveal': {
      const isLast = g.qIndex >= g.questions.length - 1;
      const every = ev.settings.rankingEvery;
      if (isLast) {
        setPhase(g, 'final');
        return broadcast(g.eventId, true);
      }
      if (every > 0 && (g.qIndex + 1) % every === 0) {
        setPhase(g, 'ranking');
        return broadcast(g.eventId, true);
      }
      return startQuestion(g, ev, g.qIndex + 1);
    }
    case 'ranking':
      return startQuestion(g, ev, g.qIndex + 1);
    case 'final':
      return;
  }
}

function resetGame(g) {
  setPhase(g, 'lobby');
  g.qIndex = -1;
  g.questions = [];
  g.answers = new Map();
  g.deadline = 0;
  g.lastReveal = null;
  for (const p of g.players.values()) Object.assign(p, { score: 0, correct: 0, totalMs: 0, lastDelta: 0, rank: null });
}

io.on('connection', (socket) => {
  let joined = null; // { eventId, role, playerId }

  socket.on('screen:join', async ({ eventId, hostKey } = {}, cb = () => {}) => {
    const ev = await loadEvent(eventId).catch(() => null);
    if (!ev || !safeEqual(hostKey, ev.hostKey)) return cb({ error: 'イベントIDか幹事用キーが違います' });
    joined = { eventId: ev.id, role: 'screen' };
    socket.join(`screen:${ev.id}`);
    const g = getGame(ev.id);
    cb({ ok: true });
    socket.emit('state', screenState(g, ev));
  });

  socket.on('host:action', ({ type, playerId, team, ...extra } = {}, cb = () => {}) => {
    if (!joined || joined.role !== 'screen') return cb({ error: '権限がありません' });
    const ev = events.get(joined.eventId);
    const g = getGame(joined.eventId);
    let err;
    if (type === 'advance') err = advance(g, ev);
    else if (type === 'close') closeQuestion(g);
    else if (type === 'reveal') reveal(g, ev);
    else if (type === 'ranking' && (g.phase === 'reveal' || g.phase === 'final')) {
      setPhase(g, g.qIndex >= g.questions.length - 1 ? 'final' : 'ranking');
      broadcast(g.eventId, true);
    } else if (type === 'final' && g.phase !== 'lobby') {
      if (g.phase === 'question') closeQuestion(g);
      setPhase(g, 'final');
      broadcast(g.eventId, true);
    } else if (type === 'reset') {
      resetGame(g);
      broadcast(g.eventId, true);
    } else if (type === 'addBots') {
      const n = addBots(g, ev, clampInt(extra.count, 1, MAX_PLAYERS, 8));
      if (!n) err = `参加人数の上限（${MAX_PLAYERS}人）です`;
      broadcast(g.eventId, true);
    } else if (type === 'removeBots') {
      for (const [id, p] of g.players) if (p.bot) { g.players.delete(id); g.answers.delete(id); }
      broadcast(g.eventId, true);
    } else if (type === 'shuffleTeams' && ev.settings.teamMode) {
      // 全員をランダムに均等配分し直す
      const list = shuffled([...g.players.values()]);
      list.forEach((p, i) => (p.team = i % ev.settings.teams.length));
      broadcast(g.eventId, true);
    } else if (type === 'setTeam' && isPlayerId(playerId)) {
      const p = g.players.get(playerId);
      if (p && ev.settings.teamMode && ev.settings.teams[team] !== undefined) p.team = team;
      broadcast(g.eventId, true);
    } else if (type === 'kick' && isPlayerId(playerId)) {
      const p = g.players.get(playerId);
      if (p) {
        for (const sid of p.sockets) io.to(sid).emit('kicked');
        g.players.delete(playerId);
        g.answers.delete(playerId);
        broadcast(g.eventId, true);
      }
    }
    cb(err ? { error: err } : { ok: true });
  });

  socket.on('player:join', async ({ eventId, playerId, name, team, author } = {}, cb = () => {}) => {
    const ev = await loadEvent(eventId).catch(() => null);
    if (!ev) return cb({ error: 'イベントが見つかりません。コードを確認してください' });
    const g = getGame(ev.id);
    const nm = str(name, 16);
    if (!nm) return cb({ error: 'ニックネームを入力してください' });
    let p = isPlayerId(playerId) ? g.players.get(playerId) : null;
    if (!p) {
      if (g.players.size >= MAX_PLAYERS) return cb({ error: `参加人数の上限（${MAX_PLAYERS}人）に達しています` });
      const pid = isPlayerId(playerId) ? playerId : genId();
      p = { id: pid, name: nm, score: 0, correct: 0, totalMs: 0, lastDelta: 0, rank: null, team: null, author: '', sockets: new Set() };
      g.players.set(pid, p);
    }
    p.name = nm;
    // 出題者として名乗る（ゲーム開始後の変更は不可）
    if (author !== undefined && (g.phase === 'lobby' || !p.authorLocked)) {
      const a = str(author, 30);
      p.author = a && a !== HOST_AUTHOR && authorList(ev).includes(a) ? a : '';
    }
    if (g.phase !== 'lobby') p.authorLocked = true;
    // チーム
    if (ev.settings.teamMode) {
      const t = Number(team);
      const valid = Number.isInteger(t) && ev.settings.teams[t] !== undefined;
      const canChoose = ev.settings.teamAssign === 'choose' && (g.phase === 'lobby' || p.team == null);
      if (valid && canChoose) p.team = t;
      if (p.team == null || ev.settings.teams[p.team] === undefined) p.team = pickTeam(g, ev);
    }
    p.sockets.add(socket.id);
    joined = { eventId: ev.id, role: 'player', playerId: p.id };
    cb({ ok: true, playerId: p.id, team: p.team, author: p.author });
    broadcast(ev.id);
    rankedPlayers(g);
    socket.emit('state', playerState(g, ev, p, teamStandings(g, ev)));
  });

  socket.on('player:answer', ({ choice } = {}, cb = () => {}) => {
    if (!joined || joined.role !== 'player') return cb({ error: '未参加です' });
    const g = games.get(joined.eventId);
    const ev = events.get(joined.eventId);
    if (!g || g.phase !== 'question') return cb({ error: '回答受付中ではありません' });
    const now = Date.now();
    if (now > g.deadline) return cb({ error: '時間切れです' });
    const c = Number(choice);
    if (![0, 1, 2, 3].includes(c)) return cb({ error: '不正な選択肢です' });
    if (g.answers.has(joined.playerId)) return cb({ error: 'すでに回答済みです' });
    const p = g.players.get(joined.playerId);
    if (!p) return cb({ error: '未参加です' });
    if (isAuthorOf(ev, p, currentQ(g))) return cb({ error: '自分が出題した問題には答えられません' });
    recordAnswer(g, ev, p, c);
    cb({ ok: true, choice: c });
  });

  socket.on('disconnect', () => {
    if (!joined || joined.role !== 'player') return;
    const g = games.get(joined.eventId);
    const p = g && g.players.get(joined.playerId);
    if (p) {
      p.sockets.delete(socket.id);
      broadcast(joined.eventId);
    }
  });
});

// 停止時（Render無料プランのスリープ・再デプロイ時など）に未保存分を書き出す
async function shutdown() {
  console.log('shutting down, flushing saves…');
  await Promise.all([...saveTimers.keys()].map((id) => flushSave(id)));
  process.exit(0);
}
process.on('SIGTERM', shutdown);
process.on('SIGINT', shutdown);

store
  .init()
  .then(() => {
    server.listen(PORT, () => console.log(`カンパイクイズ running on http://localhost:${PORT} (storage: ${store.kind})`));
  })
  .catch((e) => {
    console.error('storage init failed', e);
    process.exit(1);
  });
