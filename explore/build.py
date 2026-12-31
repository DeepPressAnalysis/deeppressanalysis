"""Build from the repository root with python3 explore/build.py. Standard library only."""
import re,json,html,datetime,collections,math,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent.parent)
D=Path('explore')
labels=dict(line.split('|',1) for line in (D/'labels.txt').read_text().splitlines())
events=[l.split('|') for l in (D/'events.txt').read_text().splitlines()]
def dump(obj):
 return json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c').replace('\u2028',r'\u2028').replace('\u2029',r'\u2029')
def clean(s):
 return ' '.join(html.unescape(re.sub('<[^>]+>',' ',s)).split()).replace(' ,',',').replace(' .','.')
def get(f):
 return f.read_bytes().decode('utf8',errors='surrogateescape')
def put(f,s):
 b=s.encode('utf8',errors='surrogateescape')
 if not f.exists() or b!=f.read_bytes():f.write_bytes(b)
title=re.compile(r'<(h[234]|span|div)\b([^>]*?class=["\'](?:article-title|art-title|section-title)["\'][^>]*)>(.*?)</\1>',re.I|re.S)
body=re.compile(r'<div\b[^>]*class=["\'](?:article-body|body-inner|article-text)["\'][^>]*>',re.I)
tags=re.compile(r'</?div\b[^>]*>',re.I)
word=re.compile(r"[\w\u0900-\u097f]+(?:[-’'][\w\u0900-\u097f]+)*")
groups=[
'bank financ inflati currenc invest bond monet debt equity stock fed yield rate dollar credit fund market ipo банк фінанс финанс ставк рынк ринк бирж борг долг інфляц инфляц crédit deuda bolsa banco inflación mercados finanz zins aktien schulden geld أسواق بنك البنوك التضخم वित्त बैंक बाजार',
'ai chip chips nvidia data-center semiconductor anthropic openai digital cyber software tech google intel arm processor spacex cloud robot microsoft ии ші чип нейро технолог интеллект інтелект цифров полупровод напівпровід штучн искусствен technologie inteligencia tecnología ki halbleiter الذكاء التكنولوجيا الرقائق प्रौद्योगिकी एआई चिप',
'war conflict sanction politic militar trump russia ukraine china nato israel defense iran tariff diplomacy missile election border геополит войн війн военн військ санкц росси росі украи украї китай китаю иран іран выбор трамп conflicto guerra sancion defensa krieg militär politik wahl russland الحرب إيران روسيا أوكرانيا युद्ध रूस चीन',
'oil gas crude brent energi energy lng power grid electricity nuclear opec нефть нефт нафт газ энерг енерг электр електр petróleo strom erdöl energie öl النفط الغاز الطاقة तेल ऊर्जा',
'trade company business corporat retail manufact export import supply freight shipping port industry merger tariff торгов компан корпор промыш промышлен бизнес экспорт експорт производ логист торгів виробниц handel unternehm industrie comercio empresa الشركات التجارة व्यापार कंपनी',
'health educat school hous labor labour public social job immigr pension wage tax medic climate welfare worker жиль образов труд налог миграц здоров соціал социал подат насел медиц здраво salud educación trabajo sozial gesundheit arbeit الصحة التعليم श्रम स्वास्थ्य']
keys={k:i for i,g in enumerate(groups) for k in g.split()}
prefix=collections.defaultdict(list)
for k,v in keys.items():
 if len(k)>=4:prefix[k[:3]].append((k,v))
def classify(w):
 if w in keys:return keys[w]
 for p,i in prefix.get(w[:3],()):
  if w.startswith(p):return i
 return 6
