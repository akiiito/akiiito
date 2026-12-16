const {chromium}=require('playwright');const path=require('path');const DIR='/home/user/akiiito/game/kb_night';
(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader']});
const ctx=await b.newContext({viewport:{width:540,height:960},recordVideo:{dir:'vid',size:{width:540,height:960}}});const pg=await ctx.newPage();
await pg.route('**/*',r=>{const u=new URL(r.request().url());if(u.host==='cdn.jsdelivr.net')return r.fulfill({path:'/tmp/threechk/package'+u.pathname.replace('/npm/three@0.147.0',''),contentType:'text/javascript'});if(u.host==='local')return r.fulfill({path:path.join(DIR,u.pathname==='/'?'index.html':u.pathname)});return r.abort();});
await pg.goto('http://local/#debug');await pg.waitForFunction(()=>!document.getElementById('bStart').disabled,null,{timeout:120000});
await pg.click('#bStart');await pg.waitForTimeout(1500);
await pg.evaluate(()=>{const k=window.__kb;k.setNight(2);document.getElementById('night').textContent='2';k.setCur(k.ANOM.find(a=>a.id==='float'));k.pos.x=1.1;k.pos.y=-3.7;k.look(-0.2,0.0)});
await pg.waitForTimeout(400);
const t0=Date.now();console.log('MARK');
const N=45;for(let i=0;i<=N;i++){const u=i/N,e=u*u*(3-2*u);
 await pg.evaluate(([e])=>{const k=window.__kb;k.pos.x=1.1-0.35*e;k.pos.y=-3.7+1.5*e;k.look(-0.2-0.25*e,0.0+0.22*e)},[e]);await pg.waitForTimeout(33);}
await pg.waitForTimeout(300);
await pg.click('#bSome');await pg.waitForTimeout(1800);
console.log('dur',(Date.now()-t0)/1000);
await ctx.close();await b.close();})();
