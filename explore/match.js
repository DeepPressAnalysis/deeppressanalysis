// Appended by build.py. The same alias & word-boundary rules serve both articles and the feed.
(function () {
  'use strict';
  const [, , labels, aliases, kinds, contexts] = window.DPATerms;
  const forms = new Map();
  for (const [spelling, [id, mode]] of Object.entries(aliases)) {
    const parts = spelling.split(' '), first = parts[0];
    if (!forms.has(first)) forms.set(first, []);
    forms.get(first).push({id, mode, parts});
  }
  for (const options of forms.values()) options.sort((a,b) => b.parts.length-a.parts.length);
  const fold = s => s.normalize('NFC').toLowerCase().replace(/ё/g,'е')
    .replace(/[\u0640\u064b-\u065f\u0670\u200b-\u200f\ufeff]/g,'');
  const wordRE = /[\p{L}\p{N}][\p{L}\p{N}\p{M}]*/gu;
  const words = s => fold(s).match(wordRE) || [];
  const norm = s => words(s).join(' ');
  const owns = (obj,k) => Object.prototype.hasOwnProperty.call(obj,k);
  function resolve(input) {
    const s = input.trim().toLowerCase(), n = norm(s);
    if (owns(labels,s)) return s;
    return owns(aliases,n) ? aliases[n][0] : '';
  }
  function find(text, context, allowed) {
    const units = Array.from(text.matchAll(wordRE), x => ({s:x[0], v:fold(x[0]), at:x.index, end:x.index+x[0].length}));
    const found = [];
    for (let i=0;i<units.length;i++) {
      const u=units[i], opts=forms.get(u.v);
      if (!opts) continue;
      const item=opts.find(({parts,id,mode})=>{
        if (allowed && !allowed.has(id)) return false;
        if (parts.some((x,j)=>units[i+j]?.v!==x)) return false;
        if (mode===1 && parts.some((_,j)=>units[i+j].s.toUpperCase()!==units[i+j].s)) return false;
        if (mode===2 && u.s[0].toUpperCase()!==u.s[0]) return false;
        if (parts.length===1 && contexts[id] && /^[a-z]+$/.test(u.v) && !contexts[id].some(x=>context.has(x))) return false;
        if (id==='gaza' && u.v==='в' && parts.at(-1)==='газе' && units[i+1].s[0]==='г')return false;
        if (id==='turkey' && ['thanksgiving','roast','poultry'].some(x=>context.has(x))) return false;
        if (id==='trump' && ['jr','junior'].includes(units[i+parts.length]?.v)) return false;
        return true;
      });
      if (!item) continue;
      i+=item.parts.length-1;
      found.push([u.at,units[i].end,item.id]);
    }
    return found;
  }
  window.DPAMatch={words,norm,resolve,find,kinds};
})();