seeds='Anthropic|Euroclear|NVIDIA|OpenAI|Microsoft|Amazon|Google|Alphabet|Apple|Meta|TSMC|ASML|SpaceX|Tesla|BlackRock|Boeing|Airbus|Qualcomm|Intel|SoftBank|Samsung|Palantir|TikTok|Netflix|Oracle|ChatGPT|Claude|Gemini|Deutsche Bank|Goldman Sachs|JPMorgan|Morgan Stanley|Arm Holdings|Arm|AI|ИИ|ШІ|KI|IA|ECB|NATO|OPEC|BRICS|IMF|FED|ЕЦБ|ЄЦБ|НАТО|ФРС|США|Китай|Россия|Украина|Україна|ЄС|Trump|Putin|China|Russia|Ukraine|Taiwan|Iran|India|Israel|Gaza|Beijing|Washington|Moscow|London|Berlin|Paris|Иран|Израиль|Трамп|Путин|Тайвань|Франция|Германия|Panama Canal|European Commission|Federal Reserve|World Bank|European Union|artificial intelligence|data centers|interest rates|frozen assets|central banks|semiconductors|искусственный интеллект|дата-центры|قطاع غزة|إيران|الصين|الذكاء الاصطناعي|روسيا|أوكرانيا|الهند|الصين|إسرائيل|ترامب|चीन|भारत|रूस|ट्रंप|यूक्रेन|Евросоюз|Кремль|Bloomberg|Bitcoin|Bitcoin ETFs|DeepSeek|Nvidia|Anthropic'.split('|')
seed={k.lower():k for k in seeds}
stop=set('the and for but not its also nor our are your can all has day europe sи press ukraine says up now war end top key real media first major rise no us is it at on he his as be do if of to in by a an we work case focus summary report report news brief final effects most largest high low before move risk take big why who into uk government government tomorrow как это при на по во за от из до не он то если этой этот чтобы из-за в и с к также все есть об их без для или по що як це від до та але не в на за el la un una una en por de los las ein im zu in von zu dem der den die ein mit von auch sie was wir es ist am zu aus für das auf an this that these those there their will from what when where while were would after before according under despite through with how between across about some many also more could over than which into have been during against other such only most itself because they even then however although still first second third counter argument analysis evidence framing rationale coverage network effects beneficiaries outlook fact opinion overview conclusion article section sources table summary impact power global state united states press financial times guardian york journal wall deep annual source data market markets new today economic business political policy bank government international world example risk strategic national security december january february march april may june july august september october november monday tuesday wednesday thursday friday saturday sunday этот этой это как что для или при однако так более после между если только через под против когда над они его этом быть уже года году таким также можно чтобы будет может могут часть факт анализ вывод данные это все этом это про також або лише але что при тому від для цей року und der die das ist sich mit von für den des dem eine einer einen als durch auf nach aus zum zur über bei nicht dass ein auch las que los para con por del una como más desde pero entre sus esta este sobre porque إلى التي هذا على أن في من عن مع هذه خلال بين और में है का की के से कि को'.split())
def tokenize(s):
 return [x.lower().removesuffix("'s").removesuffix("’s") for x in word.findall(s) if len(x)>1 and not x.isnumeric()]
def names(t):
 for m in re.finditer(r"(?<![\w-])[A-ZА-ЯЁІЇЄÄÖÜÁÉÍÓÚ][\w-]{1,32}(?: [A-ZА-ЯЁІЇЄÄÖÜÁÉÍÓÚ][\w-]{1,28}){0,2}\b",t):
  n=m[0]
  if any(w.lower() in stop for w in n.split()):continue
  if ' ' in n or (n.isupper() and len(n)<=6) or any(c.isupper() for c in n[1:]):yield n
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
  if self.part=='div' and tag in ('p','li','td','th','br','h4'):self.b+=' '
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
  if anchor!=f'art-{n}' or not h or not b:raise ValueError(f'{f}: check id, h3.art-title and div.body-inner for art-{n}')
  records.append((date,f.stem+'#'+anchor,h,b))
 return records

def pages(f,lang,date):
 s=get(f)
 if not s.strip() or re.search(r'http-equiv=["\']refresh',s,re.I): return []
 if not date and not re.search(r"<details\b",s,re.I):
  x=re.search(r'(?:datePublished"\s*:\s*"|datetime=")(\d{4}-\d\d-\d\d)',s)
  if x:date=x[1]
 # Inject only local resources. Leave existing scripts, CSP and source text intact.
 root='../explore/' if f.parent!=Path('.') else 'explore/'
 hook=f'<link rel="stylesheet" href="{root}links.css"><script defer src="{root}{lang}-terms.js"></script><script defer src="{root}links.js"></script>'
 if hook not in s:s=re.sub('</head>',hook+'</head>',s,count=1,flags=re.I)
 if re.search(r'<details\b',s,re.I):
  records=native(s,f,lang,date)
  if records:
   put(f,s)
   return records
 matches=list(title.finditer(s))
 if any('art-title' in m[2] or 'article-title' in m[2] for m in matches):matches=[m for m in matches if 'section-title' not in m[2]]
 items=[];changes=[];seen=set()
 existing=collections.Counter(re.findall(r'\bid="([^"]+)"',s))
 for j,m in enumerate(matches):
  end=matches[j+1].start() if j+1<len(matches) else len(s)
  b=body.search(s,m.end(),end)
  if not b:continue
  depth=1
  for z in tags.finditer(s,b.end(),end):
   depth+=-1 if z[0].startswith('</') else 1
   if not depth:end=z.start();break
  label=clean(m[3]);txt=clean(s[b.end():end])
  if not label or not txt:continue
  chunk=s[max(0,m.start()-650):m.start()]
  orig=re.search(r'<article\b[^>]*\bid="([\w-]+)"[^>]*>(?:(?!</article>).)*$',chunk,re.S)
  own=re.search(r'\bid="([\w-]+)"',m[2])
  anchor=own[1] if own else orig[1] if orig and existing[orig[1]]==1 else ''
  if not anchor or anchor in seen:
   anchor=f'dpa-story-{j+1}'
   while anchor in existing or anchor in seen:anchor+='x'
   if not own:changes.append((m.start(2),f' id="{anchor}"'))
   else:continue
  seen.add(anchor)
  items.append((date,f.stem+'#'+anchor,label,txt))
 for i,insert in reversed(changes):s=s[:i]+insert+s[i:]
 if items:put(f,s)
 return items
