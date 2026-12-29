"""Public HTTPS JSON-LD import. No cookies, private addresses, images or JS execution."""
import http.client
import html
from html.parser import HTMLParser
import ipaddress
import json
import re
import socket
import ssl
import time
from fractions import Fraction
from urllib.parse import urlsplit, urljoin, quote

MAX_BYTES=2_000_000

class RecipeHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.active=False
        self.scripts=[]
        self.buf=[]
    def handle_starttag(self,tag,attrs):
        if tag=="script" and dict(attrs).get("type","").lower()=="application/ld+json":
            self.active=True
            self.buf=[]
    def handle_data(self,data):
        if self.active:
            self.buf.append(data)
    def handle_endtag(self,tag):
        if tag=="script" and self.active:
            self.scripts.append("".join(self.buf))
            self.active=False

class Plain(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts=[]
    def handle_data(self,data):
        self.parts.append(data)
    def handle_starttag(self,tag,attrs):
        if tag in ("p","br","li","div"):
            self.parts.append("\n")
def plain(value):
    p=Plain();p.feed(str(value or ""));return html.unescape("".join(p.parts)).strip()

def public_address(host):
    addresses=socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)
    if not addresses:
        raise ValueError("Host nicht erreichbar.")
    for _,_,_,_,addr in addresses:
        ip=ipaddress.ip_address(addr[0])
        if not ip.is_global or ip.is_multicast or ip.is_reserved or ip.is_loopback or ip.is_link_local:
            raise ValueError("Nur öffentliche HTTPS-Rezeptseiten sind zulässig.")
    return addresses[0][4][0]

class PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self,host,ip):
        super().__init__(host,443,timeout=8,context=ssl.create_default_context())
        self.ip=ip
    def connect(self):
        raw=socket.create_connection((self.ip,443),self.timeout)
        try:
            self.sock=self._context.wrap_socket(raw,server_hostname=self.host)
        except BaseException:
            raw.close()
            raise

def fetch_html(url):
    deadline=time.monotonic()+25
    for _ in range(4):
        if time.monotonic()>deadline: raise ValueError("Zeitlimit für Rezeptimport erreicht.")
        if not isinstance(url,str) or len(url)>2000 or any(ord(c)<32 for c in url):
            raise ValueError("Ungültige Rezept-URL.")
        p=urlsplit(url)
        if p.scheme!="https" or not p.hostname or p.username or p.password or p.port not in (None,443):
            raise ValueError("Nur öffentliche HTTPS-URLs ohne Zugangsdaten sind möglich.")
        host=p.hostname.encode("idna").decode("ascii")
        ip=public_address(host)
        conn=PinnedHTTPS(host,ip)
        try:
            path=quote(p.path or "/",safe="/%:@!$&'()*+,;=-._~")
            if p.query:
                path+="?"+quote(p.query,safe="/?%:@!$&'()*+,;=-._~")
            conn.request("GET",path,headers={"User-Agent":"Essensplanung/0.9 (Recipe import)","Accept":"text/html, application/xhtml+xml","Accept-Encoding":"identity","Connection":"close"})
            resp=conn.getresponse()
            if resp.status in (301,302,303,307,308):
                location=resp.getheader("Location")
                if not location: raise ValueError("Weiterleitung ohne Ziel.")
                url=urljoin(url,location)
                continue
            if resp.status!=200 or "html" not in resp.getheader("Content-Type","").lower():
                raise ValueError("Keine lesbare Rezeptseite (HTTP "+str(resp.status)+").")
            if resp.getheader("Content-Encoding","identity").lower() not in ("","identity"):
                raise ValueError("Komprimierte Seite wird nicht unterstützt.")
            chunks=[]
            size=0
            while True:
                if time.monotonic()>deadline:
                    raise ValueError("Zeitlimit für Rezeptimport erreicht.")
                part=resp.read1(min(65536,MAX_BYTES+1-size))
                if not part:break
                chunks.append(part);size+=len(part)
                if size>MAX_BYTES:
                    raise ValueError("Rezeptseite ist zu groß.")
            return b"".join(chunks).decode("utf-8",errors="replace"),url
        finally:
            conn.close()
    raise ValueError("Zu viele Weiterleitungen.")

