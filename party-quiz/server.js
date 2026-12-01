'use strict';
/**
 * Party Quiz サーバー
 * - Express: 画面配信・問題編集API・画像アップロード
 * - Socket.IO: ゲーム進行（スクリーン / プレイヤー間のリアルタイム同期）
 * データは DATA_DIR 配下に JSON とアップロード画像として保存する。
 */
const express = require('express');
const http = require('http');
const { Server } = require('socket.io');
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const QRCode = require('qrcode');

const PORT = Number(process.env.PORT) || 3000;
const DATA_DIR = process.env.DATA_DIR || path.join(__dirname, 'data');
const EVENTS_DIR = path.join(DATA_DIR, 'events');
const UPLOAD_DIR = path.join(DATA_DIR, 'uploads');
const MAX_PLAYERS = Number(process.env.MAX_PLAYERS) || 100;
const MAX_QUESTIONS = 200;
const MAX_SUBMISSIONS = 1000;

fs.mkdirSync(EVENTS_DIR, { recursive: true });
fs.mkdirSync(UPLOAD_DIR, { recursive: true });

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
const safeEqual = (a, b) => {
  const ba = Buffer.from(String(a || ''));
  const bb = Buffer.from(String(b || ''));
  return ba.length === bb.length && crypto.timingSafeEqual(ba, bb);
};
const isImageUrl = (u) => typeof u === 'string' && /^\/uploads\/[a-f0-9]{16,40}\.(jpg|png|webp|gif)$/.test(u);

// ----------------------------------------------------------------- storage
const events = new Map(); // id -> event
const saveTimers = new Map();

function eventPath(id) {
  return path.join(EVENTS_DIR, `${id}.json`);
}
function loadEvent(id) {
  if (!isEventId(id)) return null;
  if (events.has(id)) return events.get(id);
  try {
    const ev = JSON.parse(fs.readFileSync(eventPath(id), 'utf8'));
    events.set(id, ev);
    return ev;
  } catch {
    return null;
  }
}
function saveEvent(ev) {
  clearTimeout(saveTimers.get(ev.id));
  saveTimers.set(
    ev.id,
    setTimeout(() => {
      saveTimers.delete(ev.id);
      const tmp = eventPath(ev.id) + '.tmp';
      fs.writeFile(tmp, JSON.stringify(ev), (err) => {
        if (err) return console.error('save failed', err);
        fs.rename(tmp, eventPath(ev.id), (e2) => e2 && console.error('rename failed', e2));
      });
    }, 300)
  );
}

function sanitizeQuestion(q, fallbackTime) {
  const choices = Array.isArray(q && q.choices) ? q.choices.slice(0, 4).map((c) => str(c, 60)) : [];
  while (choices.length < 4) choices.push('');
  return {
    id: typeof q.id === 'string' && /^[a-f0-9]{16}$/.test(q.id) ? q.id : genId(),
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
  return {
    defaultTime: clampInt(s.defaultTime, 5, 120, 15),
    shuffleChoices: !!s.shuffleChoices,
    rankingEvery: clampInt(s.rankingEvery, 0, 50, 3),
    speedBonus: s.speedBonus !== false,
  };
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
  res.setHeader('Referrer-Policy', 'no-referrer'); // ホストキー入りURLを外部に漏らさない
  next();
});
app.use(express.static(path.join(__dirname, 'public'), { extensions: ['html'] }));
app.use('/uploads', express.static(UPLOAD_DIR, { maxAge: '7d', immutable: true }));

const json = express.json({ limit: '1mb' });

function requireHost(req, res, next) {
  const ev = loadEvent(req.params.id);
  if (!ev) return res.status(404).json({ error: 'イベントが見つかりません' });
  if (!safeEqual(req.get('x-host-key'), ev.hostKey)) return res.status(403).json({ error: '幹事用キーが違います' });
  req.ev = ev;
  next();
}
function requireEvent(req, res, next) {
  const ev = loadEvent(String(req.params.id || '').toUpperCase());
  if (!ev) return res.status(404).json({ error: 'イベントが見つかりません。コードを確認してください' });
  req.ev = ev;
  next();
}

