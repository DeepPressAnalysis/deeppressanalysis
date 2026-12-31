"""DPA Explore. Run python3 -I explore/build.py at the repo root. Python 3.10+, stdlib.
Stable story keys keep existing bookmarks. Language bundles are deterministic.
Use --full for a cold run and --review OUT to export editorial review files.
"""
import argparse, collections, csv, datetime, hashlib, html, json, os, re, sys
import unicodedata, zlib
from pathlib import Path
from itertools import groupby
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
D = Path('explore')
LANG = ('en', 'ru', 'ua', 'es', 'de', 'ar', 'hi')
DATA = D/'data'
BUCKETS = 64
PENDING = {}
warnings = []
def get(f):
    return f.read_bytes().decode('utf8')
def clean(s):
    return ' '.join(html.unescape(re.sub('<[^>]+>',' ',s)).split()).replace(' ,',',').replace(' .','.')
def digest(b):
    return hashlib.sha256(b).hexdigest()
def dump(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c').replace('\u2028',r'\u2028').replace('\u2029',r'\u2029')
def check(ok,message):
    if not ok:
        raise ValueError(message)
def stage(path,value):
    content = value.encode() if isinstance(value,str) else value
    if not path.exists() or path.read_bytes()!=content:
        PENDING[path]=content
def table(filename):
    for i,raw in enumerate(get(D/filename).splitlines(),1):
        if raw.strip() and not raw.lstrip().startswith('#'):
            yield i,[x.strip() for x in raw.split('|')]
def save_source(f,s,rows):
    # Do not serialize a DOM back into articles. Only the three imports and missing
    # legacy anchors can be added in pages(). Check every target before committing.
    check(s.count('explore/links.js')==1 and s.count('explore/links.css')==1 and s.count('-terms.js')==1,f'{f}: missing or duplicate imports')
    ids=collections.Counter(re.findall(r'''(?<![\w-])id\s*=\s*["']([^"']+)["']''',s))
    keys=[r[1].split('#',1)[1] for r in rows]
    check(len(set(keys))==len(keys) and all(ids[a]==1 for a in keys),f'{f}: missing or duplicate anchor')
    stage(f,s)

# The two original template families, including historical IDs and local dates.
title=re.compile(r'<(h[234]|span|div)\b([^>]*?class=["\'][^"\']*(?<![\w-])(?:article-title|art-title|section-title)(?![\w-])[^"\']*["\'][^>]*)>(.*?)</\1>',re.I|re.S)
body=re.compile(r'<div\b[^>]*class=["\'][^"\']*(?<![\w-])(?:article-body|body-inner|article-text)(?![\w-])[^"\']*["\'][^>]*>',re.I)
tags=re.compile(r'</?div\b[^>]*>',re.I)
from html.parser import HTMLParser
class Issue(HTMLParser):
 """Read native details without rewriting the published article or guessing its id."""
 def __init__(self):
  super().__init__()
  self.rows=[];self.article=None;self.part=None;self.depth=0
  self.published='';self.time='';self.canonical='';self.h='';self.b=''
 def handle_starttag(self,tag,attrs):
  a=dict(attrs);c=(a.get('class') or '').split()
  if tag=='meta' and a.get('property')=='article:published_time':self.published=a.get('content','')
  if tag=='time' and not self.time:self.time=a.get('datetime','')
  if tag=='link' and a.get('rel')=='canonical':self.canonical=a.get('href','')
  if tag=='article' and 'article-item' in c:
   self.article=a.get('id','');self.h='';self.b=''
  if self.article is None:return
  if tag=='h3' and 'art-title' in c:self.part='h3'
  if tag=='div' and self.depth:self.depth+=1
  elif tag=='div' and 'body-inner' in c:self.part='div';self.depth=1
  if self.part=='div' and tag in ('p','li','td','th','br','h4','div','ul','tr'):self.b+=' '
 def handle_data(self,s):
  if self.part=='h3':self.h+=s
  if self.part=='div':self.b+=s
 def handle_endtag(self,tag):
  if tag=='div' and self.depth:self.depth-=1
  if tag==self.part and not self.depth:self.part=None
  if tag=='article' and self.article is not None:
   self.rows.append((self.article,' '.join(self.h.split()),' '.join(self.b.split())))
   self.article=None;self.part=None;self.depth=0
def native(s,f,lang,date):
 p=Issue();p.feed(s);p.close()
 if not p.rows:return None
 # Keep the local calendar date, including 00:00 CET/CEST.
 stamp=p.published or (re.search(r'"datePublished"\s*:\s*"([0-9-]+)',s) or ['',''])[1] or p.time or date
 date=datetime.date.fromisoformat(stamp[:10]).isoformat() if stamp else None
 if f.stem!='index' and not date:raise ValueError(f'{f}: missing publication date')
 if f.stem!='index' and p.canonical and not f.stem.isdigit():
  expected=f'https://deeppressanalysis.com/{lang}/{f.stem}'
  if p.canonical!=expected:print(f'::warning::{f} canonical differs from {expected}. Check the file name and URL.')
 records=[]
 for n,(anchor,h,b) in enumerate(p.rows,1):
  if not re.fullmatch(r'art-[\w-]+',anchor) or not h or not b:raise ValueError(f'{f}: check id, h3.art-title and div.body-inner for art-{n}')
  records.append((date,f.stem+'#'+anchor,h,b))
 return records

def pages(f,lang,date):
 s=get(f)
 if not s.strip() or re.search(r'http-equiv=["\']refresh',s,re.I): return []
 if not date and not re.search(r"<details\b",s,re.I):
  x=re.search(r'(?:datePublished"\s*:\s*"|datetime=")(\d{4}-\d\d-\d\d)',s)
  if x:date=x[1]
  if not date:
   for meta in re.findall('<meta\\b[^>]*>',s,flags=re.I):
    if 'article:published_time' in meta and (when:=re.search(r'\d{4}-\d\d-\d\d',meta)):
     date=when[0];break
 # Inject only local resources. Leave existing scripts, CSP and source text intact.
 root='../explore/' if f.parent!=Path('.') else 'explore/'
 hook=f'<link rel="stylesheet" href="{root}links.css"><script defer src="{root}{lang}-terms.js"></script><script defer src="{root}links.js"></script>'
 if hook not in s:
  present=[f'{root}{lang}-terms.js' in s, f'{root}links.css' in s, f'{root}links.js' in s]
  if not any(present):
   s=re.sub('</head>',hook+'</head>',s,count=1,flags=re.I)
  elif not all(present):
   raise ValueError(f'{f}: partial or wrong-language Explore imports')
 if re.search(r'<details\b',s,re.I):
  records=native(s,f,lang,date)
  if records:
   save_source(f,s,records)
   return records
 matches=list(title.finditer(s))
 if any('art-title' in m[2] or 'article-title' in m[2] for m in matches):matches=[m for m in matches if 'section-title' not in m[2]]
 items=[];changes=[];seen=set()
 existing=collections.Counter(re.findall(r'\bid="([^"]+)"',s))
 for j,m in enumerate(matches):
  end=matches[j+1].start() if j+1<len(matches) else len(s)
  b=body.search(s,m.end(),end)
  if not b:
   # A historical template repeats the same title in a single button.
   if j+1<len(matches) and clean(m[3])==clean(matches[j+1][3]):continue
   raise ValueError(f'{f}: heading without a body at position {j+1}')
  depth=1
  for z in tags.finditer(s,b.end(),end):
   depth+=-1 if z[0].startswith('</') else 1
   if not depth:end=z.start();break
  label=clean(m[3]);txt=clean(s[b.end():end])
  if not label or not txt:raise ValueError(f'{f}: empty article at {j+1}')
  chunk=s[max(0,m.start()-650):m.start()]
  orig=re.search(r'<article\b[^>]*\bid="([\w-]+)"[^>]*>(?:(?!</article>).)*$',chunk,re.S)
  own=re.search(r'\bid="([\w-]+)"',m[2])
  anchor=own[1] if own else orig[1] if orig and existing[orig[1]]==1 else ''
  if not anchor or anchor in seen:
   anchor=f'dpa-story-{j+1}'
   while anchor in existing or anchor in seen:anchor+='x'
   if not own:changes.append((m.start(2),f' id="{anchor}"'))
   else:raise ValueError(f'{f}: duplicate heading id')
  seen.add(anchor)
  items.append((date,f.stem+'#'+anchor,label,txt))
 for i,insert in reversed(changes):s=s[:i]+insert+s[i:]
 if items:
  save_source(f,s,items)
 return items

IGNORE_MARKS = re.compile('[\u0640\u064b-\u065f\u0670\u200b-\u200f\ufeff]')
def mark_ranges():
    # A few hundred ranges keep lookup inexpensive for text in non-Latin scripts.
    ranges=[]
    for cp in range(sys.maxunicode+1):
        if unicodedata.category(chr(cp))[0]!='M':continue
        if ranges and ranges[-1][1]+1==cp:ranges[-1][1]=cp
        else:ranges.append([cp,cp])
    return ''.join(chr(a) if a==b else chr(a)+'-'+chr(b) for a,b in ranges)
WORDS = re.compile(r'[^\W_]+(?:(?=[^\x00-\x7f])['+mark_ranges()+r']+[^\W_]*)*')
def fold(s):
    return IGNORE_MARKS.sub('',unicodedata.normalize('NFC',s).lower().replace('ё','е'))
def tokens(s):
    return WORDS.findall(fold(s))
def key(s):
    return ' '.join(tokens(s))
def bucket(s):
    v=0
    for ch in s[:3]:
        v=(v*31+ord(ch))%BUCKETS
    return 'w%02d'%v

# Avoid ambiguous company names, case-sensitive acronyms and common homonyms.
CONTEXT = {
    'arm': 'chip chips cpu intel nvidia qualcomm semiconductor semiconductors holdings processor processors tsmc licensing chipmaker softbank architecture чипы чипов процессор процессоров чипів процесор arquitectura procesadores halbleiter prozessoren الرقائق معالجات أشباه चिप प्रोसेसर',
    'visa':'mastercard debit credit payments cards payment interchange платежей платежи платежів карт карты картки pago pagos tarjetas zahlungen karten مدفوعات الدفع بطاقات भुगतान कार्ड',
    'ice':'immigration deportation deportations immigrants dhs customs cbp migrant migrants enforcement raids иммиграционной мигрантов депортации мігрантів депортації inmigración migrantes abschiebungen einwanderungsbehörde الهجرة المهاجرين आव्रजन प्रवासियों',
    'who':'health pandemic vaccines disease outbreak vaccine covid healthcare здравоохранения здоровья охорони salud santé gesundheit الصحة स्वास्थ्य',
    'meta':'platforms facebook instagram whatsapp zuckerberg social advertising tech ai google amazon openai nvidia microsoft facebook акции компания технологических ші ии соцсетей соцмереж tecnología tecnológica inteligencia künstliche technologie شركات شركة الذكاء एआई कंपनी',
    'apple':'iphone ipad macbook ios cook tech technology google microsoft amazon nvidia app apps shares stock earnings ai smartphones компании смартфонов компанії acciones tecnológicos aktien technologie شركة آيفون कंपनी फोन',
    'bp':'oil gas energy shell petroleum chevron exxonmobil нефтяной petróleo erdöl النفط तेल',
    'brent':'oil crude barrel barrels wti petroleum нефти нафти баррель барель crudo petróleo ölpreis rohöl النفط तेल',
}
def catalog(lang):
    forms={};labels={};groups={};kinds={};byhead=collections.defaultdict(list)
    for n,r in table('catalog.txt'):
        check(len(r) in (3,9),f'catalog.txt:{n} expected 3 or 9 cells')
        ident,tag,english=r[:3]
        check(re.fullmatch('[a-z0-9][a-z0-9-]*',ident) and ident not in labels and ident not in ('constructor','prototype'),f'catalog.txt:{n} bad id {ident}')
        check(re.fullmatch('(person|co|tech|topic|org|geo):[0-5-]',tag),f'catalog.txt:{n} bad kind')
        loc=(r[2+LANG.index(lang)] if len(r)==9 else '') or english
        labels[ident]=loc.split('~')[0]; groups[ident]=int(tag[-1]) if tag[-1]!='-' else None
        kinds[ident]=tag.split(':')[0]
        for spelling in (loc+'~'+english).split('~'):
            k=key(spelling)
            check(k and (k not in forms or forms[k][0]==ident),f'catalog.txt:{n} conflicting alias {lang} {spelling} {forms.get(k)}')
            if k in forms: continue
            case=1 if spelling.isupper() else 2 if (ident in ('fed','arm','visa','meta','apple','turkey','musk','trump','maduro','intel','amazon','alphabet','eni','brent','bayer','uber','modi','boe','boj') and spelling.isascii() and ' ' not in k) else 0
            # Do not treat native-script names without case as uppercase Latin text.
            forms[k]=[ident,case]
            units=k.split()
            byhead[units[0]].append((units,ident,case))
    for choices in byhead.values():
        choices.sort(key=lambda e:-len(e[0]))
    return labels,groups,kinds,forms,byhead

def read_categories():
    exact={}; stems=collections.defaultdict(list)
    for n,(group,words) in table('categories.txt'):
        check(group in list('012345'),f'bad category {n}')
        for form in words.split():
            w=fold(form.rstrip('*'))
            if form.endswith('*'):
                check(len(w)>=4, f'categories.txt:{n} prefix too short: {w}')
                stems[w[:4]].append((w,int(group)))
            else:exact[w]=int(group)
    return exact,stems
EXACT,STEMS=read_categories()
def classify(w):
    if w in EXACT:return EXACT[w]
    for stem,cat in STEMS.get(w[:4],()):
        if w.startswith(stem):return cat

def rules(labels,lang):
    titles={};events=[];need=collections.defaultdict(list)
    for n,r in table('events.txt'):
        check(len(r)==9 and all(r),f'events.txt:{n} invalid fields')
        name=r[0]
        check(re.fullmatch('[a-z0-9-]+',name) and name not in titles,f'events.txt:{n} bad ID')
        titles[name]=r[1+LANG.index(lang)]
        for choice in r[-1].split(','):
            product=[]
            for clause in choice.split('&'):
                options=set()
                for val in clause.split('/'):
                    if val.startswith('$'):
                        check(val[1:] in labels,f'events.txt:{n} unknown id {val}')
                        options.add(val)
                    else:
                        words=tokens(val);check(words,f'events.txt:{n} empty trigger')
                        k=' '.join(words);options.add(k)
                        if words not in need[words[0]]:need[words[0]].append(words)
                product.append(options)
            events.append((name,product))
    return titles,events,need

def detect(events,pos):
    hits=[]
    available=pos.keys()
    for name,clauses in events:
        if name in hits or not all(c&available for c in clauses):continue
        # Require a common window, not two unrelated mentions anywhere in an article.
        spots=[sorted(i for k in c&available for i in pos[k]) for c in clauses]
        if len(spots)==1 or any(all(any(start<=v<=start+32 for v in arr) for arr in spots) for places in spots for start in places):
            hits.append(name)
    return hits

def term_positions(raw,ws,byhead,need):
    pos=collections.defaultdict(list);tokenset=set(ws)
    for i,x in enumerate(ws):
        if x in byhead:
            for form,k,case in byhead[x]:
                if len(form)>1 and ws[i:i+len(form)]!=form:continue
                if case==1 and not ''.join(raw[i:i+len(form)]).isupper():continue
                if case==2 and not raw[i][0].isupper():continue
                if k=='gaza' and x=='в' and form[-1]=='газе' and not raw[i+1][0].isupper():continue
                if len(form)==1 and k in CONTEXT and x.isascii() and not tokenset.intersection(CONTEXT[k].split()):continue
                if k=='trump' and ws[i+len(form):i+len(form)+1] in (['jr'],['junior']):continue
                if k=='turkey' and {'thanksgiving','roast','poultry'} & tokenset:continue
                pos['$'+k].append(i)
                break
        if x in need:
            for form in need[x]:
                if len(form)==1 or ws[i:i+len(form)]==form:pos[' '.join(form)].append(i)
    return pos

def tok(s):
    raw=WORDS.findall(IGNORE_MARKS.sub('',unicodedata.normalize('NFC',s)))
    return raw,[w.lower().replace('ё','е') for w in raw]
def analyze(h,t,cat,rule):
    label,groups,kinds,forms,byhead=cat
    titles,events,need=rule
    head,hw=tok(h);body,bw=tok(t)
    raw=head+['']+body;ws=hw+['']+bw
    at=len(hw)
    pos=term_positions(raw,ws,byhead,need)
    ev=detect(events,pos)
    scores=[0]*6
    weights=collections.Counter()
    head_set=set(hw);allwords=collections.Counter(ws)
    river_context=any(w in allwords for w in ('river','riverbank','rivers','dnipro','dnieper','bankside'))
    for w,n in allwords.items():
        if w in ('bank','banks') and river_context and 'banking' not in allwords:continue
        idx=classify(w)
        if idx is not None and not (w in ('ai','ia','ki','ии','ші') and '$ai' not in pos):
            scores[idx]+=min(n,3)+(5 if w in head_set else 0)
    for marker,spots in pos.items():
        if not marker.startswith('$'):continue
        k=marker[1:];idx=groups[k];kind=kinds[k]
        weights[k]=min(len(spots),5)+(7 if spots[0]<at else 2 if spots[0]<at+45 else 0)+(0 if kind=='geo' else 2)
        if idx is not None:
            scores[idx]+=min(len(spots),3)+(8 if spots[0]<at and kind=='topic' else 5 if spots[0]<at else 1 if kind!='person' else 0)
    # Distinctive concepts in the title matter more than generic body vocabulary.
    for k in ('ipo','creditrisk','elnino','settlement','oil','population','milindustry','classification','shadowbank','food','labor','lngterminal'):
        if k in weights and pos['$'+k][0]<at:scores[groups[k]]+=5
    category=max(range(6),key=scores.__getitem__) if max(scores)>0 else 6
    ids=sorted(weights,key=lambda k:-weights[k])
    # Exact, complete word postings include text past the excerpt and the keyword cutoff.
    search={x for x in allwords if 2<=len(x)<=72}
    # Compact document features for IDF recommendations. Never turn hashes into labels.
    relevant=[w for w in allwords if len(w)>=4 and not w.isdigit() and (w in head_set or allwords[w]>=2)]
    relevant.sort(key=lambda w:-(min(allwords[w],6)+(6 if w in head_set else 0)))
    hints=[zlib.crc32(w.encode()) for w in relevant[:16]]
    return category,ev,ids,hints,search
def excerpt(t):
    if len(t)<=325:return t
    s=t[:325];last=max(s.rfind(x) for x in ('. ','? ','! ','。','। '))
    return s[:last+1] if last>145 else s.rsplit(' ',1)[0].rstrip(',:;')+'…'


def as_csv(path,columns,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    def safe(x):
        s=str(x)
        return "'"+s if s.lstrip().startswith(('=','+','-','@')) else s
    with path.open('w',encoding='utf-8-sig',newline='') as fd:
        out=csv.writer(fd);out.writerow(columns)
        for row in rows:out.writerow([safe(x) for x in row])

SKIP_WORDS=set('the and for from into with how that after who over why this these could will new has his its our are not was can more but than most under they when their about amid some first year что как для или уже против под над при его этот после через может фоне почему это від для після щодо але про або чому між так новий буде los las una del por con que para tras bajo entre como sus más der das die den von und des bei ein eine mit dem sich für über zur nach aus ist wird als auf zum vor im aus sind diese einem oder ihre gegen auf auf auch على إلى الذي التي بعد حول بين منذ هذا عبر كيف عن من التي في مع إلى दिए लिए द्वारा किया रूप हैं रहे साथ रही रहा लेकर गया बीच बाद लिए खिलाफ करने क्या'.split())
SKIP_PHRASES=('narrative vector','factual core','rhetorical devices','actionable verdict','editorial framing','executive summary','hidden assumptions','bottom line','corporate interests','системные умолчания','корпоративные интересы','المصالح السياسية','الملخص التنفيذي')
class Review:
    """Candidates, evidence and statistics are local only. Never import them automatically."""
    def __init__(self,folder,lang,cat):
        self.out=folder/lang;self.cat=cat
        self.candidates=collections.defaultdict(set)
        self.sample={};self.mentions=collections.defaultdict(list)
        self.co=collections.Counter();self.ev=collections.defaultdict(list)
        self.duplicates=collections.defaultdict(list)
    def add(self,row,text):
        import itertools
        date,path,h,preview,category,events,ids,hints=row
        for k in ids:self.mentions[k].append(path)
        for k in events:self.ev[k].append(path)
        self.co.update(itertools.combinations(sorted(set(ids[:12])),2))
        self.duplicates[digest((h+'\n'+text).encode())].append(path)
        # New headline phrases in all scripts. Body candidates require distinctive capitalization.
        head=tokens(h)
        seen=set()
        for n in (1,2,3):
            for i in range(len(head)-n+1):
                parts=head[i:i+n]
                if min(map(len,parts))>=3 and not any(x.isdigit() for x in parts):
                    seen.add(' '.join(parts))
        for name in re.findall(r'(?<!\w)(?:[A-ZА-ЯЇЄІ][\w-]+(?: [A-ZА-ЯЇЄІ][\w-]+){1,2}|[A-ZА-ЯЇЄІ]{3,9}|[A-Za-z]+\d*[A-Z][a-z]+)(?!\w)',text):
            seen.add(key(name))
        for candidate in seen:
            if candidate not in self.cat[3] and len(candidate)>=3 and not SKIP_WORDS.intersection(candidate.split()) and not any(s in candidate for s in SKIP_PHRASES):
                self.candidates[candidate].add(path.split('#')[0]);self.sample.setdefault(candidate,path)
    def export(self,titles):
        labels,groups,kinds,forms,_=self.cat
        as_csv(self.out/'candidates.csv',['candidate','issues','example'],
            ((x,len(v),self.sample[x]) for x,v in sorted(self.candidates.items(),key=lambda p:(-len(p[1]),p[0])) if len(v)>=3))
        as_csv(self.out/'terms.csv',['id','label','kind','articles','issues','example'],
            ((k,labels[k],kinds[k],len(self.mentions[k]),len({p.split('#')[0] for p in self.mentions[k]}),next(iter(self.mentions[k]),'')) for k in labels))
        as_csv(self.out/'events.csv',['event','label','articles','examples'],
            ((k,titles[k],len(self.ev[k]),' '.join(self.ev[k][:5])) for k in titles))
        as_csv(self.out/'pairs.csv',['term_1','term_2','joint_articles','example'],
            ((a,b,n,next(p for p in self.mentions[a] if p in self.mentions[b])) for (a,b),n in self.co.most_common() if n>=3))
        as_csv(self.out/'duplicates.csv',['identical_title_and_text','paths'],
            ((len(v),' '.join(v)) for v in self.duplicates.values() if len(v)>1))

def html_page(lang,local,latest,ver):
    def url(path):
        stem,frag=path.split('#',1)
        return html.escape(quote(stem,safe='')+'.html#'+quote(frag,safe=''))
    nav=''.join(f'<a class="lang-link'+(' active" aria-current="page"' if k==lang else '"')+
        f' data-lang="{k}" href="../{k}/archive.html" hreflang="{("uk" if k=="ua" else k)}">{k.upper()}</a>'
        for k in ('ua','en','es','ar','ru','de','hi') if Path(k).is_dir())
    fallback='\n'.join(f'<p><a href="{url(r[1])}">{html.escape(r[2])}</a> · {r[0]}</p>' for r in latest[:25])
    fields=dict(LANG='uk' if lang=='ua' else lang,CODE=lang,DIR='rtl' if lang=='ar' else 'ltr',
                PATH='../' if lang=='en' else './',HOME=html.escape(local[1]),NAME=html.escape(local[0]),
                NAV=nav,FALLBACK=fallback,VERSION=ver)
    alternates=[('uk' if k=='ua' else k,k) for k in LANG if Path(k).is_dir()]
    if Path('en').is_dir():alternates.append(('x-default','en'))
    fields['ALT']='\n'.join(f'<link rel="alternate" hreflang="{code}" href="https://deeppressanalysis.com/{k}/archive">' for code,k in alternates)
    return re.sub('%%([A-Z]+)%%',lambda m:fields[m[1]],get(D/'template.txt'))

def analyse_page(f,lang):
    s=get(f)
    if not s.strip():return [],'empty'
    if re.search(r'<meta\b[^>]*http-equiv\s*=\s*["\']?refresh',s,re.I):return [],'redirect'
    date=None
    if re.fullmatch(r'\d{5,6}',f.stem):
        try:date=datetime.datetime.strptime(f.stem.zfill(6),'%d%m%y').date().isoformat()
        except ValueError:pass
    rows=pages(f,lang,date)
    if not rows:
        if 'quote-card' in s and 'quotes-section-title' in s:return [],'quotes'
        if date or re.search(r"""class=["'][^"']*\b(?:article-item|art-title|article-card|article-title|body-inner)\b""",s):
            raise ValueError(f'{f}: unrecognized publication, refusing silent omission')
        warnings.append(str(f));return [],'other'
    check(rows[0][0],f'{f}: missing publication date')
    datetime.date.fromisoformat(rows[0][0])
    return rows,'issue'

def file_hash(f):
    return digest(PENDING[f] if f in PENDING else f.read_bytes())
def load_cache(lang,version):
    folder=DATA/lang
    try:
        saved=json.loads(get(folder/'stamp.json'))
        if saved['version']!=version:return None
        outputs=saved['outputs']
        needed={'routes',*(f'w{i:02d}' for i in range(BUCKETS))}
        if not needed.issubset(outputs):return None
        for k,sha in outputs.items():
            if not re.fullmatch('routes|w[0-9]{2}|m[0-9]{6}',k) or file_hash(folder/(k+'.js'))!=sha:return None
        for f in (D/(lang+'-index.js'),D/(lang+'-terms.js'),Path(lang)/'archive.html'):
            if file_hash(f)!=saved['main'][f.as_posix()]:return None
        return saved
    except (OSError,KeyError,TypeError,ValueError):return None

def prior(lang,k):
    s=get(DATA/lang/(k+'.js'))
    # Data is JSON. Never execute JavaScript to read a cache.
    check(s.startswith('window.DPAReceive(') and s.endswith(');'),f'{lang}: malformed shard {k}')
    scope,name,v,content=json.loads('['+s[s.index('(')+1:-2]+']')
    check((scope,name)==(lang,k),f'{lang}: unexpected shard {k}')
    return content

def public_part(lang,k,obj,out,versions):
    # One posting list per line: append-only publications yield small Git deltas.
    data='[\n'+',\n'.join(dump(x) for x in obj)+'\n]' if k.startswith('w') or k=='routes' else dump(obj)
    v=digest(data.encode())[:16]
    script=f'window.DPAReceive("{lang}","{k}","{v}",{data});\n'.rstrip()
    stage(DATA/lang/(k+'.js'),script)
    out[k]=digest(script.encode());versions[k]=v

def build(lang,local,version,args):
    cat=catalog(lang);rule=rules(cat[0],lang)
    labels,groups,kinds,forms,_=cat
    titles=rule[0]
    folder=Path(lang);pack=DATA/lang
    if (folder/'index.html').exists():pages(folder/'index.html',lang,None)
    files=[f for f in sorted(folder.glob('*.html')) if f.stem not in ('archive','index')]
    check(files,f'{lang}: no publications')
    hashes={f.name:file_hash(f) for f in files}
    cache=None if args.full or args.review else load_cache(lang,version)
    if cache and cache['sources']==hashes:
        print(lang,'verified unchanged',cache['count'],flush=True);return
    review=Review(args.review,lang,cat) if args.review else None
    # Even with a changed dictionary or --full, never silently lose a previously indexed issue.
    try:
        old_meta=json.loads(get(pack/'stamp.json'))
        previous=set(old_meta['sources'])-set(old_meta['skips'])
    except (OSError,KeyError,TypeError,ValueError):
        previous=set()
    keep=set();skipped={};rows=[];search={};remap={}
    if cache:
        keep={f[:-5] for f,h in hashes.items() if cache['sources'].get(f)==h}
        skipped={f:why for f,why in cache['skips'].items() if f[:-5] in keep}
        month=None
        for i,(date,path,category,ev,ids,hints) in enumerate(prior(lang,'routes')):
            if path.split('#')[0] not in keep:continue
            key_month='m'+date[:7].replace('-','')
            if month!=key_month:
                month=key_month;parts=prior(lang,month)
            start,items=parts
            h,summary=items[i-start]
            rows.append([date,path,h,summary,category,ev,ids,hints]);remap[i]=path
    for f in files:
        if f.stem in keep:continue
        extracted,state=analyse_page(f,lang)
        if not extracted:
            if f.name in previous and state in ('empty','other'):
                raise ValueError(f'{f}: previously indexed issue was emptied')
            if state=='empty' and cache and f.name not in cache['sources']:
                print('::warning::New empty file, not indexed:',f,flush=True)
            skipped[f.name]=state;continue
        check(not any(c in f.stem for c in '?#\\%') and not f.stem.startswith('.'),f'{f}: bad URL name')
        for date,path,h,t in extracted:
            category,ev,ids,hints,wordset=analyze(h,t,cat,rule)
            row=[date,path,h,excerpt(t),category,ev,ids,hints]
            search[path]=wordset;rows.append(row)
            if review:review.add(row,t)
    # Match the original date order with the original document order within each day.
    # Route index zero is oldest. Appending a new issue leaves previous posting IDs unchanged.
    rows.sort(key=lambda r:(r[0],r[1].split('#',1)[0]))
    # For ties, a cached source already has reverse order. Restore the source-order blocks.
    ordered=[]
    for stem,block in groupby(rows,lambda r:r[1].split('#',1)[0]):
        chunk=list(block)
        if stem in keep:chunk.reverse()
        ordered.extend(chunk)
    ordered.sort(key=lambda r:r[0],reverse=True)
    rows=ordered[::-1]
    idx={r[1]:i for i,r in enumerate(rows)}
    check(len(rows)>0 and len(idx)==len(rows),f'{lang}: empty archive or duplicate path')
    freq=collections.Counter(k for r in rows for k in r[6])
    ec=collections.Counter(k for r in rows for k in r[5])
    active={k:label for k,label in labels.items() if freq[k]>=2}
    # Singleton terms remain searchable and are not promoted to dead-end topic links.
    aliases={k:v for k,v in sorted(forms.items()) if v[0] in active}
    vocab=[lang,local[0],active,aliases,{k:kinds[k] for k in active},
           {k:v.split() for k,v in CONTEXT.items() if k in active}]
    terms='window.DPATerms='+dump(vocab)+';\n'+get(D/'match.js')
    tf=D/(lang+'-terms.js');stage(tf,terms)
    out={};versions={}
    routes=[r[:2]+r[4:] for r in rows]
    public_part(lang,'routes',routes,out,versions)
    offset=0
    for m,it in groupby(rows,lambda r:'m'+r[0][:7].replace('-','')):
        items=[r[2:4] for r in it]
        public_part(lang,m,[offset,items],out,versions);offset+=len(items)
    # Split all words by prefix. Only a bucket for each query word is downloaded.
    buckets=collections.defaultdict(dict)
    for path,words in search.items():
        for word in words:buckets[bucket(word)].setdefault(word,[]).append(idx[path])
    if cache:remap={i:idx[p] for i,p in remap.items()}
    for n in range(BUCKETS):
        k='w%02d'%n;post=buckets.pop(k,{})
        if cache:
            for word,values in prior(lang,k):
                kept=[remap[i] for i in values if i in remap]
                if kept:post.setdefault(word,[]).extend(kept)
        public_part(lang,k,[[w,sorted(v)] for w,v in sorted(post.items())],out,versions)
    for gone in pack.glob('m??????.js'):
        if gone.stem not in out and re.fullmatch(r'm\d{6}',gone.stem):PENDING[gone]=None
    front=rows[-25:][::-1]
    info={'count':len(rows),'versions':versions,'events':dict(sorted(ec.items())),
          'buckets':BUCKETS,'locale':lang,'schema':4}
    jf=D/(lang+'-index.js')
    stage(jf,'window.DPAIndex='+dump([local,titles,front,info])+';')
    hf=folder/'archive.html'
    stage(hf,html_page(lang,local,front,digest((version+file_hash(tf)+file_hash(jf)).encode())[:16]))
    current={f.name:file_hash(f) for f in files}
    meta={'version':version,'sources':current,'skips':dict(sorted(skipped.items())),'count':len(rows),
          'outputs':out,'main':{f.as_posix():file_hash(f) for f in (tf,jf,hf)}}
    stage(pack/'stamp.json',json.dumps(meta,ensure_ascii=False,indent=1,sort_keys=True)+'\n')
    if review:
        review.export(titles)
        as_csv(review.out/'skipped.csv',['file','reason'],sorted(skipped.items()))
    print(lang,len(rows),'stories,',len(active),'active concepts,',len(ec),'events,',len(search),'analyzed, skips',dict(collections.Counter(skipped.values())),flush=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--full',action='store_true',help='Ignore saved hashes and rebuild every language')
    p.add_argument('--review',type=Path,metavar='OUT',help='Cold build and offline editorial CSV reports')
    args=p.parse_args()
    labs={r[0]:r[1:] for _,r in table('labels.txt')}
    check(tuple(labs)==LANG and all(len(x)==32 for x in labs.values()),'labels.txt: language order or column count')
    present=[l for l in LANG if Path(l).is_dir()]
    check(present and all(not (D/(l+'-index.js')).exists() or l in present for l in LANG),'language folder missing')
    if args.review:
        args.review=args.review.resolve()
        check(not args.review.is_relative_to(ROOT),'Choose a review folder outside the website')
    sources=['build.py','catalog.txt','categories.txt','events.txt','labels.txt','template.txt','match.js','archive.js']
    version=digest((' '.join(present)+' '.join(file_hash(D/x) for x in sources)).encode())
    if Path('index.html').is_file():pages(Path('index.html'),'en',None)
    for lang in present:build(lang,labs[lang],version,args)
    for f in warnings:print('::warning::Skipped unrecognized page',f)
    # No public file changed until every language has passed validation.
    for path,data in PENDING.items():
        if data is None:
            path.unlink(missing_ok=True)
        else:
            path.parent.mkdir(parents=True,exist_ok=True)
            temp=path.with_name('.'+path.name+'.dpa-tmp')
            temp.write_bytes(data);temp.replace(path)
    print('Changed files:',len(PENDING))
if __name__=='__main__':main()