def find_recipe(node):
    if isinstance(node,dict):
        t=node.get("@type",[])
        types=t if isinstance(t,list) else [t]
        if any(isinstance(v,str) and v.rsplit("/",1)[-1]=="Recipe" for v in types):
            return node
        for key in ("@graph","mainEntity","itemListElement","item"):
            if key in node:
                r=find_recipe(node[key])
                if r:return r
    elif isinstance(node,list):
        for item in node:
            r=find_recipe(item)
            if r:return r
    return None

def minutes(value):
    if not isinstance(value,str):return None
    m=re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?",value)
    if not m:return None
    d,h,mi,se=[int(x or 0) for x in m.groups()]
    return min(d*1440+h*60+mi+bool(se),10080)

FRACTIONS={"½":"1/2","¼":"1/4","¾":"3/4","⅓":"1/3","⅔":"2/3","⅛":"1/8"}
def ingredient(value):
    raw=plain(value)
    for k,v in FRACTIONS.items(): raw=raw.replace(k," "+v)
    raw=" ".join(raw.split())
    m=re.match(r"^(\d+\s+\d+/\d+|\d+/\d+|\d+(?:[.,]\d+)?)\s*(.*)$",raw)
    if not m or re.match(r"^[-–]",m.group(2)):
        return {"name":raw[:120],"amount":None,"unit":""}
    try:
        qty=sum(float(Fraction(part.replace(",","."))) for part in m.group(1).split())
        if not 0<qty<=100000: raise ValueError()
    except (ValueError,ZeroDivisionError):
        return {"name":raw[:120],"amount":None,"unit":""}
    rest=m.group(2).strip()
    um=re.match(r"^(kg|g|mg|ml|cl|dl|l|EL|TL|Stk\.?|Stück|Prise[n]?|Packung(?:en)?|cups?|tbsp|tsp|oz|lb)\b\.?\s+(.*)$",rest,re.I)
    unit,name=(um.group(1),um.group(2)) if um else ("",rest)
    return {"name":(name or raw)[:120],"amount":qty,"unit":unit[:30]}

def steps(value):
    if isinstance(value,str):return [plain(value)]
    if isinstance(value,list):
        out=[]
        for item in value:out.extend(steps(item))
        return out
    if isinstance(value,dict):
        if value.get("itemListElement"):return steps(value["itemListElement"])
        return [plain(value.get("text") or value.get("name"))]
    return []

def parse_recipe(document,url=""):
    parser=RecipeHTML();parser.feed(document)
    recipe=None
    for script in parser.scripts:
        try: recipe=find_recipe(json.loads(script))
        except (ValueError,RecursionError): continue
        if recipe: break
    if not recipe or not recipe.get("name"):
        raise ValueError("Keine strukturierten Rezeptdaten gefunden. JSON-Import oder manuelle Eingabe verwenden.")
    yield_raw=recipe.get("recipeYield","")
    if isinstance(yield_raw,list): yield_raw=yield_raw[0] if yield_raw else ""
    m=re.search(r"\d+",str(yield_raw))
    servings=int(m.group()) if m and 1<=int(m.group())<=20 else 2
    categories=["dinner"]
    cat=str(recipe.get("recipeCategory","")).lower()
    if "breakfast" in cat or "frühstück" in cat:categories=["breakfast"]
    elif "lunch" in cat or "mittag" in cat:categories=["lunch"]
    values=recipe.get("recipeIngredient",[])
    if not isinstance(values,list):values=[values] if values else []
    ingredients=[ingredient(v) for v in values[:100] if isinstance(v,str) and plain(v)]
    kws=recipe.get("keywords","")
    tags=kws if isinstance(kws,list) else str(kws).split(",")
    return {"name":plain(recipe["name"])[:120],"categories":categories,"servings":servings,
        "ingredients":ingredients,"instructions":"\n\n".join(x for x in steps(recipe.get("recipeInstructions",[])) if x)[:16000],
        "url":url,"calories":None,"favorite":False,"details":{"prep_minutes":minutes(recipe.get("prepTime")),
        "cook_minutes":minutes(recipe.get("cookTime")),"rest_minutes":None,"tags":[plain(x)[:60] for x in tags[:30] if plain(x)],"tools":[],"cookbooks":[]},
        "import_note":"Portionen, Mengen und Einheiten vor dem Speichern kontrollieren. kcal wurden nicht übernommen."}

def import_url(url):
    try:
        document,final_url=fetch_html(url)
        return parse_recipe(document,final_url)
    except (OSError,http.client.HTTPException,UnicodeError,RecursionError) as err:
        raise ValueError("Rezeptseite konnte nicht geladen werden.") from err
