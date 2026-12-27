const load = k => require(`/Users/xian/.npm/_npx/${k}/node_modules/playwright`);
const S=process.argv[2].replace(/\/?$/,'/'); // folder holding cards-page/index.html
(async()=>{let b;const args=['--use-mock-keychain'];
try{b=await load('6bcb61ec6d5aea22').chromium.launch({args})}catch(e){b=await load('e41f203b7505f1fb').chromium.launch({args})}
const p=await (await b.newContext({viewport:{width:390,height:844}})).newPage();const er=[];p.on('pageerror',e=>er.push(e.message));
await p.goto('file://'+S+'cards-page/index.html');await p.waitForTimeout(500);
const ids=await p.$$eval('#grid .card',e=>e.map(x=>x.dataset.id));console.log(ids.length,ids[0],'errors',er.length);
await p.screenshot({path:S+'c390.png'});await b.close()})();
