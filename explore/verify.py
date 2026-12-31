"""Read-only CI contract tests for a built DPA archive. Python standard library."""
import collections
import json
import runpy
from pathlib import Path
b=runpy.run_path(str(Path(__file__).with_name('build.py')),run_name='dpa_verify')
D=b['D']; check=b['check']

def assignment(path,name):
    value=b['get'](path)
    prefix='window.'+name+'='
    check(value.startswith(prefix),f'{path}: wrong export')
    result,end=json.JSONDecoder().raw_decode(value,len(prefix))
    check(value[end:]==(';\n'+b['get'](D/'match.js') if name=='DPATerms' else ';'),f'{path}: wrong suffix')
    return result

def verify(lang):
    folder=D/'data'/lang
    catalog=b['catalog'](lang)
    rule=b['rules'](catalog[0],lang)
    labels,events,front,info=assignment(D/(lang+'-index.js'),'DPAIndex')
    code,heading,active,aliases,kinds,ctx=assignment(D/(lang+'-terms.js'),'DPATerms')
    check(code==lang==info['locale'] and heading==labels[0] and info['schema']==4,lang+' version mismatch')
    check(events==rule[0] and len(labels)==32,lang+' labels')
    check(set(active)==set(kinds) and all(k in active for k,mode in aliases.values()),lang+' dictionary')
    stamp=json.loads((folder/'stamp.json').read_text(encoding='utf-8'))
    present={f.name:b['file_hash'](f) for f in Path(lang).glob('*.html') if f.stem not in ('archive','index')}
    check(present==stamp['sources'],lang+' stale source files')
    check(set(stamp['main'])=={(D/(lang+'-terms.js')).as_posix(),(D/(lang+'-index.js')).as_posix(),lang+'/archive.html'},lang+' missing entry point')
    check(set(info['versions'])==set(stamp['outputs']),lang+' manifest')
    for k,v in info['versions'].items():
        path=folder/(k+'.js')
        s=path.read_bytes()
        header=f'window.DPAReceive("{lang}","{k}","{v}",'.encode()
        check(s.startswith(header) and s.endswith(b');') and b['digest'](s[len(header):-2])[:16]==v and
              b['digest'](s)==stamp['outputs'][k],f'{lang}: part mismatch {k}')
    route=b['prior'](lang,'routes')
    check(len({r[1] for r in route})==len(route)==info['count']==stamp['count']>0,lang+' paths')
    check(sorted(r[0] for r in route)==[r[0] for r in route],lang+' dates')
    pages={r[1].split('#')[0]+'.html' for r in route}
    check(pages.isdisjoint(stamp['skips']) and (pages|set(stamp['skips']))==set(present),lang+' missing publication')
    terms=collections.Counter(k for r in route for k in r[4])
    check({k for k,n in terms.items() if n>=2}==set(active),lang+' invalid tag threshold')
    check(set(terms)<=catalog[0].keys(),lang+' unrecognized term')
    counts=collections.Counter(k for r in route for k in r[3])
    check(counts==info['events'] and set(counts)<=events.keys(),lang+' event counts')
    for f,sha in stamp['main'].items():
        check(f in [(D/(lang+'-terms.js')).as_posix(),(D/(lang+'-index.js')).as_posix(),lang+'/archive.html'] and b['file_hash'](Path(f))==sha,lang+' file mismatch')
    page=Path(lang,'archive.html').read_text(encoding='utf-8')
    check('%%' not in page and 'archive.js?v=' in page and 'id="search"' in page and page.count('rel="alternate"')==8,lang+' template')
    check(all(0<=r[2]<=6 and len(r[3])==len(set(r[3])) and len(r[4])==len(set(r[4])) for r in route),lang+' category or duplicates')
    offset=0;latest=collections.deque(maxlen=25)
    for k in sorted(k for k in info['versions'] if k.startswith('m')):
        start,rows=b['prior'](lang,k)
        check(start==offset,k+' offset')
        for h,t in rows:
            r=route[offset]
            check(h.strip() and t.strip() and 'm'+r[0][:7].replace('-','')==k,k+' title or date')
            latest.append(r[:2]+[h,t]+r[2:]);offset+=1
    check(offset==len(route) and list(reversed(latest))==front,lang+' landing mismatch')
    covered=set()
    for i in range(info['buckets']):
        key=f'w{i:02d}'
        for word,ids in b['prior'](lang,key):
            check(2<=len(word)<=72 and b['bucket'](word)==key and ids and ids[0]>=0 and ids[-1]<offset and sorted(set(ids))==ids,lang+' postings')
            covered.update(ids)
    check(len(covered)==len(route),lang+' unsearchable story')
    print(lang,len(route),'cards',len(active),'concepts',len(counts),'event filters OK')
if __name__=='__main__':
    for lang in b['LANG']:verify(lang)
