"""Native Chromium UI adversarial and accessibility acceptance."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from aetherworkflow import Workflow,Node,OutputRef
from aetherworkflow.canonical import canonical
from aetherworkflow.gallery import build
from aetherworkflow.bundles import verify_bundle
from test_e1_browser import local_server
from test_e3_e4_parity import ready,open_gallery,save_compile,run,row
from test_final_closure import connection_graph

def test_hostile_labels_and_diagnostic_parity(local_server,tmp_path):
    s=local_server;ws=s.workspace
    label='<img src="https://invalid.example/label" onerror="alert(1)">'
    w=connection_graph("temperature");d=w.document();d["metadata"]={"node_labels":{"a":label},"exact":9007199254740993}
    w=Workflow.model_validate(d)
    f=tmp_path/"hostile.json";f.write_bytes(canonical(w.document()))
    with sync_playwright() as p:
        browser=p.chromium.launch();page=browser.new_page()
        ready(page,s.origin);page.locator("#file-open").set_input_files(str(f))
        expect(page.locator("#status")).to_contain_text("Imported inert draft")
        expect(page.locator("#nodes")).to_contain_text(label)
        expect(page.locator("#canvas [data-node='a'] title")).to_have_text(label)
        assert page.locator("#nodes img,#canvas image,#nodes script,#canvas script").count()==0
        with page.expect_response(lambda r:r.url.endswith("/api/validate") and r.request.method=="POST") as response:page.click("#validate")
        issues=ws.validate(w);assert response.value.json()["diagnostics"]==issues
        expect(page.locator("#diagnostics li")).to_have_text([d["path"]+" · "+d["message"] for d in issues])
        page.click("#save");expect(page.locator("#status")).to_contain_text("Saved revision")
        rev=ws.revision(page.input_value("#revision-id"));assert rev.workflow.metadata==w.metadata
        assert rev.semantic_digest==connection_graph("temperature").semantic_digest
        page.get_by_role("button",name="Edit a",exact=True).click();page.fill("#node-label","Renamed source")
        page.click("#apply-label");expect(page.locator("#nodes")).to_contain_text("Renamed source")
        page.click("#save");expect(page.locator("#status")).to_contain_text("Saved revision")
        renamed=ws.revision(page.input_value("#revision-id"));assert renamed.parent==rev.id and renamed.semantic_digest==rev.semantic_digest
        assert renamed.workflow.metadata["node_labels"]["a"]=="Renamed source" and renamed.workflow.metadata["exact"]==9007199254740993
        good=connection_graph("valid");g=tmp_path/"valid.json";g.write_bytes(canonical(good.document()))
        page.locator("#file-open").set_input_files(str(g));expect(page.locator("#status")).to_contain_text("Imported inert draft")
        with page.expect_response(lambda r:r.url.endswith("/api/validate")) as response:page.click("#validate")
        assert response.value.json()["diagnostics"]==ws.validate(good)==[]
        expect(page.locator("#validation-summary")).to_contain_text("structurally valid")
        with ws.store.connection() as c:assert c.execute("SELECT COUNT(*) FROM runs").fetchone()[0]==0
        browser.close()

def test_unit_incomparability_and_shared_lineage(local_server):
    ws=local_server.workspace
    def quantity(id,unit,kind):
        w=Workflow(graph_id=id,nodes=[Node(id="n",operation_id="scalar.literal",parameters={"value":2.,"dtype":"float64","unit":unit,"quantity_kind":kind})],targets=[OutputRef(node="n",port="value")])
        return ws.run_sequential(ws.compile(ws.save(w).id,settings={"workers":1,"cache":"off"}))
    a=quantity("length","m","length");b=quantity("time","s","time")
    with sync_playwright() as p:
        browser=p.chromium.launch();page=browser.new_page()
        ready(page,local_server.origin)
        page.click("#refresh-runs");page.select_option("#run-select",b.id)
        expect(page.locator("#run-identity")).to_contain_text(b.id)
        expect(page.locator("#run-state")).to_contain_text("succeeded")
        page.select_option("#reference-run",a.id);page.click("#compare")
        expect(page.locator("#comparison-rows")).to_contain_text("incomparable")
        expect(page.locator("#comparison")).to_contain_text("scientific schema differs")
        open_gallery(page,"EX03");save_compile(page);rid=run(page,b.id)
        row(page,"D").get_by_role("button").click();page.click("#trace")
        expect(page.locator("#lineage-svg [data-lineage-node='A']")).to_have_count(1)
        assert page.locator("#lineage-svg path").count()==6
        assert ws.read(ws.status(rid).output("D","value"))==13
        browser.close()

def test_keyboard_edit_corruption_and_prior_evidence(local_server,tmp_path):
    ws=local_server.workspace
    def previous(id,value):
        w=Workflow(graph_id=id,nodes=[Node(id="n",operation_id="scalar.literal",parameters={"value":value})],targets=[OutputRef(node="n",port="value")])
        return ws.run_sequential(ws.compile(ws.save(w).id,settings={"cache":"off","workers":1}))
    good=previous("intact",42);bad=previous("corrupt",87)
    ref=bad.output("n","value");(ws.store.blobs/ref.digest).write_bytes(b"XX")
    with sync_playwright() as p:
        browser=p.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844},accept_downloads=True)
        ready(page,local_server.origin);open_gallery(page,"EX01")
        button=page.get_by_role("button",name="Edit A",exact=True)
        button.focus();expect(button).to_be_focused();page.keyboard.press("Enter")
        expect(page.locator("#selected")).to_have_text("Editing A")
        params=page.get_by_role("textbox",name="Exact parameter JSON")
        params.focus();page.keyboard.press("ControlOrMeta+A");page.keyboard.insert_text('{"value":7}')
        apply=page.get_by_role("button",name="Apply parameters",exact=True)
        apply.focus();page.keyboard.press("Enter")
        expect(page.locator("#validation-summary")).to_contain_text("structurally valid")
        save=page.get_by_role("button",name="Save revision",exact=True)
        save.focus();page.keyboard.press("Enter");expect(page.locator("#status")).to_contain_text("Saved revision")
        assert ws.revision(page.input_value("#revision-id")).workflow.nodes[0].parameters["value"]==7
        page.click("#refresh-runs");page.select_option("#run-select",good.id)
        expect(page.locator("#run-identity")).to_contain_text(good.id)
        row(page,"n").get_by_role("button").click();expect(page.locator("#artifact-rows")).to_have_text("42")
        page.select_option("#run-select",bad.id)
        expect(page.locator("#run-identity")).to_contain_text(bad.id)
        expect(row(page,"n")).to_contain_text("succeeded")
        row(page,"n").get_by_role("button").click()
        expect(page.locator("#status")).to_contain_text("artifact hash mismatch")
        expect(page.locator("#artifact-id")).to_contain_text("Artifact unavailable")
        expect(page.locator("#artifact-rows")).to_be_empty()
        expect(page.locator("#trace")).to_be_disabled()
        page.select_option("#run-select",good.id)
        expect(page.locator("#run-identity")).to_contain_text(good.id)
        row(page,"n").get_by_role("button").click();expect(page.locator("#artifact-rows")).to_have_text("42")
        with page.expect_download() as download:page.get_by_role("link",name="Download ZIP").click()
        path=tmp_path/"prior.zip";download.value.save_as(path)
        v=verify_bundle(path);assert v["run_id"]==good.id and v["integrity"]=="verified"
        browser.close()