app.post('/api/events', json, (req, res) => {
  if (!rateLimit('create:' + req.ip, 20, 60 * 60_000)) return res.status(429).json({ error: '作成回数が多すぎます' });
  let id;
  do id = genCode(); while (fs.existsSync(eventPath(id)));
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
  saveEvent(ev);
  res.json({ id, hostKey: ev.hostKey });
});

// 参加者向け（公開情報のみ）
app.get('/api/events/:id/public', requireEvent, (req, res) => {
  res.json({ id: req.ev.id, title: req.ev.title, acceptSubmissions: req.ev.acceptSubmissions !== false });
});

// 幹事向け
app.get('/api/events/:id', requireHost, (req, res) => {
  const { hostKey, ...rest } = req.ev;
  res.json(rest);
});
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
  const { hostKey, ...rest } = ev;
  res.json(rest);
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
  const items = (Array.isArray(b.items) ? b.items : []).slice(0, 20).map((q) => sanitizeQuestion({ ...q, author: name, id: undefined }, ev.settings.defaultTime));
  const valid = items.filter((q) => q.text && q.choices.every((c) => c));
  if (!valid.length) return res.status(400).json({ error: '有効な問題がありません（問題文と4つの選択肢が必要です）' });
  ev.submissions.push({ id: genId(), name, createdAt: new Date().toISOString(), items: valid });
  saveEvent(ev);
  res.json({ ok: true, count: valid.length });
});

// 画像アップロード（ブラウザ側で縮小済みのものを想定）
const MAGIC = [
  { ext: 'jpg', test: (b) => b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff },
  { ext: 'png', test: (b) => b.slice(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])) },
  { ext: 'gif', test: (b) => b.slice(0, 4).toString('latin1') === 'GIF8' },
  { ext: 'webp', test: (b) => b.slice(0, 4).toString('latin1') === 'RIFF' && b.slice(8, 12).toString('latin1') === 'WEBP' },
];
app.post('/api/events/:id/upload', requireEvent, express.raw({ type: 'image/*', limit: '3mb' }), (req, res) => {
  if (!rateLimit('up:' + req.ip, 60, 10 * 60_000)) return res.status(429).json({ error: 'アップロードが多すぎます' });
  const buf = req.body;
  if (!Buffer.isBuffer(buf) || buf.length < 12) return res.status(400).json({ error: '画像を送信してください' });
  const kind = MAGIC.find((m) => m.test(buf));
  if (!kind) return res.status(400).json({ error: '対応していない画像形式です' });
  const name = `${crypto.randomBytes(12).toString('hex')}.${kind.ext}`;
  fs.writeFile(path.join(UPLOAD_DIR, name), buf, (err) => {
    if (err) return res.status(500).json({ error: '保存に失敗しました' });
    res.json({ url: `/uploads/${name}` });
  });
});

// 参加用QRコード
app.get('/api/events/:id/qr.svg', requireEvent, async (req, res) => {
  const url = `${req.protocol}://${req.get('host')}/play?e=${req.ev.id}`;
  const svg = await QRCode.toString(url, { type: 'svg', margin: 1, color: { dark: '#000', light: '#fff' } });
  res.type('image/svg+xml').send(svg);
});

app.get('/healthz', (req, res) => res.send('ok'));

// -------------------------------------------------------------------- game
const server = http.createServer(app);
const io = new Server(server, { maxHttpBufferSize: 1e5, pingInterval: 10000, pingTimeout: 20000 });

const games = new Map(); // eventId -> game

