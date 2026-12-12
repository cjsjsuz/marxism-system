from pathlib import Path
from html.parser import HTMLParser
from urllib.request import Request, urlopen
from urllib.parse import urljoin
import concurrent.futures, hashlib, json, datetime, re

BASE=Path(__file__).resolve().parent
OUT=BASE/'材料'; OUT.mkdir(exist_ok=True)
class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.parts=[]; self.links=[]; self.anchor=None; self.skip=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ('script','style'): self.skip+=1
        if tag=='a': self.anchor=[a.get('href',''),[]]
        if tag in ('p','div','br','h1','h2','h3','h4','li','tr','hr'): self.parts.append('\n')
    def handle_endtag(self,tag):
        if tag in ('script','style'): self.skip=max(0,self.skip-1)
        if tag=='a' and self.anchor is not None:
            self.links.append({'text':''.join(self.anchor[1]).strip(),'href':self.anchor[0]}); self.anchor=None
        if tag in ('p','div','h1','h2','h3','h4','li','tr'): self.parts.append('\n')
    def handle_data(self,data):
        if self.skip: return
        self.parts.append(data)
        if self.anchor is not None:self.anchor[1].append(data)

def fetch(item):
    key,url=item
    try:
        req=Request(url,headers={'User-Agent':'Mozilla/5.0'})
        with urlopen(req,timeout=30) as r:
            raw=r.read(); resolved=r.url; enc=r.headers.get_content_charset()
        if not enc:
            m=re.search(br'charset\s*=\s*["\x27]?([a-zA-Z0-9_-]+)',raw[:6000]); enc=m.group(1).decode() if m else 'utf-8'
        text=raw.decode(enc,errors='replace'); p=Page(); p.feed(text)
        content=re.sub(r'\n[ \t]*\n+','\n\n',''.join(p.parts)).strip()
        prefix=OUT/key
        for suffix,payload in [('.html',raw),('.txt',content.encode()),('.links.json',json.dumps([dict(x,url=urljoin(resolved,x['href'])) for x in p.links],ensure_ascii=False,indent=2).encode())]:
            dest=prefix.with_suffix(suffix)
            if dest.exists(): raise FileExistsError(str(dest))
            dest.write_bytes(payload)
        meta={'requested_url':url,'url':resolved,'fetched_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'encoding':enc,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'text_chars':len(content),'paper_edition':'未核；网页转写，不引纸本页码'}
        prefix.with_suffix('.meta.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
        return {'id':key,'url':resolved,'chars':len(content),'path':str(prefix.with_suffix('.txt'))}
    except Exception as e:return {'id':key,'url':url,'error':str(e)}

if __name__=='__main__':
    import sys
    pairs=[a.split('=',1) for a in sys.argv[1:]]
    for res in concurrent.futures.ThreadPoolExecutor(max_workers=3).map(fetch,pairs): print(json.dumps(res,ensure_ascii=False))
