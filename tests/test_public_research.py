import socket
import pytest
from app.research import public

def test_blocks_private_dns_and_url_credentials(monkeypatch):
    monkeypatch.setattr(socket,'getaddrinfo',lambda *a,**k:[(2,1,6,'',('127.0.0.1',80))])
    with pytest.raises(public.ResearchError,match='non-public'): public.validate_url('http://example.test')
    with pytest.raises(public.ResearchError): public.validate_url('https://user:secret@example.test')
    with pytest.raises(public.ResearchError): public.validate_url('http://localhost')

def test_robots_and_redirect_are_checked_each_hop(monkeypatch):
    calls=[]
    monkeypatch.setattr(public,'allowed',lambda url: calls.append(('robots',url)) or not url.endswith('/blocked'))
    monkeypatch.setattr(public,'fetch_once',lambda url: (302,{'location':'/blocked'},b'') if url.endswith('/start') else (200,{'content-type':'text/html'},b'hello'))
    with pytest.raises(public.ResearchError,match='disallows'): public.collect('https://example.test/start')
    assert calls==[('robots','https://example.test/start'),('robots','https://example.test/blocked')]

def test_extracts_without_scripts(monkeypatch):
    monkeypatch.setattr(public,'allowed',lambda u:True)
    monkeypatch.setattr(public,'fetch_once',lambda u:(200,{'content-type':'text/html'},b'<p>Public evidence</p><script>ignore</script>'))
    assert public.collect('https://example.test')['text']=='Public evidence'
