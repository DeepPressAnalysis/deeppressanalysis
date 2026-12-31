(function(){
'use strict';
if(!window.DPATerms||document.getElementById('dpa-explore'))return;
const [lang,label,terms]=window.DPATerms;
const folder=new URL('../'+lang+'/archive.html',document.currentScript.src).href;
const entry=document.createElement('a');entry.id='dpa-explore';entry.href=folder;entry.textContent=label+(lang==='ar'?' ←':' →');
const heading=document.querySelector('.briefing-summary,.site-title,header,h1');
if(heading)heading.insertAdjacentElement(heading.matches('header')?'beforeend':'afterend',entry);
else document.body.prepend(entry);
const keys=Object.keys(terms).sort((a,b)=>b.length-a.length);
const regex=new RegExp('(^|[^\\p{L}\\p{N}_])('+keys.map(s=>s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).join('|')+')(?![\\p{L}\\p{N}_])','giu');
function enhance(box){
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
function jump(){
 const dest=document.getElementById(location.hash.slice(1));if(!dest||!dest.matches('[id^="art-"],[id^="dpa-story-"]'))return;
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
