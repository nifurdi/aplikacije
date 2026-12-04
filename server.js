// Zajednički poslužitelj za sve aplikacije: /<ime>/ poslužuje apps/<ime>/public
const http=require('http'),fs=require('fs'),path=require('path');
const ROOT=path.join(__dirname,'apps');
const T={'.html':'text/html; charset=utf-8','.js':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.svg':'image/svg+xml','.ico':'image/x-icon','.webmanifest':'application/manifest+json','.mp3':'audio/mpeg','.wav':'audio/wav','.woff2':'font/woff2'};
function apps(){try{return fs.readdirSync(ROOT).filter(n=>fs.existsSync(path.join(ROOT,n,'public'))).map(n=>{let m={};try{m=JSON.parse(fs.readFileSync(path.join(ROOT,n,'app.json')))}catch(e){}return{id:n,ime:m.ime||n,opis:m.opis||'',verzija:m.verzija||''}})}catch(e){return[]}}
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function home(res){const l=apps();res.writeHead(200,{'content-type':T['.html'],'cache-control':'no-cache'});res.end(`<!doctype html><html lang="hr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Aplikacije</title><style>body{font-family:system-ui,sans-serif;margin:0;padding:24px;background:#111;color:#eee}h1{margin:0 0 16px}a{display:block;padding:16px;margin:10px 0;border-radius:12px;background:#222;color:#fff;text-decoration:none}small{color:#999;display:block;margin-top:4px}</style><h1>Aplikacije</h1>${l.length?l.map(a=>`<a href="/${esc(a.id)}/">${esc(a.ime)} ${a.verzija?'<small>v'+esc(a.verzija)+'</small>':''}${a.opis?'<small>'+esc(a.opis)+'</small>':''}</a>`).join(''):'<p>Još nema aplikacija.</p>'}</html>`)}
http.createServer((req,res)=>{
  const u=decodeURIComponent(req.url.split('?')[0]);
  if(u==='/health'){res.writeHead(200);return res.end('ok')}
  if(u==='/'||u==='')return home(res);
  const m=u.match(/^\/([a-z0-9-]+)(\/.*)?$/);
  if(!m)return res.writeHead(404).end('404');
  if(!m[2])return res.writeHead(301,{location:'/'+m[1]+'/'}).end();
  const base=path.join(ROOT,m[1],'public');
  let f=path.normalize(path.join(base,m[2]));
  if(!f.startsWith(base))return res.writeHead(403).end();
  if(m[2].endsWith('/'))f=path.join(f,'index.html');
  fs.readFile(f,(e,d)=>{if(e)return res.writeHead(404).end('404');res.writeHead(200,{'content-type':T[path.extname(f)]||'application/octet-stream','cache-control':/\.(html|json)$/.test(f)||f.endsWith('sw.js')?'no-cache':'public, max-age=3600'});res.end(d)});
}).listen(process.env.PORT||3000,()=>console.log('aplikacije spremne'));
