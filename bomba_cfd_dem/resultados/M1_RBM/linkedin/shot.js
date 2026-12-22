const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1350},deviceScaleFactor:2});
await p.goto('file://'+process.cwd()+'/info.html');await p.waitForFunction(()=>document.body.dataset.ok==='1');await p.waitForTimeout(300);
await p.screenshot({path:'infografico_lingueta.png'});
const h=await p.evaluate(()=>document.body.scrollHeight);console.log('altura',h);await b.close();})();
