import http from 'http';import fs from 'fs';import path from 'path';import {createRequire} from 'module';import {execSync} from 'child_process';
const {chromium}=createRequire(execSync('npm root -g').toString().trim()+'/')('playwright');
const [canh,w,h,n,ra]=process.argv.slice(2),T={js:'text/javascript',mjs:'text/javascript',html:'text/html',woff2:'font/woff2'};
const s=http.createServer((q,r)=>{const f=path.join(process.cwd(),decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':T[f.split('.').pop()]||'application/octet-stream'});r.end(d)})}).listen(0);
const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-sandbox']}),p=await b.newPage({viewport:{width:+w,height:+h}});
p.on('console',m=>{if(['error','warning'].includes(m.type()))console.log(m.type(),m.text().slice(0,400))});p.on('pageerror',e=>console.log('LỖI',e.message,e.stack?.split('\n')[1]));
await p.goto(`http://localhost:${s.address().port}/index.html?canh=${canh}&w=${w}&h=${h}&n=${n}`);await p.waitForFunction('window.san',null,{timeout:120000});let t=Date.now(),i=0;console.log('tam giac',await p.evaluate('tri'));
while(i<+n)i=await p.evaluate('buoc(1)');const u=await p.evaluate('chu()');fs.writeFileSync(ra,Buffer.from(u.split(',')[1],'base64'));console.log(ra,((Date.now()-t)/1000).toFixed(1)+'s');await b.close();s.close();
