(function(){
'use strict';
const [lang,heading,terms]=window.DPATerms,[L,events,rows]=window.DPAIndex;
const $=id=>document.getElementById(id), names=['finance','technology','geopolitics','energy','business','society','other'];
const locale=document.documentElement.lang, fmt=new Intl.DateTimeFormat(locale,{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});
const store='dpa.explore.'+lang;
let saved=[],recent=[];
try{[saved,recent]=JSON.parse(localStorage.getItem(store))||[[],[]]}catch(e){}
if(!Array.isArray(saved)||!Array.isArray(recent)){saved=[];recent=[]}
function persist(){try{localStorage.setItem(store,JSON.stringify([saved,recent]))}catch(e){}}
const byid=new Map(rows.map(r=>[r[1],r])),freq=new Map(),features=new Map();
const norm=t=>t.toLowerCase().replace(/ё/g,'е');
const text=new Map();
for(const r of rows){
 let f=new Set(r[7].concat(r[6].map(k=>'@'+k),r[5].map(k=>'#'+k)));
 features.set(r,f);
 for(let k of f)freq.set(k,(freq.get(k)||0)+1);
 text.set(r,norm([r[2],r[3],...r[6],...r[7]].join(' ')));
}
const el=(tag,s,c)=>{let n=document.createElement(tag);if(s!=null)n.textContent=s;if(c)n.className=c;return n};
function button(s,fn,c){let b=el('button',s,c);b.onclick=fn;return b}
function link(s,url){let a=el('a',s);a.href=url;return a}
const date=r=>fmt.format(new Date(r[0]+'T00:00:00Z'));
const mark='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h12a1 1 0 0 1 1 1v17l-7-5-7 5V4a1 1 0 0 1 1-1Z"/></svg>';
function remember(r){recent=[r[1],...recent.filter(k=>k!==r[1])].slice(0,30);persist()}
function articleLink(r,s){
 const a=link(s,location.protocol!=='file:' && r[1].split('#')[0].includes('-') ? r[1] : r[1].replace('#','.html#'));
 a.onclick=()=>{remember(r);snapshot()};
 return a;
}
function weights(list){
 const scores=new Map();
 list.forEach((r,i)=>{if(r)for(let k of features.get(r)){
 let val=Math.log(1+rows.length/(freq.get(k)+1))*(k[0]==='@'?3:k[0]==='#'?2:1);
 scores.set(k,(scores.get(k)||0)+val/(1+i*.2))}});
 return scores;
}
function rank(pool,list){
 const w=weights(list);
 return pool.map(r=>{let score=0;for(let k of features.get(r))score+=w.get(k)||0;
 return [score/Math.sqrt(8+features.get(r).size),r]}).sort((a,b)=>b[0]-a[0]);
}
let P,results=[],offset=0,timer;
function snapshot(){history.replaceState({y:scrollY,n:offset},'',location.href)}
function go(params,replace){
 clearTimeout(timer);
 if(!replace)snapshot();
 const qs=new URLSearchParams(params).toString();
 history[replace?'replaceState':'pushState']({},'',location.pathname+(qs?'?'+qs:''));
 render();window.scrollTo(0,0);
}
function change(k,v){const p=new URLSearchParams(P);if(v)p.set(k,v);else p.delete(k);go(p)}
function topic(k){return k===6?L[26]:L[k+8]}
function topicLink(key,label,r){
 const a=link(label,'?term='+encodeURIComponent(key));
 a.onclick=e=>{if(e.ctrlKey||e.metaKey||e.shiftKey)return;e.preventDefault();remember(r);go({term:key})};
 return a;
}
function excerpt(r){
 const p=el('p'),keys=r[6].slice().sort((a,b)=>b.length-a.length),s=r[3],low=s.toLowerCase(),used=new Set();
 let last=0;
 for(let i=0;i<s.length&&used.size<5;i++){
  if(i&&/[\p{L}\p{N}]/u.test(s[i-1]))continue;
  let k=keys.find(k=>!used.has(k)&&low.startsWith(k,i)&&!/[\p{L}\p{N}]/u.test(s[i+k.length]||''));
  if(!k)continue;
  p.append(s.slice(last,i),topicLink(k,s.slice(i,i+k.length),r));used.add(k);i+=k.length-1;last=i+1;
 }
 p.append(s.slice(last));return p;
}
function card(r){
 const art=el('article',null,'outlet-section'),top=el('div',null,'meta outlet-tags'),time=el('time',date(r));time.dateTime=r[0];
 const cat=link(topic(r[4]),'?topic='+names[r[4]]);
 cat.onclick=e=>{e.preventDefault();go({topic:names[r[4]]})};
 const save=button('',()=>{if(saved.includes(r[1]))saved=saved.filter(x=>x!==r[1]);else{saved.unshift(r[1]);remember(r)}persist();update();if(P.get('view')==='saved')render(offset)});
 function update(){let yes=saved.includes(r[1]);save.className=yes?'on':'';save.setAttribute('aria-pressed',String(yes));save.title=yes?L[19]:L[18];save.setAttribute('aria-label',save.title)}
 save.innerHTML=mark;update();
 top.append(cat,' • ',time,save);
 const h=el('h2');h.append(articleLink(r,r[2]));
 const chips=el('div',null,'chips');
 for(let k of r[5].filter(k=>k!==P.get('event')).slice(0,1)){
  const a=link(events[k],'?event='+k);a.className='event';a.onclick=e=>{e.preventDefault();remember(r);go({event:k})};chips.append(a)
 }
 const visible=(r[2]+' '+r[3]).toLowerCase();
 for(let k of r[6].filter(k=>k!==P.get('term')&&visible.includes(k)).slice(0,3))chips.append(topicLink(k,terms[k],r));
 const foot=el('div',null,'foot'),rel=el('div',null,'related');rel.hidden=true;
 const more=button(L[17]+' ＋',()=>{
  if(!rel.childElementCount){
   remember(r);
   const matches=rank(rows.filter(a=>a!==r),[r]).filter(x=>x[0]>0).slice(0,4);
   for(const [,item] of matches){let a=articleLink(item,item[2]);a.prepend(el('time',date(item)));rel.append(a)}
   if(!matches.length)rel.append(el('p',L[21]));
  }
  rel.hidden=!rel.hidden;more.textContent=L[17]+(rel.hidden?' ＋':' −');more.setAttribute('aria-expanded',String(!rel.hidden))
 });
 more.setAttribute('aria-expanded','false');
 foot.append(articleLink(r,L[16]+(lang==='ar'?' ←':' →')),more);
 const header=el('div',null,'outlet-header'),body=el('div',null,'body-inner');header.append(h,top);body.append(excerpt(r),chips,foot,rel);art.append(header,body);
 return art;
}
function next(n=12){
 const frag=document.createDocumentFragment();
 for(let r of results.slice(offset,offset+n))frag.append(card(r));
 offset+=frag.childNodes.length;$('feed').append(frag);$('more').hidden=offset>=results.length;
}
function render(n=12){
 P=new URLSearchParams(location.search);$('right').classList.remove('shown');
 const q=(P.get('q')||'').slice(0,120),term=(P.get('term')||P.get('company')||'').toLowerCase(),cat=P.get('topic'),ev=P.get('event'),day=P.get('date'),view=P.get('view')||'latest',old=P.has('asc');
 $('day').value=day||'';$('search').value=q;
 for(const id of ['feed','tabs','events','mobile','filter'])$(id).textContent='';
 ['latest','you','saved'].forEach((v,i)=>{let b=button(L[i+2],()=>change('view',v==='latest'?'':v),v===view?'on':'');b.setAttribute('aria-pressed',String(v===view));$('tabs').append(b)});
 function option(id,label,value,count,color){
  const active=value===P.get(id)||(!value&&!cat&&!ev&&!term);
  const fn=()=>{let a={};if(view!=='latest')a.view=view;if(value)a[id]=value;go(a)};
  const b=button(label,fn,active?'on':'');
  
  b.append(el('small',count.toLocaleString(locale)));if(id==='event')$('events').append(b);
  if(id==='topic')$('mobile').append(button(label,fn,active?'on':''));
 }
 option('topic',L[7],null,rows.length,7);
 names.forEach((k,i)=>option('topic',topic(i),k,rows.filter(r=>r[4]===i).length,i));
 const pickEvents=button(L[14]+' ↓',()=>{$('right').classList.toggle('shown');pickEvents.setAttribute('aria-expanded',String($('right').classList.contains('shown')))});
 $('mobile').insertBefore(pickEvents,$('mobile').children[1]);
 const eventCounts=Object.keys(events).map(k=>[k,rows.filter(r=>r[5].includes(k)).length]).filter(x=>x[1]);
 for(let [k,c] of eventCounts)option('event',events[k],k,c);
 $('eventlabel').hidden=!eventCounts.length;
 const words=norm(q).split(/\s+/).filter(Boolean);
 results=rows.filter(r=>(!cat||names[r[4]]===cat)&&(!day||r[0]===day)&&(!ev||r[5].includes(ev))&&(!term||r[6].includes(term))&&(view!=='saved'||saved.includes(r[1]))&&words.every(w=>text.get(r).includes(w)));
 if(view==='you'&&recent.length){
  const ranked=rank(results,recent.map(k=>byid.get(k)));
  results=ranked.filter(x=>!recent.includes(x[1])).concat(ranked.filter(x=>recent.includes(x[1]))).map(x=>x[1])
 }else if(old)results.reverse();
 else if(term||q){
  const score=r=>Number(norm(r[2]).includes(term||norm(q)))*3+Number(norm(r[3]).includes(term||norm(q)));
  results.sort((a,b)=>score(b)-score(a))
 }
 const bar=$('filter');
 if(cat||day||ev||term||q||old){
  bar.append(button([cat?topic(names.indexOf(cat)):'',day,Object.prototype.hasOwnProperty.call(events,ev)?events[ev]:'',Object.prototype.hasOwnProperty.call(terms,term)?terms[term]:term,q].filter(Boolean).join(' · ')+' ×',()=>go({})),el('small',results.length.toLocaleString(locale)));
  if(view==='latest')bar.append(button(old?L[2]+' ↓':L[23]+' ↑',()=>change('asc',old?'':'1'),'sort'))
 }else if(view==='you'&&!recent.length)bar.append(el('small',L[27]));
 offset=0;next(Math.max(12,n));
 if(!results.length){const empty=el('div',null,'empty');empty.append(el('p',view==='saved'&&!saved.length?L[28]:L[21]),button(L[22],()=>go({})));$('feed').append(empty)}
}

$('search').placeholder=L[5];$('search').setAttribute('aria-label',L[5]);
$('search').oninput=e=>{let q=e.target.value;clearTimeout(timer);timer=setTimeout(()=>go(q?{q}: {},P.has('q')),200)};
$('day').onchange=e=>{change('date',e.target.value);$('side').classList.remove('open')};
$('dates').setAttribute('aria-label',L[24]);$('dates').onclick=()=>{$('side').classList.toggle('open');window.scrollTo(0,0);$('day').focus()};
$('eventlabel').textContent=L[14];$('datelabel').textContent=L[24];$('more').textContent=L[20];$('more').onclick=()=>next();
$('up').onclick=()=>window.scrollTo(0,0);$('up').title=L[25];
window.addEventListener('scroll',()=>{$('up').hidden=scrollY<900},{passive:true});
function restore(){const st=history.state||{};render(st.n);window.scrollTo(0,st.y||0)}
history.scrollRestoration='manual';window.addEventListener('popstate',restore);restore();
if('IntersectionObserver' in window)new IntersectionObserver(entries=>{if(entries[0].isIntersecting&&!$('more').hidden)next()},{rootMargin:'500px'}).observe($('more'));
})();
