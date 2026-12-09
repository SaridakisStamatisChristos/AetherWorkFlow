import json
from playwright.sync_api import sync_playwright,expect
from test_e1_browser import local_server
from aetherworkflow.contracts import Workflow,Node,Edge,OutputRef

def write_graph(tmp_path,nodes,edges,targets,graph_id="workflow"):
    w=Workflow(graph_id=graph_id,nodes=nodes,edges=edges,targets=targets)
    p=tmp_path/(graph_id+".json");p.write_text(json.dumps(w.document()),encoding="utf-8");return p
def open_graph(page,path):
    page.locator("#file-open").set_input_files(str(path));expect(page.locator("#status")).to_contain_text("Imported inert",timeout=30000)
def save_compile(page):
    page.click("#save");expect(page.locator("#status")).to_contain_text("Saved revision",timeout=30000)
    page.click("#compile");expect(page.locator("#plan-preview")).to_contain_text("Plan ",timeout=30000)
def literal(n,v):return Node(id=n,operation_id="scalar.literal",parameters={"value":v})
def edge(a,b,p):return Edge(from_node=a,from_port="value",to_node=b,to_port=p)
def target(n):return OutputRef(node=n,port="value")
def ready(page,s):
    page.goto(s.origin);expect(page.locator("#status")).to_contain_text("Ready",timeout=30000)
def test_selected_run_and_reconnect(local_server,tmp_path):
    s=local_server
    graph=write_graph(tmp_path,[literal("a",2),literal("b",3),Node(id="sum",operation_id="scalar.add"),literal("unused",9)],[edge("a","sum","left"),edge("b","sum","right")],[])
    with sync_playwright() as p:
        browser=p.chromium.launch();page=browser.new_page(viewport={"width":1440,"height":960});ready(page,s)
        open_graph(page,graph)
        page.select_option("#target-node","sum");page.click("#add-target");page.check("#no-cache");save_compile(page)
        assert "unused" not in page.locator("#plan-preview").inner_text()
        revision=page.input_value("#revision-id")
        page.click("#run")
        expect(page.locator("#run-state")).to_contain_text("succeeded",timeout=60000)
        rid=page.input_value("#run-select");r=s.workspace.status(rid)
        assert r.document()["revision"]==revision and s.workspace.read(r.output("sum","value"))==5
        assert set(r.nodes)=={"a","b","sum"}
        page.reload();expect(page.locator("#run-state")).to_contain_text("succeeded",timeout=60000)
        assert page.input_value("#run-select")==rid
        with s.workspace.store.connection() as c:assert c.execute("SELECT COUNT(*) FROM runs").fetchone()[0]==1
        page.screenshot(path=str(tmp_path/"success.png"),full_page=True);browser.close()

def test_real_cancellation_and_timeout(local_server,tmp_path):
    s=local_server;nodes=[literal("n0",1)];edges=[]
    for j in range(1,20):
        n="n"+str(j);prev="n"+str(j-1);nodes.append(Node(id=n,operation_id="scalar.add"));edges.extend([edge(prev,n,"left"),edge(prev,n,"right")])
    graph=write_graph(tmp_path,nodes,edges,[target("n19")])
    with sync_playwright() as p:
        browser=p.chromium.launch();page=browser.new_page();ready(page,s);open_graph(page,graph)
        page.select_option("#workers","1");page.check("#no-cache");save_compile(page);rev=page.input_value("#revision-id")
        page.click("#run")
        expect(page.locator("#run-nodes")).to_contain_text("succeeded",timeout=60000)
        expect(page.locator("#cancel")).to_be_enabled()
        page.get_by_role("button",name="Edit n0",exact=True).click();page.fill("#parameters",'{"value":7}');page.click("#apply-params")
        page.click("#cancel");expect(page.locator("#run-state")).to_contain_text("cancelled",timeout=60000)
        r=s.workspace.status(page.input_value("#run-select"));assert r.document()["revision"]==rev
        assert s.workspace.read(r.output("n0","value"))==1
        assert any(n["state"]=="cancelled" for n in r.nodes.values())
        page.on("dialog",lambda d:d.accept());page.click("#new")
        path=write_graph(tmp_path,[literal("x",2)],[],[target("x")],"timeout_graph")
        open_graph(page,path);page.fill("#timeout","0.001");save_compile(page);page.click("#run")
        expect(page.locator("#run-nodes")).to_contain_text("timed_out",timeout=60000)
        assert "No committed output" in page.locator("#run-nodes").inner_text()
        page.screenshot(path=str(tmp_path/"timeout.png"),full_page=True);browser.close()
