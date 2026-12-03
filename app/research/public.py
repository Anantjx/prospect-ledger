"""One-page explicit public HTML collection, with conservative network controls.

DNS is resolved once per request and all answers must be globally routable. The
TCP connection is pinned to a validated IP, with TLS verified against the URL
host. No environment proxies, cookies, credentials, JS or automatic redirects.
"""
from __future__ import annotations
import http.client
import ipaddress
import socket
import ssl
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser
from bs4 import BeautifulSoup

MAX_BYTES = 1_000_000
USER_AGENT = 'MeridianResearch/1.0'

class ResearchError(ValueError):
    pass

def validate_url(url: str):
    if len(url)>2048: raise ResearchError('URL too long')
    try:
        parts=urlsplit(url)
        port=parts.port
    except ValueError as exc: raise ResearchError('Malformed URL') from exc
    if parts.scheme not in ('http','https') or not parts.hostname or parts.username or parts.password:
        raise ResearchError('Only public HTTP/HTTPS URLs without credentials are allowed')
    if port is not None and port != (443 if parts.scheme=='https' else 80):
        raise ResearchError('Only standard ports are allowed')
    host=parts.hostname
    if host.lower()=='localhost' or host.lower().endswith(('.localhost','.local')):
        raise ResearchError('Local hostnames are prohibited')
    try: answers=socket.getaddrinfo(host,port or (443 if parts.scheme=='https' else 80),type=socket.SOCK_STREAM)
    except OSError as exc: raise ResearchError('DNS lookup failed') from exc
    addresses={answer[4][0] for answer in answers}
    if not addresses or any(not ipaddress.ip_address(address.split('%')[0]).is_global for address in addresses):
        raise ResearchError('DNS resolves to a non-public address')
    return parts, sorted(addresses)[0]

class PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self, host, ip, port):
        super().__init__(host,port,timeout=8,context=ssl.create_default_context())
        self.ip=ip
    def connect(self):
        sock=socket.create_connection((self.ip,self.port),self.timeout)
        try: self.sock=self._context.wrap_socket(sock,server_hostname=self.host)
        except Exception:
            sock.close(); raise

def fetch_once(url: str) -> tuple[int,dict[str,str],bytes]:
    parts,ip=validate_url(url)
    port=parts.port or (443 if parts.scheme=='https' else 80)
    conn=PinnedHTTPS(parts.hostname,ip,port) if parts.scheme=='https' else http.client.HTTPConnection(ip,port,timeout=8)
    path=urlunsplit(('', '', parts.path or '/',parts.query,''))
    try:
        conn.request('GET',path,headers={'Host':parts.netloc,'User-Agent':USER_AGENT,'Accept':'text/html,text/plain;q=0.9','Accept-Encoding':'identity','Connection':'close'})
        response=conn.getresponse(); headers={k.lower():v for k,v in response.getheaders()}
        if headers.get('content-encoding','identity').lower() not in ('','identity'):
            raise ResearchError('Compressed responses are not supported')
        if headers.get('content-length','').isdigit() and int(headers['content-length'])>MAX_BYTES: raise ResearchError('Response is too large')
        content=response.read(MAX_BYTES+1)
        if len(content)>MAX_BYTES: raise ResearchError('Response is too large')
        return response.status,headers,content
    except (OSError,http.client.HTTPException) as exc:
        raise ResearchError(f'Collection failed: {type(exc).__name__}') from exc
    finally: conn.close()

def allowed(url:str) -> bool:
    parts,_=validate_url(url)
    robots=urlunsplit((parts.scheme,parts.netloc,'/robots.txt','',''))
    status,_,body=fetch_once(robots)
    if status in (404,410): return True
    if status!=200: raise ResearchError(f'Cannot verify robots.txt (HTTP {status})')
    parser=RobotFileParser();parser.parse(body.decode('utf-8',errors='replace').splitlines())
    return parser.can_fetch(USER_AGENT,url)

def collect(url:str) -> dict:
    current=url
    for _ in range(4):
        if not allowed(current): raise ResearchError('robots.txt disallows this URL')
        status,headers,body=fetch_once(current)
        if status in (301,302,303,307,308):
            if not headers.get('location'): raise ResearchError('Redirect lacks Location')
            current=urljoin(current,headers['location']); continue
        if status!=200: raise ResearchError(f'Page returned HTTP {status}')
        content_type=headers.get('content-type','').lower()
        if not (content_type.startswith('text/html') or content_type.startswith('text/plain')):
            raise ResearchError('Only public HTML and plain text are supported')
        text=body.decode('utf-8',errors='replace')
        if content_type.startswith('text/html'):
            soup=BeautifulSoup(text,'html.parser')
            for node in soup(['script','style','noscript','template']): node.decompose()
            text=soup.get_text(' ',strip=True)
        if not text.strip(): raise ResearchError('No text extracted')
        return {'requested_url':url,'final_url':current,'status':status,'method':'bounded-http-beautifulsoup','text':text}
    raise ResearchError('Too many redirects')
