// 告知パーツの素材：公開中の https://henna-sekai.github.io/2am-konbini/ を、そのまま1コマずつ撮る（1080x1920・くっきり）
// three.js だけは、許可されたホストにないので同じ版（0.147.0）をローカルから出す。ゲームの中身・画面・文字は公開版のまま。
// 撮る場面：タイトル → 2夜目（実在の異変「商品がひとつ、宙にういていた」）を歩く → 「異常あり」 → クリア → 結果のレシート（キャラでたとえる）
// node game/record_game_promo.js <出力フォルダ>   → 0000.png…＋timeline.json（各コマの表示秒数）
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
const OUT=process.argv[2]||'promo_frames';fs.mkdirSync(OUT,{recursive:true});
(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader']});
const ctx=await b.newContext({viewport:{width:540,height:960},deviceScaleFactor:2});const pg=await ctx.newPage();
await pg.route('**/*',r=>{const u=new URL(r.request().url());if(u.host==='cdn.jsdelivr.net')return r.fulfill({path:'/tmp/threechk/package'+u.pathname.replace(/\/npm\/three@[^/]+/,''),contentType:'text/javascript'});return r.continue();});
let n=0;const tl=[];const shot=async(dur,tag)=>{const f=String(n++).padStart(4,'0')+'.png';await pg.screenshot({path:path.join(OUT,f)});tl.push({f,dur,tag});};
await pg.goto('https://henna-sekai.github.io/2am-konbini/#debug');await pg.waitForFunction(()=>!document.getElementById('bStart').disabled,null,{timeout:120000});
await pg.waitForTimeout(800);await shot(1.4,'title');
await pg.click('#bStart');await pg.waitForTimeout(1500);
await pg.evaluate(()=>{const k=window.__kb;k.setNight(2);document.getElementById('night').textContent='2';k.setCur(k.ANOM.find(a=>a.id==='float'));k.pos.x=1.1;k.pos.y=-3.7;k.look(-0.2,0.0)});
await pg.waitForTimeout(500);
const N=72;for(let i=0;i<=N;i++){const u=i/N,e=u*u*(3-2*u);
 await pg.evaluate(([e])=>{const k=window.__kb;k.pos.x=1.1-0.35*e;k.pos.y=-3.7+1.5*e;k.look(-0.2-0.25*e,0.0+0.22*e)},[e]);await pg.waitForTimeout(40);await shot(i==N?0.35:2.6/N,'walk');}
// 「異常あり」を押す：ボタンが押された見た目を1コマ → 結果のカード
await pg.hover('#bSome');await pg.mouse.down();await shot(0.15,'tap');await pg.mouse.up();
await pg.click('#bSome').catch(()=>{});
const t0=Date.now();while(Date.now()-t0<1600){await shot(0,'clear');}
const cl=tl.filter(x=>x.tag==='clear');cl.forEach(x=>x.dur=1.45/cl.length);
await pg.evaluate(()=>{const k=window.__kb;k.setNight(6);k.setLog({dist:60,time:120,detail:40,nights:5,says:3,decide:[7,8,9,10,12]});k.finish()});
await pg.waitForTimeout(700);await shot(0.3,'result');
const M=36;for(let i=0;i<=M;i++){const u=i/M,e=u*u*(3-2*u);await pg.evaluate(e=>{document.getElementById('result').scrollTop=e*260},e);await pg.waitForTimeout(30);await shot(i==M?0.5:0.9/M,'result');}
fs.writeFileSync(path.join(OUT,'timeline.json'),JSON.stringify(tl,null,0));
console.log('frames',n);await b.close();})();
