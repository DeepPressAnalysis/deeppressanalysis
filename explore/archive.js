/* DPA Explore 4. No network services. Local scripts work with script-src 'self'. */
(function(){
'use strict';
const [lang,heading,terms] = window.DPATerms;
const [L,events,front,info] = window.DPAIndex;
const {words,norm,resolve,find,kinds} = window.DPAMatch;
const $=id=>document.getElementById(id);
const names=['finance','technology','geopolitics','energy','business','society','other'];
const locale=document.documentElement.lang;
const fmt=new Intl.DateTimeFormat(locale,{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});
const root=new URL('./data/'+lang+'/',document.currentScript.src);
const store='dpa.explore.'+lang;
const messages={
 en:['Loading…','Could not load this part of the archive. Retry','Calendar'],
 ru:['Загрузка…','Часть архива не загрузилась. Повторить','Календарь'],
 ua:['Завантаження…','Не вдалося завантажити частину архіву. Повторити','Календар'],
 de:['Wird geladen…','Ein Teil des Archivs fehlt. Erneut versuchen','Kalender'],
 es:['Cargando…','No se pudo cargar parte del archivo. Reintentar','Calendario'],
 ar:['جارٍ التحميل…','تعذّر تحميل جزء من الأرشيف. أعد المحاولة','التقويم'],
 hi:['लोड हो रहा है…','संग्रह का एक भाग लोड नहीं हुआ। फिर कोशिश करें','कैलेंडर']
}[lang];
let saved=[],recent=[];
try{
 const data=JSON.parse(localStorage.getItem(store));
 if(Array.isArray(data)&&data.every(Array.isArray)&&data.length===2){
  [saved,recent]=data.map(a=>[...new Set(a.filter(x=>typeof x==='string'))]);
  recent=recent.slice(0,30);
 }
}catch{}
function persist(){try{localStorage.setItem(store,JSON.stringify([saved,recent]))}catch{}}
function remember(r){recent=[r[1],...recent.filter(k=>k!==r[1])].slice(0,30);persist()}
const el=(tag,s,c)=>{const n=document.createElement(tag);if(s!=null)n.textContent=s;if(c)n.className=c;return n};
function button(s,fn,c){const b=el('button',s,c);b.type='button';b.onclick=fn;return b}
function link(s,url){const a=el('a',s);a.href=url;return a}
const date=r=>fmt.format(new Date(r[0]+'T00:00:00Z'));
const mark='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h12a1 1 0 0 1 1 1v17l-7-5-7 5V4a1 1 0 0 1 1-1Z"/></svg>';
const cached=new Map(),pending=new Map();
const owns=(obj,k)=>Object.prototype.hasOwnProperty.call(obj,k);
window.DPAReceive=(scope,k,version,data)=>{
 if(scope!==lang || !pending.has(k) || version!==info.versions[k])return;
 const item=pending.get(k);
 if(document.currentScript!==item.script)return;
 cached.set(k,data);
 // Keep recent search partitions and monthly text only.
 const stale=[...cached.keys()].filter(k=>k!=='routes');
 if(stale.length>20)cached.delete(stale[0]);
 item.finish(true,data);
};
function load(k){
 if(cached.has(k))return Promise.resolve(cached.get(k));
 if(pending.has(k))return pending.get(k).promise;
 if(!owns(info.versions,k)||! /^(routes|m\d{6}|w\d{2})$/.test(k))return Promise.reject(new Error(k));
 let done,fail;
 const promise=new Promise((a,b)=>{done=a;fail=b});
 const script=document.createElement('script');
 const timer=setTimeout(()=>finish(false),24000);
 function finish(ok,data){
  if(pending.get(k)?.script!==script)return;
  clearTimeout(timer);pending.delete(k);script.remove();
  if(ok)done(data);else fail(new Error('Unavailable or mismatched archive data: '+k));
 }
 pending.set(k,{script,promise,finish});
 script.onload=script.onerror=()=>finish(false);
 script.src=new URL(k+'.js?v='+info.versions[k],root).href;
 document.head.append(script);
 return promise;
}
let routes,features,byid,freq;
async function directory(){
 if(!routes){
  routes=await load('routes');
  byid=new Map(routes.map((r,i)=>[r[1],i]));
 }
 return routes;
}
async function detail(id){
 if(id>=info.count-front.length)return front[info.count-1-id];
 const [d,path,cat,ev,ids,hints]=routes[id];
 const [start,table]=await load('m'+d.slice(0,7).replace('-',''));
 const [h,t]=table[id-start];
 return [d,path,h,t,cat,ev,ids,hints];
}
function bucket(s){
 let v=0;
 for(const ch of Array.from(s).slice(0,3))v=(v*31+ch.codePointAt(0))%info.buckets;
 return 'w'+String(v).padStart(2,'0');
}
async function lookup(w,prefix){
 const values=await load(bucket(w)),hits=new Set();
 for(const [token,ids] of values){
  if(token===w||(prefix&&token.startsWith(w)))for(const id of ids)hits.add(id);
 }
 return hits;
}
async function query(q){
 const tokens=[...new Set(words(q).filter(w=>Array.from(w).length>=2))];
 const exact=resolve(q);
 if(!tokens.length)return exact ? i=>routes[i][4].includes(exact) : ()=>false;
 // A short name such as Arm or Fed must not match ordinary words such as army or federal.
 if(exact && (q.length<=3 || ['arm','visa','apple','meta','intel','amazon','ice','who','fed','trump','turkey','musk'].includes(exact)))
  return i=>routes[i][4].includes(exact);
 const sets=await Promise.all(tokens.map(async(w,i)=>{
  const alias=resolve(w);
  const hit=await lookup(w,i===tokens.length-1&&w.length>=4&&!alias);
  return j=>hit.has(j)||(alias&&routes[j][4].includes(alias));
 }));
 return i=>(exact&&routes[i][4].includes(exact))||sets.every(test=>test(i));
}
function prepareRank(){
 if(features)return;
 freq=new Map();
 features=routes.map(r=>{
  const items=[...r[4].map(k=>'@'+k),...r[3].map(k=>'#'+k),...r[5]];
  for(const key of items)freq.set(key,(freq.get(key)||0)+1);
  return items;
 });
}
function rank(pool,list,related=false){
 prepareRank();
 const scores=new Map();
 list.forEach((id,i)=>{
  if(id==null)return;
  for(const k of features[id]){
   const count=freq.get(k);
   const type=typeof k==='number'?'word':k[0]==='#'?'event':kinds[k.slice(1)];
   const strength=type==='geo'?0.45:type==='word'?0.7:type==='event'?3.3:2.5;
   const points=strength*Math.log(1+routes.length/(count+1))/(1+i*.22);
   scores.set(k,(scores.get(k)||0)+points);
  }
 });
 const ranked=[];
 for(const id of pool){
  if(related&&list.includes(id))continue;
  let total=0,sharedWords=0,sharedSubject=false;
  for(const k of features[id]){
   const w=scores.get(k);
   if(!w)continue;
   if(typeof k==='number'){if(freq.get(k)<routes.length*.06)sharedWords++}
   else if(k[0]==='#'||(kinds[k.slice(1)]!=='geo'&&freq.get(k)<routes.length*.15))sharedSubject=true;
   total+=w;
  }
  if(related&&!sharedSubject&&sharedWords<2)continue;
  if(list.length&&routes[list[0]]?.[2]===routes[id][2])total*=1.12;
  ranked.push([total/Math.sqrt(12+features[id].length),id]);
 }
 return ranked.sort((a,b)=>b[0]-a[0]||b[1]-a[1]).map(p=>p[1]);
}
let P,results=[],offset=0,timer,generation=0,busy=false;
function snapshot(){history.replaceState({y:scrollY,n:offset},'',location.href)}
function go(params,replace=false){
 clearTimeout(timer);
 if(!replace)snapshot();
 const qs=new URLSearchParams(params).toString();
 history[replace?'replaceState':'pushState']({},'',location.pathname+(qs?'?'+qs:''));
 render();window.scrollTo(0,0);
}
function change(k,v){const p=new URLSearchParams(P);if(v)p.set(k,v);else p.delete(k);go(p)}
function topic(k){return k===6?L[26]:L[k+8]}
function articleLink(r,s){
 const [file,hash]=r[1].split('#');
 const suffix=location.protocol!=='file:' && file.includes('-') ? '' : '.html';
 const a=link(s,encodeURIComponent(file)+suffix+'#'+encodeURIComponent(hash));
 a.onclick=()=>{remember(r);snapshot()};
 return a;
}
function topicLink(id,label,r){
 const a=link(label,'?term='+encodeURIComponent(id));
 a.onclick=e=>{if(e.ctrlKey||e.metaKey||e.shiftKey)return;e.preventDefault();remember(r);go({term:id})};
 return a;
}
function excerpt(r){
 const p=el('p'),s=r[3],allowed=new Set(r[6]),used=new Set();
 const context=new Set(words(r[2]+' '+s));
 let last=0;
 for(const [start,end,k] of find(s,context,allowed)){
  if(used.has(k))continue;
  p.append(s.slice(last,start),topicLink(k,s.slice(start,end),r));last=end;used.add(k);
  if(used.size===5)break;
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
  const a=link(events[k],'?event='+k);a.className='event';
  a.onclick=e=>{e.preventDefault();remember(r);go({event:k})};chips.append(a)
 }
 const active=resolve(P.get('term')||P.get('company')||'');
 for(const k of r[6].filter(k=>k!==active&&owns(terms,k)).slice(0,3))chips.append(topicLink(k,terms[k],r));
 const foot=el('div',null,'foot'),rel=el('div',null,'related');rel.hidden=true;
 const more=button(L[17]+' ＋',async()=>{
  if(!rel.childElementCount){
   remember(r);more.disabled=true;more.textContent=messages[0];
   try{
    await directory();
    const ids=rank(routes.keys(),[byid.get(r[1])],true).slice(0,8);
    const matched=await Promise.all(ids.map(detail));
    const seen=new Set([norm(r[2])]);
    for(const item of matched){
     if(seen.has(norm(item[2])))continue;
     seen.add(norm(item[2]));
     const a=articleLink(item,item[2]);a.prepend(el('time',date(item)));rel.append(a);
     if(rel.childElementCount>=4)break;
    }
    if(!rel.childElementCount)rel.append(el('p',L[21]));
   }catch{more.textContent=messages[1];return}
   finally{more.disabled=false}
  }
  rel.hidden=!rel.hidden;more.textContent=L[17]+(rel.hidden?' ＋':' −');more.setAttribute('aria-expanded',String(!rel.hidden))
 });
 more.setAttribute('aria-expanded','false');
 foot.append(articleLink(r,L[16]+(lang==='ar'?' ←':' →')),more);
 const header=el('div',null,'outlet-header'),body=el('div',null,'body-inner');header.append(h,top);body.append(excerpt(r),chips,foot,rel);art.append(header,body);
 return art;
}
async function next(n=12){
 if(busy||offset>=results.length)return;
 const ticket=generation;
 busy=true;$('more').disabled=true;$('more').textContent=messages[0];
 try{
  const ids=results.slice(offset,offset+n);
  if(!routes && ids.some(i=>i<info.count-front.length))await directory();
  const slice=await Promise.all(ids.map(detail));
  if(ticket!==generation)return;
  const frag=document.createDocumentFragment();
  for(const r of slice)frag.append(card(r));
  offset+=slice.length;$('feed').append(frag);$('more').hidden=offset>=results.length;
  $('more').textContent=L[20];
 }catch{
  if(ticket===generation){$('more').hidden=false;$('more').textContent=messages[1]}
 }finally{if(ticket===generation){busy=false;$('more').disabled=false}}
}
function controls(view,cat,ev,term){
 for(const id of ['feed','tabs','events','mobile','filter'])$(id).textContent='';
 ['latest','you','saved'].forEach((v,i)=>{let b=button(L[i+2],()=>change('view',v==='latest'?'':v),v===view?'on':'');b.setAttribute('aria-pressed',String(v===view));$('tabs').append(b)});
 function option(id,label,value,count){
  const active=value===P.get(id)||(!value&&!cat&&!ev&&!term);
  const fn=()=>{let a={};if(view!=='latest')a.view=view;if(value)a[id]=value;go(a)};
  const b=button(label,fn,active?'on':'');
  b.setAttribute('aria-pressed',String(active));
  if(id==='event'){b.append(el('small',count.toLocaleString(locale)));$('events').append(b)}
  else $('mobile').append(b);
 }
 option('topic',L[7],null,info.count);
 names.forEach((k,i)=>option('topic',topic(i),k));
 const pick=button(L[14]+' ↓',()=>{$('right').classList.toggle('shown');pick.setAttribute('aria-expanded',String($('right').classList.contains('shown')))});
 pick.setAttribute('aria-expanded','false');pick.setAttribute('aria-controls','right');
 if(Object.keys(info.events).length)$('mobile').insertBefore(pick,$('mobile').children[1]);
 for(const k of Object.keys(events))if(info.events[k])option('event',events[k],k,info.events[k]);
 for(const a of document.querySelectorAll('a[data-lang]')){
  const p=new URLSearchParams(P);if(term){p.set('term',term);p.delete('company')}
  a.search=p.toString();
 }
}
async function render(n=12,y=0){
 const ticket=++generation;
 busy=false;offset=0;results=[];clearTimeout(timer);
 $('more').disabled=false;$('more').hidden=true;$('more').textContent=L[20];
 P=new URLSearchParams(location.search);$('right').classList.remove('shown');
 const q=(P.get('q')||'').slice(0,120).trim(),raw=(P.get('term')||P.get('company')||'').slice(0,120);
 const term=resolve(raw),cat=P.get('topic'),ev=P.get('event'),day=P.get('date'),view=P.get('view')||'latest',old=P.has('asc');
 $('day').value=day||'';if(document.activeElement!==$('search')||!q)$('search').value=q;
 controls(view,cat,ev,term||raw);
 const bar=$('filter'),need=cat||day||ev||raw||q||old||view==='saved'||(view==='you'&&recent.length);
 try{
  if(need){
   bar.append(el('small',messages[0]));
   const [,check,legacy]=await Promise.all([directory(),q?query(q):null,raw&&!term?query(raw):null]);
   if(ticket!==generation)return;
   bar.textContent='';
   const favorites=new Set(saved);
   for(let i=routes.length-1;i>=0;i--){
    const r=routes[i];
    if((!cat||names[r[2]]===cat)&&(!day||r[0]===day)&&(!ev||r[3].includes(ev))&&(!term||r[4].includes(term))&&
       (view!=='saved'||favorites.has(r[1]))&&(!check||check(i))&&(!legacy||legacy(i)))results.push(i);
   }
   if(view==='you'&&recent.length){
    const ranked=rank(results,recent.map(k=>byid.get(k)).filter(i=>i!=null));
    results=ranked.filter(i=>!recent.includes(routes[i][1])).concat(ranked.filter(i=>recent.includes(routes[i][1])));
   }else if(old)results.reverse();
   else if(term||q){
    const key=term||resolve(q);
    if(key){
     const score=i=>{const ix=routes[i][4].indexOf(key);return ix<0?999:ix};
     results.sort((a,b)=>score(a)-score(b));
    }
   }
  }else results=Array.from({length:info.count},(_,i)=>info.count-i-1);
  if(cat||day||ev||raw||q||old){
   bar.append(button([cat&&names.includes(cat)?topic(names.indexOf(cat)):'',day,owns(events,ev)?events[ev]:'',term?terms[term]:raw,q].filter(Boolean).join(' · ')+' ×',()=>go({})),el('small',results.length.toLocaleString(locale)));
   if(view==='latest')bar.append(button(old?L[2]+' ↓':L[23]+' ↑',()=>change('asc',old?'':'1'),'sort'))
  }else if(view==='you'&&!recent.length)bar.append(el('small',L[27]));
  await next(Math.max(12,n||12));
  if(ticket!==generation)return;
  if(!results.length){const empty=el('div',null,'empty');empty.append(el('p',view==='saved'&&!saved.length?L[28]:L[21]),button(L[22],()=>go({})));$('feed').append(empty)}
  if(y)window.scrollTo({top:y,behavior:'instant'});
 }catch{
  if(ticket!==generation)return;
  bar.replaceChildren(button(messages[1],()=>render(n,y)));
 }
}
$('search').placeholder=L[5];$('search').setAttribute('aria-label',L[5]);
$('search').oninput=e=>{let q=e.target.value;clearTimeout(timer);timer=setTimeout(()=>go(q?{q}: {},P.has('q')),220)};
$('day').onchange=e=>{change('date',e.target.value);$('side').classList.remove('open')};
$('dates').setAttribute('aria-label',messages[2]);$('dates').onclick=()=>{$('side').classList.toggle('open');window.scrollTo(0,0);$('day').focus()};
$('eventlabel').textContent=L[14];$('datelabel').textContent=L[24];$('more').textContent=L[20];$('more').onclick=()=>next();
$('up').onclick=()=>window.scrollTo(0,0);$('up').title=L[25];$('up').hidden=true;
window.addEventListener('scroll',()=>{$('up').hidden=scrollY<900},{passive:true});
function restore(){const st=history.state||{};render(st.n,st.y)}
history.scrollRestoration='manual';window.addEventListener('popstate',restore);restore();
if('IntersectionObserver' in window)new IntersectionObserver(entries=>{
 if(entries[0].isIntersecting&&!$('more').hidden&&$('more').textContent!==messages[1])next()
},{rootMargin:'500px'}).observe($('more'));
})();
