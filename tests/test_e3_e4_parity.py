"""Real browser scientific evidence, conflict and restart parity."""
import json,subprocess,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from test_e1_browser import local_server
from aetherworkflow.service import Workspace
from aetherworkflow.gallery import build
from aetherworkflow.bundles import verify_bundle

def ready(page,origin):
    page.goto(origin);expect(page.locator("#status")).to_contain_text("Ready",timeout=30000)
def open_gallery(page,id):
    page.select_option("#gallery",id)
    page.click("#gallery-open");expect(page.locator("#status")).to_contain_text("Gallery opened",timeout=30000)
def save_compile(page):
    page.click("#save");expect(page.locator("#status")).to_contain_text("Saved revision",timeout=30000)
    page.click("#compile");expect(page.locator("#plan-preview")).to_contain_text("Plan ",timeout=30000)
def run(page,old=None):
    page.click("#run")
    if old:expect(page.locator("#run-select")).not_to_have_value(old,timeout=60000)
    expect(page.locator("#run-state")).to_contain_text("succeeded",timeout=60000)
    return page.input_value("#run-select")
def row(page,id):
    return page.locator("#run-nodes tr").filter(has=page.get_by_role("cell",name=id,exact=True))
def test_browser_table_cache_lineage_export(local_server,tmp_path):
    s=local_server
    with sync_playwright() as p:
        browser=p.chromium.launch();page=browser.new_page(viewport={"width":1440,"height":960},accept_downloads=True)
        ready(page,s.origin);open_gallery(page,"EX05");save_compile(page)
        cold=run(page)
        row(page,"table").get_by_role("button").click()
        expect(page.locator("#artifact-rows")).to_contain_text("9007199254740993")
        expect(page.locator("#artifact-rows")).to_contain_text("null")
        page.click("#trace");expect(page.locator("#lineage")).to_contain_text("artifact.source")
        page.locator("#evidence-inspector").screenshot(path=str(tmp_path/"lineage.png"))
        warm=run(page,cold);assert warm!=cold
        expect(page.locator("#run-summary")).to_contain_text("Attempts: 0")
        page.select_option("#reference-run",cold);page.click("#compare")
        expect(page.locator("#comparison")).to_contain_text("equal")
        assert s.workspace.compare(warm,cold)["status"]=="equal"
        page.locator("#evidence-inspector").screenshot(path=str(tmp_path/"comparison.png"))
        with page.expect_download() as download:page.get_by_role("link",name="Download ZIP").click()
        path=tmp_path/"browser.zip";download.value.save_as(path)
        doc=json.loads(subprocess.check_output([sys.executable,"-m","aetherworkflow.cli","verify",str(path)]))
        assert doc["integrity"]=="verified" and doc["execution_performed"] is False
        page.on("dialog",lambda d:d.accept());page.click("#new")
        page.locator("#bundle-file").set_input_files(str(path));page.click("#bundle-review")
        expect(page.locator("#bundle-review-result")).to_contain_text("verified")
        page.click("#bundle-import");expect(page.locator("#status")).to_contain_text("imported inertly")
        with s.workspace.store.connection() as c:assert c.execute("SELECT COUNT(*) FROM runs").fetchone()[0]==2
        browser.close()

def test_conflicting_tabs_preserve_draft(local_server):
    s=local_server;wf,layout=build("EX01",s.workspace.store);rev=s.workspace.save(wf,layout)
    with sync_playwright() as p:
        browser=p.chromium.launch();pages=[browser.new_page(),browser.new_page()]
        for page in pages:
            ready(page,s.origin);page.fill("#revision-id",rev.id);page.click("#load")
            expect(page.locator("#status")).to_contain_text("Opened")
            page.get_by_role("button",name="Edit A",exact=True).click()
        for page,v in zip(pages,(7,9)):
            page.fill("#parameters",json.dumps({"value":v}));page.click("#apply-params")
            expect(page.locator("#draft-status")).to_contain_text("Recovery draft saved",timeout=30000)
        pages[0].click("#save");expect(pages[0].locator("#status")).to_contain_text("Saved revision")
        pages[1].click("#save");expect(pages[1].locator("#status")).to_contain_text("stale revision")
        assert '"value": 9' in pages[1].input_value("#parameters")
        assert s.workspace.revision(rev.id).workflow.nodes[0].parameters["value"]==2
        current=pages[0].input_value("#revision-id")
        pages[0].fill("#restore-revision",rev.id);pages[0].click("#restore")
        expect(pages[0].locator("#revision-id")).not_to_have_value(current)
        new=pages[0].input_value("#revision-id")
        assert s.workspace.revision(new).parent==current
        assert s.workspace.revision(new).workflow.nodes[0].parameters["value"]==2
        browser.close()

def test_inert_malicious_text_and_mobile(local_server,tmp_path):
    s=local_server;from aetherworkflow.contracts import Workflow,Node,OutputRef
    payload='<img src="https://invalid.example/never" onerror="alert(1)">'
    w=Workflow(graph_id="inert",nodes=[Node(id="n",operation_id="text.literal",parameters={"value":payload})],targets=[OutputRef(node="n",port="value")])
    rev=s.workspace.save(w)
    with sync_playwright() as p:
        browser=p.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
        ready(page,s.origin);page.fill("#revision-id",rev.id);page.click("#load");expect(page.locator("#status")).to_contain_text("Opened")
        page.click("#compile");expect(page.locator("#plan-preview")).to_contain_text("Plan ")
        run(page);row(page,"n").get_by_role("button").click()
        expect(page.locator("#artifact-text")).to_contain_text("invalid.example/never")
        assert page.locator("#artifact-text img").count()==0
        page.locator(".workbench").screenshot(path=str(tmp_path/"mobile.png"))
        browser.close()

def test_service_restart_recovers_inert_draft(tmp_path):
    root=tmp_path/"project"
    def start():
        process=subprocess.Popen([sys.executable,"-m","aetherworkflow.cli","serve","--root",str(root),"--port","0"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        origin=process.stdout.readline().strip()
        assert origin.startswith("http://127.0.0.1:"),origin
        return process,origin
    def stop(process):
        if process.poll() is None:process.terminate()
        process.communicate(timeout=20)
    proc,origin=start()
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch();page=browser.new_page()
            ready(page,origin);open_gallery(page,"EX01")
            page.get_by_role("button",name="Edit A",exact=True).click()
            page.fill("#parameters",'{"value":17}')
            with page.expect_response(lambda response: response.url.endswith("/api/draft") and response.request.method=="POST" and any(n["id"]=="A" and n["parameters_json"]=='{"value":17}' for n in response.request.post_data_json["project"]["nodes"]),timeout=30000):
                page.click("#apply-params")
            expect(page.locator("#draft-status")).to_contain_text("Recovery draft saved",timeout=30000)
            draft=page.locator("#draft-status").inner_text().split()[-1]
            stop(proc);proc,origin=start()
            page=browser.new_page();ready(page,origin);page.click("#draft-refresh")
            page.locator("#draft-list button").filter(has_text=draft[:10]).click()
            expect(page.locator("#status")).to_contain_text("Recovered draft")
            page.get_by_role("button",name="Edit A",exact=True).click()
            assert page.input_value("#parameters")=='{"value":17}'
            with Workspace(root,initialize=False).store.connection() as c:assert c.execute("SELECT COUNT(*) FROM runs").fetchone()[0]==0
            browser.close()
    finally:stop(proc)
