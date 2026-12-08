"""Native scientific graph, real chart, expected branch failure and typed comparison."""
import math
import pytest
from playwright.sync_api import sync_playwright,expect
from test_e1_browser import local_server
from test_e3_e4_parity import ready,open_gallery,save_compile,run,row

def test_scientific_chart_and_failure(local_server,tmp_path):
    s=local_server
    with sync_playwright() as p:
        browser=p.chromium.launch();page=browser.new_page(viewport={"width":1440,"height":960})
        ready(page,s.origin);open_gallery(page,"EX11");save_compile(page);rid=run(page)
        record=s.workspace.status(rid);a=record.output("decay","values")
        assert s.workspace.read(a).tolist()==pytest.approx([2*math.exp(-.5*t) for t in range(5)],rel=1e-6,abs=1e-8)
        chart=record.output("chart","image")
        assert chart.schema_.conventions["source_semantic_digest"]==a.semantic_digest
        row(page,"chart").get_by_role("button",name="image · image [1]").click()
        expect(page.locator("#artifact-image")).to_be_visible()
        page.click("#trace");expect(page.locator("#lineage-svg [data-lineage-node='decay']")).to_be_visible()
        page.locator("#evidence-inspector").screenshot(path=str(tmp_path/"scientific.png"))
        page.click("#new");open_gallery(page,"EX16");save_compile(page);page.click("#run")
        expect(page.locator("#run-select")).not_to_have_value(rid,timeout=60000)
        expect(page.locator("#run-state")).to_contain_text("partial_failed",timeout=60000)
        expect(row(page,"bad")).to_contain_text("failed")
        expect(row(page,"blocked")).to_contain_text("No committed output")
        r=s.workspace.status(page.input_value("#run-select"));assert s.workspace.read(r.output("D","value"))==13
        page.locator("#execution-panel").screenshot(path=str(tmp_path/"failure.png"))
        browser.close()

def test_browser_incremental_edit(local_server):
    s=local_server
    with sync_playwright() as p:
        browser=p.chromium.launch();page=browser.new_page()
        ready(page,s.origin);open_gallery(page,"EX17");save_compile(page);cold=run(page)
        page.get_by_role("button",name="Edit three",exact=True).click()
        page.fill("#parameters",'{"value":4,"dtype":"int64","unit":"1","quantity_kind":"dimensionless"}');page.click("#apply-params")
        expect(page.locator("#validation-summary")).to_contain_text("structurally valid")
        save_compile(page);new=run(page,cold)
        expect(page.locator("#run-summary")).to_contain_text("Attempts: 2")
        expect(page.locator("#run-summary")).to_contain_text("Cache hits: 4")
        assert s.workspace.read(s.workspace.status(new).output("D","value"))==14
        page.select_option("#reference-run",cold);page.click("#compare")
        expect(page.locator("#comparison-rows")).to_contain_text("different")
        browser.close()
