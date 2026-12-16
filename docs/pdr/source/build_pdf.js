const fs=require('fs'), path=require('path'), {chromium}=require('playwright');
const src=process.argv[2], out=process.argv[3];
const deck=JSON.parse(fs.readFileSync(path.join(src,'deck.json')));
const css=fs.readFileSync(path.join(src,'deck.css'),'utf8');
const slides=deck.order.map(id=>fs.readFileSync(path.join(src,'slides',id+'.html'),'utf8')).join('\n');
const html=`<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300..700&family=IBM+Plex+Sans:wght@400;600&display=swap" rel="stylesheet">
<style>${css}
@page{size:1920px 1080px;margin:0} html,body{margin:0}
section{width:1920px;height:1080px;overflow:hidden;page-break-after:always;break-after:page}
section>*{flex-shrink:0} aside{display:none}
*{animation:none!important}
x-shape{display:block;flex-shrink:0;clip-path:polygon(0 35%,65% 35%,65% 0,100% 50%,65% 100%,65% 65%,0 65%)}
.tbl{border-collapse:collapse}.tbl td,.tbl th{padding:10px 16px;border-bottom:1px solid var(--rule)}
</style></head><body>${slides}</body></html>`;

(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1920,height:1080}});
await p.setContent(html,{waitUntil:'networkidle'});await p.evaluate(()=>document.fonts.ready);
const over=await p.evaluate(()=>[...document.querySelectorAll('section')].filter(s=>s.scrollHeight>s.clientHeight+2).map(s=>s.id+':'+s.scrollHeight));
console.log('fonts',await p.evaluate(()=>document.fonts.check('32px "IBM Plex Sans"')),'overflow',over);
await p.pdf({path:out,width:'1920px',height:'1080px',printBackground:true});
await b.close();})();
