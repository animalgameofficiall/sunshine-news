from translate import localize, translate
from urllib.parse import urlsplit,parse_qs
from reader import extract
import subprocess,re,json,html,hashlib,threading,time,os
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from concurrent.futures import ThreadPoolExecutor
from xml.etree import ElementTree
from email.utils import parsedate_to_datetime
os.chdir(Path(__file__).parent)
Path('images').mkdir(exist_ok=True)
db=Path('news.json')
rows=json.loads(db.read_text('utf8')) if db.exists() else {}
lock=threading.Lock()
busy=threading.Lock()
status=''
sources={
 'www.goodnewsnetwork.org':('Good News Network','.td-post-content'),
 'thebetterindia.com':('The Better India','.article-data'),
 'www.optimistdaily.com':('The Optimist Daily','.entry-content'),
 'happyeconews.com':('Happy Eco News','.entry-content')
}
def source(r):
 return sources[urlsplit(r['url']).netloc][0]

def localized(r,tr,short):
 result=dict(r,source=source(r),language='tr' if tr else 'en')
 if tr and not short:result=localize(result)
 if short:
  result['title']=(r.get('trTitle') or translate(r['title'])) if tr else r['title']
  if tr:result['summary']=r.get('trIntro') or r.get('trBody','')[:250]
  for k in ['body','photos','trBody','trTitle','trIntro']:result.pop(k,None)
 return result

def save():
 Path('news.tmp').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
 os.replace('news.tmp',db)
def fetch(url):
 return subprocess.check_output(['curl.exe','-fsL','--proto','=https','--max-time','15','--max-filesize','10000000',url],stderr=subprocess.DEVNULL)
def collect(pair):
 host,i=pair
 url=i.findtext('link') or ''
 if not url.startswith('https://'+host+'/') or url in rows or re.search('good-news-in-history|podcast|transcript',url):return
 try:
  title=html.unescape(i.findtext('title'))
  date=parsedate_to_datetime(i.findtext('pubDate')).date().isoformat()
  content=extract(url,fetch,sources[host][1])
  pic=content['photos'][0]['src'] if content['photos'] else ''
  return dict(id=hashlib.sha256(url.encode()).hexdigest()[:16],url=url,title=title,
   summary=content['body'].split('\n')[0],image=pic,date=date,
   category='Doğa' if host=='happyeconews.com' else 'Yaşam',state='draft',**content)
 except Exception as e:print(host,e);return

def scan():
 global status
 if not busy.acquire(False):return
 try:
  items=[];counts={}
  for host in sources:
   try:
    feed=ElementTree.fromstring(fetch('https://'+host+'/feed/')).findall('./channel/item')
    if not feed:raise ValueError()
    items.extend((host,i) for i in feed[:30])
    counts[host]=0
   except Exception:counts[host]=None
  with ThreadPoolExecutor(6) as pool:
   for r in pool.map(collect,items):
    if r:
     with lock:rows.setdefault(r['url'],r)
     counts[urlsplit(r['url']).netloc]+=1
  with lock:save()
  status=time.strftime('%d.%m.%Y %H:%M')+' · '+' · '.join(sources[h][0]+(' +'+str(n) if n!=None else ' ⚠') for h,n in counts.items())
 finally:busy.release()
def periodic():
 while True:scan();time.sleep(21600)
class Handler(BaseHTTPRequestHandler):
 def reply(self,data,mime='application/json'):
  if not isinstance(data,bytes):data=json.dumps(data).encode()
  self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
 def do_GET(self):
  tr=parse_qs(urlsplit(self.path).query).get('lang')==['tr']
  p=self.path.split('?')[0]
  if p in ['/','/editor'] or re.fullmatch('/haber/[a-f0-9]{16}',p):return self.reply(Path('index.html').read_bytes(),'text/html; charset=utf-8')
  if re.fullmatch('/images/[a-f0-9]{16}.jpg',p) and Path(p[1:]).exists():return self.reply(Path(p[1:]).read_bytes(),'image/jpeg')
  if re.fullmatch('/api/(news|editor)/[a-f0-9]{16}',p):
   with lock:
    r=next((dict(x) for x in rows.values() if x['id']==p.split('/')[-1] and (p.startswith('/api/editor/') or x['state']=='live')),None)
   if r:return self.reply(localized(r,tr,False))
   return self.send_error(404)
  if p in ['/api/news','/api/editor','/api/preview']:
   with lock:
    data=[dict(r) for r in rows.values() if p=='/api/editor' or (r['state']=='live' if p=='/api/news' else r.get('demo') and r['state']=='draft')]
   data.sort(key=lambda r:r.get('published',0),reverse=True)
   self.reply(dict(status='…' if busy.locked() else status,items=[localized(r,tr,p=='/api/editor') for r in data]))
  else:self.send_error(404)
 def do_POST(self):
  if self.headers.get('Origin') not in ['http://127.0.0.1:8765','http://localhost:8765'] or self.headers.get('Content-Type')!='application/json':return self.send_error(403)
  if self.path=='/scan':scan();return self.reply(status)
  if self.path!='/save':return self.send_error(404)
  d=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
  with lock:
   r=rows.get(d['url'])
   if not r or d['state'] not in ['live','draft','hidden'] or not all(d[k].strip() for k in ('title','body','category')):return self.send_error(400)
   if d.get('lang')=='tr':
    r.update(trTitle=d['title'],trBody=d['body'],trIntro=d['body'].split('\n')[0])
   else:
    r.update(title=d['title'],body=d['body'],summary=d['body'].split('\n')[0])
   r.update(category=d['category'],state=d['state']);r['published']=time.time();r.pop('demo',None);save()
  self.reply(True)
if __name__=='__main__':
 server=ThreadingHTTPServer(('127.0.0.1',8765),Handler)
 threading.Thread(target=periodic,daemon=True).start();server.serve_forever()