function getGame(eventId) {
  let g = games.get(eventId);
  if (!g) {
    g = { eventId, phase: 'lobby', qIndex: -1, questions: [], players: new Map(), answers: new Map(), deadline: 0, startedAt: 0, timer: null, lastReveal: null };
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

function currentQ(g) {
  return g.questions[g.qIndex] || null;
}

function counts(g) {
  const c = [0, 0, 0, 0];
  for (const a of g.answers.values()) c[a.choice]++;
  return c;
}

function screenState(g, ev) {
  const q = currentQ(g);
  const showAnswer = g.phase === 'reveal';
  const ranked = rankedPlayers(g);
  return {
    title: ev.title,
    eventId: ev.id,
    phase: g.phase,
    qIndex: g.qIndex,
    total: g.questions.length || prepareQuestions(ev).length,
    now: Date.now(),
    deadline: g.deadline,
    timeLimit: q ? q.timeLimit : 0,
    question: q && g.phase !== 'lobby' && g.phase !== 'final' ? { text: q.text, image: q.image, choices: q.choices, author: q.author, note: showAnswer ? q.note : '' } : null,
    answer: showAnswer && q ? q.answer : null,
    counts: showAnswer ? counts(g) : null,
    answered: g.answers.size,
    fastest: showAnswer && g.lastReveal ? g.lastReveal.fastest : [],
    players: [...g.players.values()].map((p) => ({ id: p.id, name: p.name, connected: p.sockets.size > 0 })),
    ranking: g.phase === 'ranking' || g.phase === 'final' ? ranked.slice(0, g.phase === 'final' ? 10 : 10).map((p) => ({ name: p.name, score: p.score, rank: p.rank, correct: p.correct, delta: p.lastDelta })) : [],
    isLast: g.qIndex >= g.questions.length - 1,
  };
}

function playerState(g, ev, p) {
  const q = currentQ(g);
  const a = g.answers.get(p.id);
  const base = {
    title: ev.title,
    phase: g.phase,
    qIndex: g.qIndex,
    total: g.questions.length,
    now: Date.now(),
    deadline: g.deadline,
    timeLimit: q ? q.timeLimit : 0,
    me: { name: p.name, score: p.score, rank: p.rank || null, players: g.players.size },
    myChoice: a ? a.choice : null,
    question: null,
    result: null,
  };
  if (q && (g.phase === 'question' || g.phase === 'closed' || g.phase === 'reveal')) {
    base.question = { text: q.text, choices: q.choices };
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
    const ev = loadEvent(id);
    const g = games.get(id);
    if (!ev || !g) continue;
    rankedPlayers(g);
    io.to(`screen:${id}`).emit('state', screenState(g, ev));
    for (const p of g.players.values()) {
      for (const sid of p.sockets) io.to(sid).emit('state', playerState(g, ev, p));
    }
  }
  dirty.clear();
}

function setPhase(g, phase) {
  g.phase = phase;
  clearTimeout(g.timer);
  g.timer = null;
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
  g.timer = setTimeout(() => closeQuestion(g, ev), g.deadline - Date.now() + 300);
  broadcast(g.eventId, true);
}

function closeQuestion(g, ev) {
  if (g.phase !== 'question') return;
  setPhase(g, 'closed');
  g.deadline = Date.now();
  broadcast(g.eventId, true);
}

function reveal(g, ev) {
  if (g.phase === 'question') closeQuestion(g, ev);
  if (g.phase !== 'closed') return;
  const q = currentQ(g);
  const limitMs = q.timeLimit * 1000;
  const correctOnes = [];
  for (const [pid, a] of g.answers) {
    const p = g.players.get(pid);
    if (!p) continue;
    if (a.choice === q.answer) {
      const speed = Math.max(0, 1 - a.ms / limitMs);
      const pts = ev.settings.speedBonus ? Math.round(500 + 500 * speed) : 1000;
      p.score += pts;
      p.correct += 1;
      p.totalMs += a.ms;
      p.lastDelta = pts;
      correctOnes.push({ name: p.name, ms: a.ms });
    } else {
      p.lastDelta = 0;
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
      return closeQuestion(g, ev);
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

  socket.on('screen:join', ({ eventId, hostKey } = {}, cb = () => {}) => {
    const ev = loadEvent(eventId);
    if (!ev || !safeEqual(hostKey, ev.hostKey)) return cb({ error: 'イベントIDか幹事用キーが違います' });
    joined = { eventId: ev.id, role: 'screen' };
    socket.join(`screen:${ev.id}`);
    const g = getGame(ev.id);
    cb({ ok: true });
    socket.emit('state', screenState(g, ev));
  });

  socket.on('host:action', ({ type, playerId } = {}, cb = () => {}) => {
    if (!joined || joined.role !== 'screen') return cb({ error: '権限がありません' });
    const ev = loadEvent(joined.eventId);
    const g = getGame(joined.eventId);
    let err;
    if (type === 'advance') err = advance(g, ev);
    else if (type === 'close') closeQuestion(g, ev);
    else if (type === 'reveal') reveal(g, ev);
    else if (type === 'ranking' && (g.phase === 'reveal' || g.phase === 'final')) {
      setPhase(g, g.qIndex >= g.questions.length - 1 ? 'final' : 'ranking');
      broadcast(g.eventId, true);
    } else if (type === 'final' && g.phase !== 'lobby') {
      if (g.phase === 'question') closeQuestion(g, ev);
      setPhase(g, 'final');
      broadcast(g.eventId, true);
    } else if (type === 'reset') {
      resetGame(g);
      broadcast(g.eventId, true);
    } else if (type === 'kick' && typeof playerId === 'string') {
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

  socket.on('player:join', ({ eventId, playerId, name } = {}, cb = () => {}) => {
    const id = String(eventId || '').toUpperCase().trim();
    const ev = loadEvent(id);
    if (!ev) return cb({ error: 'イベントが見つかりません。コードを確認してください' });
    const g = getGame(ev.id);
    const nm = str(name, 16);
    if (!nm) return cb({ error: 'ニックネームを入力してください' });
    let p = typeof playerId === 'string' && /^[a-f0-9]{16}$/.test(playerId) ? g.players.get(playerId) : null;
    if (!p) {
      if (g.players.size >= MAX_PLAYERS) return cb({ error: `参加人数の上限（${MAX_PLAYERS}人）に達しています` });
      const pid = typeof playerId === 'string' && /^[a-f0-9]{16}$/.test(playerId) ? playerId : genId();
      p = { id: pid, name: nm, score: 0, correct: 0, totalMs: 0, lastDelta: 0, rank: null, sockets: new Set() };
      g.players.set(pid, p);
    } else {
      p.name = nm;
    }
    p.sockets.add(socket.id);
    joined = { eventId: ev.id, role: 'player', playerId: p.id };
    cb({ ok: true, playerId: p.id });
    broadcast(ev.id);
    socket.emit('state', playerState(g, ev, p));
  });

  socket.on('player:answer', ({ choice } = {}, cb = () => {}) => {
    if (!joined || joined.role !== 'player') return cb({ error: '未参加です' });
    const g = games.get(joined.eventId);
    if (!g || g.phase !== 'question') return cb({ error: '回答受付中ではありません' });
    const now = Date.now();
    if (now > g.deadline) return cb({ error: '時間切れです' });
    const c = Number(choice);
    if (![0, 1, 2, 3].includes(c)) return cb({ error: '不正な選択肢です' });
    if (g.answers.has(joined.playerId)) return cb({ error: 'すでに回答済みです' });
    g.answers.set(joined.playerId, { choice: c, ms: Math.max(0, now - g.startedAt) });
    cb({ ok: true, choice: c });
    io.to(`screen:${g.eventId}`).emit('answered', { answered: g.answers.size, players: g.players.size });
    // 全員回答したら自動で締め切る
    const active = [...g.players.values()].filter((p) => p.sockets.size > 0).length;
    if (g.answers.size >= active && active > 0) setTimeout(() => closeQuestion(g, loadEvent(g.eventId)), 800);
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

server.listen(PORT, () => {
  console.log(`Party Quiz running on http://localhost:${PORT}`);
});
