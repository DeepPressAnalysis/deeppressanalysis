(function(){
'use strict';
if(!window.DPATerms||document.getElementById('dpa-explore'))return;
const [lang,label,terms]=window.DPATerms;
const folder=new URL('../'+lang+'/archive.html',document.currentScript.src).href;
const entry=document.createElement('a');entry.id='dpa-explore';entry.href=folder;const names={en:'Explore / Archive',ru:'Лента / Архив',ua:'Стрічка / Архів',es:'Explorar / Archivo',de:'Entdecken / Archiv',ar:'استكشف / الأرشيف',hi:'खोजें / संग्रह'};
const inner=document.createElement('span');inner.className='inner';inner.textContent=names[lang]||label;entry.append(inner);
const heading=document.querySelector('.briefing-summary,.site-title,header,h1');
if(heading)heading.insertAdjacentElement(heading.matches('header')?'beforeend':'afterend',entry);
else document.body.prepend(entry);
(function liquid(){
 const canvas=document.createElement('canvas');canvas.setAttribute('aria-hidden','true');entry.append(canvas);
 const ctx=canvas.getContext('2d');if(!ctx){canvas.remove();return;}
 const w=240,h=60,pad=50;canvas.width=w+100;canvas.height=h+100;
 const base=[],add=(x,y)=>base.push([x+pad,y+pad]);
 for(let j=1;j<8;j++)add(h/2+(w-h)/8*j,0);
 add(w-h/5,0);add(w+h/10,h/2);add(w-h/5,h);
 for(let j=7;j>0;j--)add(h/2+(w-h)/8*j,h);
 add(h/5,h);add(-h/10,h/2);add(h/5,0);
 const groups=[1,2].map(level=>base.map(([x,y])=>({x,y,ix:x,iy:y,vx:0,vy:0,level})));
 let mx=-1000,my=-1000,lastX=0,lastY=0,sx=0,sy=0,dirX=0,dirY=0,raf=0,visible=true;
 
 function pointer(e){const r=canvas.getBoundingClientRect(),x=(e.clientX-r.left)*canvas.width/r.width,y=(e.clientY-r.top)*canvas.height/r.height;if(mx>-999){sx=Math.max(-100,Math.min(100,x-mx));sy=Math.max(-100,Math.min(100,y-my));dirX=Math.sign(sx);dirY=Math.sign(sy);}mx=x;my=y;}
 document.addEventListener('pointermove',pointer,{passive:true});
 document.addEventListener('pointerdown',pointer,{passive:true});
 document.addEventListener('pointerup',e=>{if(e.pointerType!=='mouse'){mx=-1000;my=-1000;}},{passive:true});
 document.documentElement.addEventListener('pointerleave',()=>{mx=-1000;my=-1000;});
 let sample=0;
 function draw(t){raf=0;
 ctx.clearRect(0,0,canvas.width,canvas.height);
 const gx=Math.min(Math.max(mx,0),canvas.width),gy=Math.min(Math.max(my,0),canvas.height),distance=Math.hypot(gx-canvas.width/2,gy-canvas.height/2)/Math.hypot(canvas.width/2,canvas.height/2);
 const gradient=ctx.createRadialGradient(gx,gy,300+300*distance,gx,gy,0);gradient.addColorStop(0,'#102ce5');gradient.addColorStop(1,'#E406D6');
 groups.forEach((g,j)=>{for(const p of g){p.vx+=(p.ix-p.x)/(20*p.level);p.vy+=(p.iy-p.y)/(20*p.level);const d=1-Math.hypot(p.ix-mx,p.iy-my)/70;if(d>0&&d<1){if((dirX>0&&mx>p.x)||(dirX<0&&mx<p.x))p.vx=sx/4*d;if((dirY>0&&my>p.y)||(dirY<0&&my<p.y))p.vy=sy/4*d;}p.vx*=.95;p.vy*=.95;p.x+=p.vx;p.y+=p.vy;}
 ctx.fillStyle=j?gradient:'#1CE2D8';ctx.beginPath();ctx.moveTo(g[0].x,g[0].y);g.forEach((p,i)=>{const n=g[(i+1)%g.length],x=(p.x+n.x)/2,y=(p.y+n.y)/2;ctx.bezierCurveTo(p.x,p.y,x,y,x,y);});ctx.fill();});
 sx*=.8;sy*=.8;if(visible&&!document.hidden)raf=requestAnimationFrame(draw);
 }
 function start(){if(raf)cancelAnimationFrame(raf);raf=0;if(visible&&!document.hidden)draw(performance.now());}
 if('IntersectionObserver'in window)new IntersectionObserver(([e])=>{visible=e.isIntersecting;start();}).observe(entry);
 document.addEventListener('visibilitychange',start);start();
})();
const keys=window.DPAMatch ? [] : Object.keys(terms).sort((a,b)=>b.length-a.length);
const regex=new RegExp('(^|[^\\p{L}\\p{N}_])('+keys.map(s=>s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).join('|')+')(?![\\p{L}\\p{N}_])','giu');
function legacyEnhance(box){
 let count=0;
 const seen=new Set(),nodes=[],walker=document.createTreeWalker(box,NodeFilter.SHOW_TEXT);
 while(walker.nextNode())if(!walker.currentNode.parentElement.closest('a,button,select,textarea,script,style,svg,code,pre,sup,h1,h2,h3,h4,[contenteditable]'))nodes.push(walker.currentNode);
 const tech=/chip|processor|holdings|nvidia|qualcomm|чип|процессор|semiconductor|softbank/i.test(box.textContent);
 for(let node of nodes){
  let t=node.data,last=0,m,frag=document.createDocumentFragment();regex.lastIndex=0;
  while(count<18&&(m=regex.exec(t))){
   const k=m[2].toLowerCase(),name=terms[k];
   if(!name||seen.has(k)||(k==='arm'&&!tech))continue;
   if((name===name.toUpperCase()||['meta','arm','fed'].includes(k))&&name!==m[2]&&m[2]!==name.toUpperCase())continue;
   const a=document.createElement('a');a.className='dpa-topic';a.href=folder+'?term='+encodeURIComponent(k);a.textContent=m[2];a.title=label+' · '+name;
   frag.append(t.slice(last,m.index+m[1].length),a);
   last=regex.lastIndex;seen.add(k);count++;
  }
  if(last){frag.append(t.slice(last));node.replaceWith(frag)}
  if(count>=18)break;
 }
}
// Legacy dictionaries may still be cached during the first automatic refresh.
const matcher=window.DPAMatch;
function enhance(box){
 if (!matcher) return legacyEnhance(box);
 const context=new Set(matcher.words((box.closest('article')||box).textContent));
 const used=new Set(), nodes=[];
 const walker=document.createTreeWalker(box,NodeFilter.SHOW_TEXT);
 while(walker.nextNode()){
  const parent=walker.currentNode.parentElement;
  if(!parent.closest('a,button,select,summary,textarea,script,style,svg,code,pre,sup,h1,h2,h3,h4,[contenteditable],.ref-list'))nodes.push(walker.currentNode);
 }
 for(const node of nodes){
  const text=node.data;
  if(!text.trim())continue;
  const fragment=document.createDocumentFragment();
  let last=0;
  for (const [start,end,id] of matcher.find(text,context)){
   if(used.has(id))continue;
   const a=document.createElement('a');
   a.className='dpa-topic';a.href=folder+'?term='+encodeURIComponent(id);
   a.title=label+' · '+terms[id];a.textContent=text.slice(start,end);
   fragment.append(text.slice(last,start),a);last=end;used.add(id);
   if(used.size===18)break;
  }
  if(last){fragment.append(text.slice(last));node.replaceWith(fragment)}
  if(used.size>=18)break;
 }
}

function jump(){
 let id;try{id=decodeURIComponent(location.hash.slice(1))}catch{return}const dest=document.getElementById(id);if(!dest||!dest.matches('[id^="art-"],[id^="dpa-story-"]'))return;
 const parent=dest.closest('article,.article-card,.article-item')||dest;
 const details=parent.querySelector('details');
 if(details)details.open=true;
 const trigger=parent.querySelector('.article-trigger,.article-header');
 if(!details&&trigger&&(trigger.getAttribute('aria-expanded')==='false'||(!trigger.hasAttribute('aria-expanded')&&!parent.matches('.open,.active')&&trigger.querySelector('.article-toggle,.toggle-icon'))))trigger.click();
 requestAnimationFrame(()=>{parent.scrollIntoView();window.scrollBy(0,-55)});
}
function init(){
 document.querySelectorAll('.article-body,.body-inner,.article-text,.briefing-summary').forEach(b=>{if(!b.parentElement.closest('.article-body,.body-inner,.article-text'))enhance(b)});
 jump();
}
window.addEventListener('hashchange',jump);
document.addEventListener('click',function(e){
 const a=e.target.closest('a[href^="#art-"]');
 if(a&&a.hash===location.hash)requestAnimationFrame(jump);
});
if(document.readyState==='complete')init();else document.addEventListener('DOMContentLoaded',init,{once:true});
})();
