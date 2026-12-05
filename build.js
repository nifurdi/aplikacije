// Slaže stranicu za GitHub Pages u _site/: popis aplikacija + apps/<ime>/public -> _site/<ime>/
const fs=require('fs'),path=require('path');
const ROOT=path.join(__dirname,'apps'),OUT=path.join(__dirname,'_site');
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
fs.rmSync(OUT,{recursive:true,force:true});fs.mkdirSync(OUT,{recursive:true});
const l=(fs.existsSync(ROOT)?fs.readdirSync(ROOT):[]).filter(n=>/^[a-z0-9-]+$/.test(n)&&fs.existsSync(path.join(ROOT,n,'public'))).sort().map(n=>{
  let m={};try{m=JSON.parse(fs.readFileSync(path.join(ROOT,n,'app.json')))}catch(e){}
  fs.cpSync(path.join(ROOT,n,'public'),path.join(OUT,n),{recursive:true});
  return{id:n,ime:m.ime||n,opis:m.opis||'',verzija:m.verzija||''}});
// vanjske aplikacije u svojim repozitorijima
const vanjske=[{ime:'WormoCid',url:'https://nifurdi.github.io/WormoCid/',opis:'Crvi, bazuke i razoriv teren'},{ime:'WormAj',url:'https://nifurdi.github.io/WormAj/',opis:'Pojedi ili budi pojeden'},{ime:'Brick Game',url:'https://nifurdi.github.io/Brick-Game/',opis:'Klasični Brick Game'}];
const a=(href,ime,v,opis)=>`<a href="${esc(href)}">${esc(ime)}${v?' <small>v'+esc(v)+'</small>':''}${opis?'<small>'+esc(opis)+'</small>':''}</a>`;
fs.writeFileSync(path.join(OUT,'index.html'),`<!doctype html><html lang="hr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Aplikacije</title><style>body{font-family:system-ui,sans-serif;margin:0;padding:24px;background:#111;color:#eee}h1{margin:0 0 16px}h2{font-size:15px;color:#999;margin:22px 0 6px}a{display:block;padding:16px;margin:10px 0;border-radius:12px;background:#222;color:#fff;text-decoration:none}small{color:#999;display:block;margin-top:4px}</style><h1>Aplikacije</h1>${l.map(x=>a('./'+x.id+'/',x.ime,x.verzija,x.opis)).join('')}<h2>Igre</h2>${vanjske.map(x=>a(x.url,x.ime,'',x.opis)).join('')}</html>`);
fs.writeFileSync(path.join(OUT,'.nojekyll'),'');
console.log('aplikacija:',l.length);
