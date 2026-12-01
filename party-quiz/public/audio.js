// カンパイクイズ サウンドエンジン
// すべて Web Audio でその場で合成するオリジナルのBGM・効果音（音源ファイル不要）。
// 幹事がアップロードした音源があれば、その場面だけ差し替えて再生する。
const Sound = (() => {
  let ctx = null, master, bgmBus, sfxBus, noiseBuf;
  let enabled = true;
  let volume = 0.7;
  let custom = {}; // slot -> url
  let current = null; // { slot, stop() }
  let hurry = false;

  const N = (name) => {
    // 'A4' → 周波数
    const m = /^([A-G])(#|b)?(-?\d)$/.exec(name);
    const base = { C: -9, D: -7, E: -5, F: -4, G: -2, A: 0, B: 2 }[m[1]] + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0);
    return 440 * Math.pow(2, (base + (Number(m[3]) - 4) * 12) / 12);
  };

  function ensure() {
    if (!ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      ctx = new AC();
      master = ctx.createGain();
      const comp = ctx.createDynamicsCompressor();
      comp.threshold.value = -14;
      comp.ratio.value = 4;
      master.connect(comp).connect(ctx.destination);
      bgmBus = ctx.createGain();
      bgmBus.gain.value = 0.55;
      bgmBus.connect(master);
      sfxBus = ctx.createGain();
      sfxBus.gain.value = 0.9;
      sfxBus.connect(master);
      noiseBuf = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate);
      const d = noiseBuf.getChannelData(0);
      for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
      applyVolume();
    }
    if (ctx.state === 'suspended') ctx.resume();
    return ctx;
  }
  function applyVolume() {
    if (master) master.gain.value = enabled ? volume : 0;
    if (current && current.el) current.el.volume = enabled ? volume : 0;
  }

  // ------------------------------------------------------------ 楽器
  function tone(freq, t, dur, { type = 'sine', vol = 0.2, attack = 0.005, release = null, dest = sfxBus, cutoff = 0, detune = 0, slideTo = 0 } = {}) {
    const o = ctx.createOscillator();
    const g = ctx.createGain();
    o.type = type;
    o.frequency.setValueAtTime(freq, t);
    if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, t + dur);
    o.detune.value = detune;
    const rel = release ?? dur;
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(vol, t + attack);
    g.gain.exponentialRampToValueAtTime(0.0001, t + Math.max(attack + 0.01, rel));
    let node = o;
    if (cutoff) {
      const f = ctx.createBiquadFilter();
      f.type = 'lowpass';
      f.frequency.setValueAtTime(cutoff, t);
      f.frequency.exponentialRampToValueAtTime(Math.max(200, cutoff / 4), t + rel);
      node.connect(f);
      node = f;
    }
    node.connect(g).connect(dest);
    o.start(t);
    o.stop(t + rel + 0.05);
  }
  function noise(t, dur, { vol = 0.2, type = 'highpass', freq = 6000, q = 0.7, dest = sfxBus, attack = 0.002 } = {}) {
    const s = ctx.createBufferSource();
    s.buffer = noiseBuf;
    const f = ctx.createBiquadFilter();
    f.type = type;
    f.frequency.value = freq;
    f.Q.value = q;
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(vol, t + attack);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    s.connect(f).connect(g).connect(dest);
    s.start(t, Math.random());
    s.stop(t + dur + 0.05);
  }
  const kick = (t, dest, vol = 0.9) => tone(150, t, 0.28, { vol, slideTo: 42, dest });
  const snare = (t, dest, vol = 0.35) => { noise(t, 0.16, { vol, type: 'bandpass', freq: 1900, q: 0.6, dest }); tone(190, t, 0.08, { vol: vol * 0.5, type: 'triangle', dest }); };
  const hat = (t, dest, vol = 0.08, open = false) => noise(t, open ? 0.22 : 0.045, { vol, freq: 8000, dest });
  const crash = (t, dest = sfxBus, vol = 0.35) => noise(t, 1.6, { vol, freq: 5000, dest, attack: 0.003 });
  const bass = (f, t, d, dest, vol = 0.32) => tone(f, t, d, { type: 'sawtooth', vol, cutoff: 900, dest, release: d });
  const pluck = (f, t, dest, vol = 0.12, d = 0.18) => tone(f, t, d, { type: 'square', vol, cutoff: 3200, dest });
  const stab = (fs, t, dest, vol = 0.07, d = 0.16) => fs.forEach((f, i) => tone(f, t, d, { type: 'sawtooth', vol, cutoff: 2600, detune: i % 2 ? 6 : -6, dest }));
  const brass = (fs, t, d, dest = sfxBus, vol = 0.09) => fs.forEach((f, i) => {
    tone(f, t, d, { type: 'sawtooth', vol, attack: 0.03, cutoff: 3500, detune: -7, dest });
    tone(f, t, d, { type: 'sawtooth', vol: vol * 0.8, attack: 0.03, cutoff: 3500, detune: 7, dest });
  });
  const wood = (t, dest, vol = 0.25, f = 1250) => tone(f, t, 0.05, { type: 'sine', vol, dest });

  // ------------------------------------------------------------ BGM（16分音符のステップシーケンサー）
  const SONGS = {
    // 待機中：明るく弾むループ（C - Am - F - G）
    lobby: {
      bpm: 124,
      bars: [['C3', ['C4', 'E4', 'G4']], ['A2', ['A3', 'C4', 'E4']], ['F2', ['F3', 'A3', 'C4']], ['G2', ['G3', 'B3', 'D4']]],
      step(i, t, out) {
        const [root, chord] = this.bars[Math.floor(i / 16) % 4];
        const s = i % 16;
        if (s % 4 === 0) kick(t, out, 0.7);
        if (s === 4 || s === 12) snare(t, out, 0.22);
        if (s % 2 === 1) hat(t, out, 0.05);
        if (s % 2 === 0) bass(N(root) * (s % 4 === 2 ? 2 : 1), t, 0.16, out, 0.22);
        if (s === 3 || s === 6 || s === 10 || s === 14) stab(chord.map(N), t, out, 0.045);
        const arp = [0, 1, 2, 1, 0, 2, 1, 2];
        if (s % 2 === 0) pluck(N(chord[arp[(s / 2) % 8]]) * 2, t, out, 0.035, 0.12);
      },
    },
    // 回答中：考え中のドキドキ（Am - Am - F - E）。残り5秒で加速＆音数アップ
    question: {
      bpm: 138,
      bars: [['A2', ['A4', 'C5', 'E5']], ['A2', ['A4', 'D5', 'E5']], ['F2', ['F4', 'A4', 'C5']], ['E2', ['E4', 'G#4', 'B4']]],
      step(i, t, out) {
        const [root, chord] = this.bars[Math.floor(i / 16) % 4];
        const s = i % 16;
        if (s % 8 === 0 || (hurry && s % 4 === 0)) kick(t, out, 0.6);
        if (hurry && (s === 4 || s === 12)) snare(t, out, 0.2);
        hat(t, out, s % 4 === 2 ? 0.06 : 0.025);
        if (s % 2 === 0) bass(N(root) * (s % 4 === 2 ? 2 : 1), t, 0.1, out, 0.24);
        if (s % 4 === 0) wood(t, out, 0.12, s === 0 ? 1500 : 1250);
        const motif = [0, 2, 1, 2, 0, 2, 1, 0];
        if (s % 2 === 0 && (hurry || s % 4 === 0)) pluck(N(chord[motif[(s / 2) % 8] % 3]), t, out, hurry ? 0.06 : 0.05, 0.14);
      },
    },
    // 途中ランキング：ゆったりめの集計BGM
    ranking: {
      bpm: 100,
      bars: [['D3', ['D4', 'F#4', 'A4']], ['B2', ['B3', 'D4', 'F#4']], ['G2', ['G3', 'B3', 'D4']], ['A2', ['A3', 'C#4', 'E4']]],
      step(i, t, out) {
        const [root, chord] = this.bars[Math.floor(i / 16) % 4];
        const s = i % 16;
        if (s === 0 || s === 10) kick(t, out, 0.6);
        if (s === 4 || s === 12) snare(t, out, 0.18);
        if (s % 2 === 0) hat(t, out, 0.035);
        if (s % 4 === 0) bass(N(root), t, 0.35, out, 0.22);
        if (s === 0 || s === 8) stab(chord.map(N), t, out, 0.035, 0.6);
      },
    },
    // 最終結果：お祝いループ（C - F - G - C）
    final: {
      bpm: 128,
      bars: [['C3', ['C4', 'E4', 'G4']], ['F2', ['F3', 'A3', 'C4']], ['G2', ['G3', 'B3', 'D4']], ['C3', ['C4', 'E4', 'G4']]],
      step(i, t, out) {
        const [root, chord] = this.bars[Math.floor(i / 16) % 4];
        const s = i % 16;
        if (s % 4 === 0) kick(t, out, 0.75);
        if (s === 4 || s === 12) snare(t, out, 0.28);
        hat(t, out, s % 2 ? 0.05 : 0.02);
        if (s % 2 === 0) bass(N(root) * (s % 4 === 2 ? 2 : 1), t, 0.14, out, 0.24);
        if (s === 0 || s === 6 || s === 12) brass(chord.map(N), t, 0.22, out, 0.035);
        const mel = ['G5', 'E5', 'G5', 'C6', 'A5', 'F5', 'A5', 'C6', 'B5', 'G5', 'B5', 'D6', 'C6', 'G5', 'E5', 'C5'];
        if (s % 4 === 0) pluck(N(mel[(Math.floor(i / 16) % 4) * 4 + s / 4]), t, out, 0.045, 0.2);
      },
    },
  };

  function playSynth(slot) {
    const song = SONGS[slot];
    const out = ctx.createGain();
    out.gain.value = 0.0001;
    out.gain.exponentialRampToValueAtTime(1, ctx.currentTime + 0.4);
    out.connect(bgmBus);
    let step = 0;
    let next = ctx.currentTime + 0.08;
    const timer = setInterval(() => {
      const spb = 60 / (song.bpm * (slot === 'question' && hurry ? 1.22 : 1)) / 4;
      while (next < ctx.currentTime + 0.15) {
        song.step(step, next, out);
        step++;
        next += spb;
      }
    }, 25);
    return {
      slot,
      stop() {
        clearInterval(timer);
        const now = ctx.currentTime;
        out.gain.cancelScheduledValues(now);
        out.gain.setValueAtTime(out.gain.value, now);
        out.gain.exponentialRampToValueAtTime(0.0001, now + 0.35);
        setTimeout(() => out.disconnect(), 600);
      },
    };
  }
  function playCustom(slot, url) {
    const el = new Audio(url);
    el.loop = true;
    el.volume = enabled ? volume : 0;
    el.play().catch(() => {});
    return {
      slot,
      el,
      stop() {
        const v0 = el.volume;
        let k = 0;
        const fade = setInterval(() => {
          k++;
          el.volume = Math.max(0, v0 * (1 - k / 8));
          if (k >= 8) { clearInterval(fade); el.pause(); }
        }, 40);
      },
    };
  }

  // ------------------------------------------------------------ 効果音（すべてオリジナル）
  const sfx = {
    // 問題が出た瞬間：「ジャン！」
    question() {
      const t = ctx.currentTime + 0.02;
      noise(t, 0.35, { vol: 0.18, type: 'bandpass', freq: 1200, q: 0.4, attack: 0.25 });
      brass([N('C4'), N('E4'), N('G4'), N('C5')], t + 0.25, 0.45, sfxBus, 0.07);
      kick(t + 0.25, sfxBus, 0.9);
      crash(t + 0.25, sfxBus, 0.25);
    },
    // 残り5秒のカウント
    tick(sec) { wood(ctx.currentTime + 0.01, sfxBus, 0.35, sec <= 3 ? 1650 : 1250); },
    // 誰かが回答したとき（小さく）
    answered() { tone(N('E6'), ctx.currentTime + 0.01, 0.06, { vol: 0.05, type: 'triangle' }); },
    // 締め切り：ブザー
    close() {
      const t = ctx.currentTime + 0.02;
      [0, 0.32].forEach((d) => {
        tone(118, t + d, 0.28, { type: 'square', vol: 0.12, cutoff: 1400 });
        tone(124, t + d, 0.28, { type: 'square', vol: 0.12, cutoff: 1400 });
      });
    },
    // 正解発表：ドラムロール → 「ピンポーン」
    reveal(rollSec = 1.1) {
      const t = ctx.currentTime + 0.02;
      const n = Math.floor(rollSec / 0.045);
      for (let i = 0; i < n; i++) snare(t + i * 0.045, sfxBus, 0.06 + (0.16 * i) / n);
      const r = t + rollSec;
      kick(r, sfxBus, 1);
      crash(r, sfxBus, 0.3);
      [['E6', 0], ['C6', 0.22]].forEach(([nn, d]) => {
        tone(N(nn), r + d, 0.9, { vol: 0.22, type: 'sine' });
        tone(N(nn) * 2, r + d, 0.5, { vol: 0.05, type: 'sine' });
      });
      return rollSec * 1000;
    },
    // ランキング：短いドラムロール → シンバル
    ranking() {
      const t = ctx.currentTime + 0.02;
      for (let i = 0; i < 18; i++) snare(t + i * 0.05, sfxBus, 0.05 + i * 0.008);
      kick(t + 0.9, sfxBus, 1);
      crash(t + 0.9, sfxBus, 0.3);
      brass([N('D4'), N('F#4'), N('A4')], t + 0.9, 0.5, sfxBus, 0.06);
    },
    // 最終結果：ファンファーレ
    fanfare() {
      const t = ctx.currentTime + 0.05;
      const tr = 0.13;
      const line = [['G4', 0, tr], ['G4', tr, tr], ['G4', tr * 2, tr], ['C5', tr * 3, tr * 3], ['G4', tr * 6, tr * 1.5], ['C5', tr * 7.5, tr * 0.5], ['E5', tr * 8, tr * 2], ['D5', tr * 10, tr], ['E5', tr * 11, tr], ['G5', tr * 12, tr * 6]];
      line.forEach(([nn, d, len]) => brass([N(nn), N(nn) / 2], t + d, len * 0.95, sfxBus, 0.075));
      brass([N('C4'), N('E4'), N('G4')], t + tr * 12, tr * 6, sfxBus, 0.045);
      [0, tr * 3, tr * 6, tr * 8, tr * 12].forEach((d) => kick(t + d, sfxBus, 0.8));
      crash(t + tr * 12, sfxBus, 0.35);
      for (let i = 0; i < 10; i++) snare(t + tr * 10 + i * 0.026, sfxBus, 0.05 + i * 0.01);
      return tr * 18 * 1000;
    },
    // 待機画面に人が入ったとき
    join() { const t = ctx.currentTime + 0.01; tone(N('G5'), t, 0.08, { vol: 0.06, type: 'triangle' }); tone(N('C6'), t + 0.07, 0.12, { vol: 0.06, type: 'triangle' }); },
  };

  return {
    get unlocked() { return !!ctx && ctx.state === 'running'; },
    unlock() { return ensure(); },
    setEnabled(v) { enabled = !!v; applyVolume(); },
    get enabled() { return enabled; },
    setVolume(v) { volume = Math.max(0, Math.min(1, v)); applyVolume(); },
    setCustom(map) { custom = map || {}; },
    setHurry(v) { hurry = !!v; },
    // 場面のBGMを切り替える（同じ場面なら続けて流す）
    bgm(slot) {
      if (!ensure()) return;
      if (current && current.slot === slot) return;
      if (current) current.stop();
      current = null;
      hurry = false;
      if (!slot) return;
      current = custom[slot] ? playCustom(slot, custom[slot]) : playSynth(slot);
    },
    // 内蔵BGMの試聴（幹事ページ用）
    preview(slot, ms = 6000) {
      this.bgm(slot);
      clearTimeout(this._pv);
      this._pv = setTimeout(() => this.bgm(null), ms);
    },
    play(name, ...args) {
      if (!ensure() || !enabled) return 0;
      try { return sfx[name](...args) || 0; } catch (e) { console.warn(e); return 0; }
    },
  };
})();
