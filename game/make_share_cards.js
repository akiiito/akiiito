// make_share_cards.js ― X・LINE で結果をシェアしたときに出る画像（OGP カード 1200x630）を、キャラごとに作る
//   node game/make_share_cards.js → docs/r/<キャラ>.jpg・<キャラ>_g.jpg（金のレシート）と、その画像を OGP に持つ docs/r/<キャラ>.html（ゲームへ移動するだけのページ）
//   three.js は手元の npm 版（/tmp/threechk/package）を使う。字体は Google Fonts（Zen Maru Gothic）
const {chromium} = require('playwright'); const path = require('path'); const fs = require('fs');
const DIR = path.join(__dirname, '..', 'docs'), OUT = path.join(DIR, 'r'), BASE = 'https://henna-sekai.github.io/2am-konbini/';
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
(async () => {
  fs.mkdirSync(OUT, {recursive: true});
  const b = await chromium.launch({args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader']}); const pg = await b.newPage();
  await pg.route('**/*', r => { const u = new URL(r.request().url());
    if (u.host === 'cdn.jsdelivr.net') return r.fulfill({path: '/tmp/threechk/package' + u.pathname.replace('/npm/three@0.147.0', ''), contentType: 'text/javascript'});
    if (u.host === 'local') return r.fulfill({body: fs.readFileSync(path.join(DIR, u.pathname === '/' ? 'index.html' : u.pathname)), contentType: u.pathname === '/' ? 'text/html' : undefined});
    if (/fonts\.(googleapis|gstatic)\.com$/.test(u.host)) return r.continue();
    return r.abort(); });
  await pg.goto('https://local/#debug'); await pg.waitForFunction(() => window.__kb && window.__kb.TYPES, null, {timeout: 120000});
  await pg.evaluate(() => document.fonts.load('900 40px "Zen Maru Gothic"'));
  const list = await pg.evaluate(() => Object.values(window.__kb.TYPES).map(t => [t[0], t[1], window.__kb.CHARA_IMG[t[0]]]));
  for (const [chara, title, key] of list) for (const gold of [false, true]) {
    const b64 = await pg.evaluate(async ([c, g]) => { const bl = await window.__kb.cardBlob(c, g); const a = new Uint8Array(await bl.arrayBuffer()); let s = ''; for (const x of a) s += String.fromCharCode(x); return btoa(s); }, [chara, gold]);
    const name = key + (gold ? '_g' : '');
    fs.writeFileSync(path.join(OUT, name + '.jpg'), Buffer.from(b64, 'base64'));
    const t = `あなたを店のキャラでたとえると【${chara}】タイプ（${title}）`;
    fs.writeFileSync(path.join(OUT, name + '.html'), `<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(t)}｜深夜2時の夜勤</title>
<meta name="description" content="アニメ『深夜2時のコンビニ』の店を歩いて、異変をさがすブラウザゲーム。最後に、あなたを店のキャラでたとえます。">
<meta property="og:type" content="website"><meta property="og:title" content="${esc(t)}">
<meta property="og:description" content="ブラウザゲーム『深夜2時の夜勤』。あなたは、何タイプ？">
<meta property="og:url" content="${BASE}r/${name}.html"><meta property="og:image" content="${BASE}r/${name}.jpg">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="${esc(t)}"><meta name="twitter:description" content="ブラウザゲーム『深夜2時の夜勤』。あなたは、何タイプ？"><meta name="twitter:image" content="${BASE}r/${name}.jpg">
<style>body{background:#0c1424;color:#fff;font-family:sans-serif;text-align:center;padding:40px 16px}a{color:#ffd34d}</style></head>
<body><p><a href="../">ゲーム『深夜2時の夜勤』へ</a></p><script>location.replace("../");</script></body></html>
`);
  }
  console.log('wrote', list.length * 2, 'cards'); await b.close();
})();
