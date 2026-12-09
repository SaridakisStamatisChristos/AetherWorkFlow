"""Actual browser editing, source upload, replay and interface parity."""
import json,subprocess,sys
from playwright.sync_api import sync_playwright,expect
from test_e1_browser import local_server
from test_e3_e4_parity import ready,open_gallery,save_compile,run,row

def test_layout_persists_without_semantic_change(local_server):
    ws=local_server.workspace
    with sync_playwright() as p:
        browser=p.chromium.launch();page=browser.new_page(viewport={"width":1440,"height":960})
        ready(page,local_server.origin);open_gallery(page,"EX01")
        save_compile(page);first=page.input_value("#revision-id")
        page.click("#zoom-in")
        node=page.locator("#canvas [data-node='A']");box=node.bounding_box()
        page.mouse.move(box["x"]+20,box["y"]+20);page.mouse.down();page.mouse.move(box["x"]+45,box["y"]+40,steps=5);page.mouse.up()
        page.click("#save");expect(page.locator("#status")).to_contain_text("Saved revision")
        second=page.input_value("#revision-id")
        a=ws.revision(first);b=ws.revision(second)
        assert a.semantic_digest==b.semantic_digest and a.layout_digest!=b.layout_digest
        assert b.layout.viewport.w==720 and b.layout.node_positions["A"]!=a.layout.node_positions["A"]
        view=page.locator("#canvas").get_attribute("viewBox")
        page.reload();ready(page,local_server.origin);page.fill("#revision-id",second);page.click("#load")
        expect(page.locator("#status")).to_contain_text("Opened")
        assert page.locator("#canvas").get_attribute("viewBox")==view
        assert ws.compile(first).id==ws.compile(second).id
        browser.close()

def test_source_upload_and_explicit_replay(local_server,tmp_path):
    s=local_server;ws=s.workspace;src=tmp_path/"source.txt";src.write_bytes(b"exact\x00bytes")
    with sync_playwright() as p:
        browser=p.chromium.launch();page=browser.new_page(viewport={"width":1440,"height":960})
        ready(page,s.origin);page.locator("#source-file").set_input_files(str(src));page.click("#source-ingest")
        expect(page.locator("#nodes")).to_contain_text("artifact.source")
        page.select_option("#target-node","source");page.select_option("#target-port","artifact");page.click("#add-target")
        page.check("#no-cache");save_compile(page);rid=run(page)
        r=ws.status(rid);assert ws.read(r.output("source","artifact"))==src.read_bytes()
        rev=ws.revision(r.document()["revision"])
        plan=ws.compile(rev.id,settings={"cache":"off","workers":2})
        assert plan.id==r.document()["plan_id"]
        actual=ws.run(plan);assert ws.compare(actual.id,r.id)["status"]=="equal"
        flow=tmp_path/"flow.json";flow.write_text(json.dumps(rev.workflow.document()),encoding="utf-8")
        cli=json.loads(subprocess.check_output([sys.executable,"-m","aetherworkflow.cli","--root",str(ws.store.root),"run",str(flow),"--no-cache","--workers","2"]))
        assert cli["plan_id"]==plan.id and ws.compare(cli["id"],r.id)["status"]=="equal"
        bundle=tmp_path/"evidence.zip";ws.export_bundle(r.id,bundle);src.unlink()
        page.locator("#bundle-file").set_input_files(str(bundle));page.click("#bundle-review")
        expect(page.locator("#bundle-review-result")).to_contain_text("verified")
        with ws.store.connection() as c:assert c.execute("SELECT COUNT(*) FROM runs").fetchone()[0]==3
        page.on("dialog",lambda d:d.accept());page.click("#bundle-replay")
        expect(page.locator("#bundle-replay-result")).to_contain_text("Fresh no-cache replay: equal",timeout=60000)
        with ws.store.connection() as c:assert c.execute("SELECT COUNT(*) FROM runs").fetchone()[0]==4
        browser.close()
