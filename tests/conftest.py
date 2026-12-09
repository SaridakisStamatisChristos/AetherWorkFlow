"""Qualification browser page network interception, including all actual navigation tests."""
from urllib.parse import urlsplit
import ipaddress
import pytest

@pytest.fixture(autouse=True)
def browser_network_guard(monkeypatch):
    from playwright.sync_api import Browser
    original_page=Browser.new_page;original_context=Browser.new_context
    attempted=[]
    def route_handler(route):
        u=urlsplit(route.request.url)
        try:local=ipaddress.ip_address(u.hostname or "").is_loopback
        except ValueError:local=u.hostname=="localhost"
        if u.scheme in ("data","blob","about") or (u.scheme in ("http","https") and local):
            route.continue_()
        else:
            attempted.append(route.request.url);route.abort()
    def context(self,*args,**kwargs):
        kwargs["service_workers"]="block"
        c=original_context(self,*args,**kwargs);c.route("**/*",route_handler);return c
    def page(self,*args,**kwargs):
        kwargs["service_workers"]="block"
        p=original_page(self,*args,**kwargs);p.context.route("**/*",route_handler);return p
    monkeypatch.setattr(Browser,"new_context",context)
    monkeypatch.setattr(Browser,"new_page",page)
    yield
    assert not attempted,"Unexpected external browser requests: "+repr(attempted)
