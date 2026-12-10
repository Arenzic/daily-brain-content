"""Publish independent public feeds. No credentials or personal data required."""
import json, pathlib, urllib.request, datetime as dt, html, sys
ROOT=pathlib.Path('public'); ROOT.mkdir(exist_ok=True)
now=dt.datetime.now(dt.timezone.utc); day=now.date().isoformat()
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':'DailyBrainContent/0.9 (educational feed)'})
    with urllib.request.urlopen(req,timeout=25) as r: return json.loads(r.read(12_000_000))
def publish(name,items):
    if not items: raise ValueError('empty feed')
    p=ROOT/(name+'.json'); tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps({'schema':1,'generated_at':now.isoformat(),'date':day,'items':items},ensure_ascii=False),encoding='utf-8'); tmp.replace(p)
def trivia():
    data=get('https://opentdb.com/api.php?amount=20&type=multiple'); assert data['response_code']==0
    items=[]
    for q in data['results']:
        a=html.unescape(q['correct_answer']); opts=list(dict.fromkeys([a]+[html.unescape(x) for x in q['incorrect_answers']]))
        if len(opts)==4: items.append({'title':html.unescape(q['question']),'correct':a,'options':opts,'source':'Open Trivia DB · CC BY-SA 4.0','url':'https://opentdb.com/'})
    return items
def edition():
    data=get(f'https://en.wikipedia.org/api/rest_v1/feed/onthisday/selected/{now.month:02}/{now.day:02}')
    return [{'title':str(x['year'])+' · On this day','summary':x['text'],'source':'Wikipedia · CC BY-SA','url':next((p.get('content_urls',{}).get('desktop',{}).get('page') for p in x.get('pages',[]) if p.get('content_urls',{}).get('desktop',{}).get('page')), 'https://en.wikipedia.org/')} for x in data['selected'][:8]]
def ti():
    data=get('https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json')
    cutoff=(now.date()-dt.timedelta(days=7)).isoformat()
    return [{'title':x['cveID']+' · '+x['vulnerabilityName'],'summary':x['shortDescription'],'action':x['requiredAction'],'added':x['dateAdded'],'source':'CISA KEV · confirmed exploitation','url':'https://www.cisa.gov/known-exploited-vulnerabilities-catalog','severity':'Known exploited (not CVSS)'} for x in sorted(data['vulnerabilities'],key=lambda x:x['dateAdded'],reverse=True)[:50] if x['dateAdded']>=cutoff] or [{'title':'No new KEV entries in the last seven days','summary':'This does not establish that no other threats exist.','source':'CISA KEV','url':'https://www.cisa.gov/known-exploited-vulnerabilities-catalog'}]
if __name__=='__main__':
    failed=[]
    for name,fn in [('trivia',trivia),('edition',edition),('ti',ti)]:
        p=ROOT/(name+'.json')
        if name!='ti' and p.exists() and json.loads(p.read_text(encoding='utf-8')).get('date')==day: continue
        try: publish(name,fn())
        except Exception as e: print(name,e,file=sys.stderr); failed.append(name)
    if failed: print('::warning::Failed feeds: '+', '.join(failed))
    if not all((ROOT/(n+'.json')).exists() for n in ('trivia','edition','ti')): sys.exit(1)
