const {chromium}=require('playwright');const path=require('path');const DIR='/home/user/akiiito/docs';
(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader']});
const ctx=await b.newContext({viewport:{width:540,height:960},recordVideo:{dir:'vid2',size:{width:540,height:960}}});const pg=await ctx.newPage();
await pg.route('**/*',r=>{const u=new URL(r.request().url());if(u.host==='cdn.jsdelivr.net')return r.fulfill({path:'/tmp/threechk/package'+u.pathname.replace('/npm/three@0.147.0',''),contentType:'text/javascript'});if(u.host==='local')return r.fulfill({path:path.join(DIR,u.pathname==='/'?'index.html':u.pathname)});return r.abort();});
await pg.goto('http://local/#debug');await pg.waitForFunction(()=>!document.getElementById('bStart').disabled,null,{timeout:120000});
await pg.click('#bStart');await pg.waitForTimeout(1200);
// 5晩クリアした体で、結果のレシート（キャラ診断）を出す
await pg.evaluate(()=>{const k=window.__kb;k.setNight(6);k.setLog({dist:60,time:120,detail:40,nights:5,says:3,decide:[7,8,9,10,12]});k.finish()});
await pg.waitForTimeout(700);
const t0=Date.now();console.log('MARK');
// レシートのキャラの絵まで、なめらかにスクロール
for(let i=0;i<=30;i++){const u=i/30,e=u*u*(3-2*u);await pg.evaluate(e=>{document.getElementById('result').scrollTop=e*260},e);await pg.waitForTimeout(33);}
await pg.waitForTimeout(2200);
console.log('dur',(Date.now()-t0)/1000);await ctx.close();await b.close();})();
