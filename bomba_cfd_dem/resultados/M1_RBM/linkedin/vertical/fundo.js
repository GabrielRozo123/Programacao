// Renderiza o fundo estático e salva a posição das caixas: node fundo.js
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1350},deviceScaleFactor:1});
await p.goto('file://'+process.cwd()+'/layout.html');await p.waitForFunction(()=>document.body.dataset.ok==='1');await p.waitForTimeout(400);
await p.screenshot({path:'fundo.png'});fs.writeFileSync('caixas.json',JSON.stringify(await p.evaluate(()=>window.CAIXAS),null,1));await b.close();})();
