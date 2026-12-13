from bs4 import BeautifulSoup
from pathlib import Path
import hashlib,re
from urllib.parse import urljoin

def extract(url,fetch,selector):
    page=BeautifulSoup(fetch(url).decode("utf8","replace"),"html.parser")
    root=page.select_one(selector)
    if not root:
        raise ValueError("Haber alanı bulunamadı")
    for node in root.select("script,style,noscript,.td-a-rec,.addtoany_share_save_container,iframe,.twitter-tweet"):
        node.decompose()
    cover=page.select_one('meta[property="og:image"]')
    if cover and selector!='.td-post-content':
        root.insert(0,page.new_tag("img",src=cover.get("content","")))
    texts=[]
    photos=[]
    seen=set()
    missing=0
    for node in root.select("p,h2,h3,h4,li,img"):
        if node.name=="img":
            src=urljoin(url,node.get("data-src") or node.get("src",""))
            if src in seen or not src.startswith(("https://www.goodnewsnetwork.org/wp-content/uploads/","https://img-cdn.publive.online/","https://www.optimistdaily.com/wp-content/uploads/","https://happyeconews.com/wp-content/uploads/")):
                continue
            seen.add(src)
            try:
                name="images/"+hashlib.sha256(src.encode()).hexdigest()[:16]+".jpg"
                if not Path(name).exists():
                    data=fetch(src)
                    if not data.startswith((b'\xff\xd8',b'RIFF',b'\x89PNG',b'GIF')) and data[4:12]!=b'ftypavif':
                        raise ValueError()
                    Path(name).write_bytes(data)
                fig=node.find_parent("figure")
                cap=fig.find("figcaption") if fig else None
                photos.append(dict(after=len(texts),src="/"+name,caption=cap.get_text(strip=True) if cap else node.get("alt","")))
            except Exception:
                missing+=1
            continue
        if node.find_parent(["li","figure"]) or node.find("img") and not node.get_text(strip=True):
            continue
        text=" ".join(node.get_text().split())
        if not text or re.match(r"^(SHARE|WATCH|CHECK OUT|MORE |RELATED|SIMILAR|LOOK |ALSO |READ MORE|SEE ALSO|CLICK |[A-Z ’‘-]{3,50}:)",text):
            continue
        if re.search(r"social media|your friends|by sharing|on facebook|share this",text,re.I) and re.match(r"^[A-Z]{3}",text):
            continue
        if node.a and node.a.get_text(strip=True)==node.get_text(strip=True) and "goodnewsnetwork.org/" in node.a.get("href",""):
            continue
        texts.append(text)
    body="\n\n".join(texts)
    if len(body)<150:
        raise ValueError("Eksik metin")
    return dict(body=body,photos=photos,missing=missing,full=True)