def build(lang,idx):
 d=Path(lang);L=labels[lang].split('|');rows=[];skipped=[];n=0
 for f in sorted(d.glob('*.html')):
  if f.stem=='archive':continue
  date=None
  if re.fullmatch(r'\d{5,6}',f.stem):
   try:date=datetime.datetime.strptime(f.stem.zfill(6),'%d%m%y').date().isoformat()
   except ValueError:pass
  data=pages(f,lang,date)
  if f.stem=='index':continue
  if data and data[0][0]:rows.extend(data);n+=1
  else:skipped.append(f.name)
 rows.sort(key=lambda r:r[0],reverse=True)
 df=collections.Counter();proper=collections.Counter();tokens=[]
 for date,path,h,t in rows:
  c=collections.Counter(tokenize(t));c.update(tokenize(h)*6)
  df.update(c.keys());tokens.append(c)
  proper.update(set(names(t)))
 terms=seed.copy()
 for name,count in sorted(proper.items(),key=lambda x:(-x[1],x[0])):
  if count>=3 and len(name)>=3 and not name.isdigit() and len(terms)<680:terms.setdefault(name.lower(),name)
 branches=collections.defaultdict(list)
 for k in sorted(terms,key=len,reverse=True):branches[k[0]].append(re.escape(k[1:]))
 rx=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(k)+'(?:'+'|'.join(v)+')' for k,v in branches.items())+r')(?!\w)')
 evrx=[re.compile(r'(?<!\w)(?:'+'|'.join(map(re.escape,e[8:]))+r')'+(r'(?!\w)' if e[0] in ['ipo','gaza'] else '')) for e in events]
 counts=collections.Counter();out=[]
 for (date,path,h,t),c in zip(rows,tokens):
  scores=collections.Counter()
  for k,v in c.items():
   g=classify(k)
   if g!=6:scores[g]+=min(v,10)
  cat=scores.most_common(1)[0][0] if scores else 6
  full=(h+' '+t).lower()
  # Keep acronym meanings distinct from ordinary words.
  found=collections.Counter(rx.findall(full))
  for a in list(found):
   if (terms[a].isupper() or a in ('arm','meta','fed')) and not re.search(r'\b(?:'+re.escape(terms.get(a,a.upper()))+'|'+a.upper()+r')\b',h+' '+t):del found[a]
  if 'arm' in found and not re.search(r'chip|semiconductor|processor|nvidia|qualcomm|holdings|чип|процессор|tsmc|softbank',full):del found['arm']
  counts.update(found.keys())
  ev=[e[0] for e,r in zip(events,evrx) if r.search(full) and (e[0]!='ipo' or re.search('anthropic|spacex|openai|tech|chip|технол|ai | ии ',full))]
  preview=t[:325]
  if len(t)>325:
   last=max(preview.rfind(x) for x in ('. ','? ','! ','。','। '))
   preview=preview[:last+1] if last>145 else preview.rsplit(' ',1)[0].rstrip(',:;')+'…'
  words=sorted((k for k in c if k not in stop and len(k)>2),key=lambda k:-(1+math.log(c[k]))*math.log((len(rows)+1)/(df[k]+1)))[:38]
  out.append([date,path,h,preview,cat,ev,[k for k,v in found.most_common()],words])
 terms={k:terms[k] for k in terms if counts[k]>=2}
 for r in out:r[6]=[k for k in r[6] if k in terms]
 put(D/(lang+'-terms.js'),'window.DPATerms='+dump([lang,L[0],terms])+';')
 put(D/(lang+'-index.js'),'window.DPAIndex='+dump([L,{e[0]:e[idx+1] for e in events},out])+';')
 tmpl=(D/'template.txt').read_text()
 subs={'LANG':'uk' if lang=='ua' else lang,'CODE':lang,'DIR':'rtl' if lang=='ar' else 'ltr','NAME':L[0],'HOME':L[1],'PATH':'../' if lang=='en' else './','NAV':''.join(f'<a class="lang-link'+(' active" aria-current="page"' if k==lang else '"')+f' data-lang="{k}" href="../{k}/archive.html" hreflang="{("uk" if k=="ua" else k)}">{k.upper()}</a>' for k in ('ua','en','es','ar','ru','de','hi') if Path(k).is_dir()),'FALLBACK':'\n'.join(f'<p><a href="{r[1] if "-" in r[1].split("#")[0] else r[1].replace("#",".html#")}">{html.escape(r[2])}</a> · {r[0]}</p>' for r in out[:25])}
 for k,v in subs.items():tmpl=tmpl.replace('%%'+k+'%%',v)
 assert len(rows)>0 and '%%' not in tmpl
 put(d/'archive.html',tmpl)
 print(lang,n,len(rows),len(terms),skipped,flush=True)
if __name__=='__main__':
 pages(Path('index.html'),'en',None)
 for i,lang in enumerate(labels):
  if Path(lang).is_dir():build(lang,i)
