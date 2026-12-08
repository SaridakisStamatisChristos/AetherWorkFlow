import json,threading,urllib.request,urllib.error
import pytest
from playwright.sync_api import sync_playwright
from aetherworkflow.webapp import Workstation

@pytest.fixture
def local_server(tmp_path):
    server=Workstation(tmp_path/"workspace",0)
    t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
    try:yield server
    finally:server.shutdown();server.server_close();t.join()

def test_origin_and_token(local_server):
    s=local_server
    for headers in [{"Host":"attacker.invalid"},{"Origin":"https://attacker.invalid"}]:
        req=urllib.request.Request(s.origin+"/api/session",headers=headers)
        with pytest.raises(urllib.error.HTTPError) as e:urllib.request.urlopen(req)
        assert e.value.code==403
    req=urllib.request.Request(s.origin+"/api/save",data=b"{}",headers={"Origin":s.origin,"Content-Type":"application/json","X-Aether-Token":"wrong"})
    with pytest.raises(urllib.error.HTTPError) as e:urllib.request.urlopen(req)
    assert e.value.code==403

def test_real_editor(local_server,tmp_path):
    s=local_server
    with sync_playwright() as p:
        browser=p.chromium.launch()
        page=browser.new_page(viewport={"width":1440,"height":960})
        external=[]
        page.on("request",lambda r:external.append(r.url) if not r.url.startswith(s.origin) else None)
        page.goto(s.origin);page.wait_for_function("document.getElementById('status').textContent.includes('Ready')")
        page.select_option("#operation","scalar.literal");page.fill("#node-id","a");page.click("#add-node")
        page.fill("#parameters",'{"value":9007199254740993}');page.click("#apply-params");page.wait_for_timeout(100)
        page.select_option("#operation","scalar.literal");page.fill("#node-id","b");page.click("#add-node")
        page.fill("#parameters",'{"value":3}');page.click("#apply-params")
        page.select_option("#operation","scalar.add");page.fill("#node-id","sum");page.click("#add-node")
        page.select_option("#from-node","a");page.select_option("#to-node","sum");page.select_option("#to-port","left");page.click("#connect")
        page.select_option("#from-node","b");page.select_option("#to-port","left");page.click("#connect")
        page.wait_for_function("document.getElementById('diagnostics').textContent.includes('already connected')")
        page.locator("#edges button").last.click()
        page.select_option("#to-port","right");page.click("#connect")
        page.wait_for_function("document.getElementById('validation-summary').textContent.includes('structurally valid')")
        page.click("#save");page.wait_for_function("document.getElementById('status').textContent.startsWith('Saved revision')")
        rid=page.input_value("#revision-id")
        assert s.workspace.revision(rid).workflow.nodes[0].parameters["value"]==9007199254740993
        page.reload();page.wait_for_function("document.getElementById('status').textContent.includes('Ready')")
        page.fill("#revision-id",rid);page.click("#load");page.wait_for_function("document.getElementById('status').textContent.startsWith('Opened')")
        assert page.locator("#nodes tr").count()==3
        page.get_by_role("button",name="Edit a",exact=True).click()
        assert "9007199254740993" in page.input_value("#parameters")
        assert not external
        with s.workspace.store.connection() as c:assert c.execute("SELECT COUNT(*) FROM runs").fetchone()[0]==0
        page.screenshot(path=str(tmp_path/"editor.png"),full_page=True)
        browser.close()
