"""Cross-layer independent scientific oracles for the mandatory integration gate."""
import random, subprocess, sys
from pathlib import Path
import pytest
from aetherworkflow.service import Workspace
from aetherworkflow.gallery import build
from aetherworkflow.contracts import Node, Edge, OutputRef, Workflow, Layout
from aetherworkflow.planner import Settings
from aetherworkflow.bundles import verify_bundle

def test_random_graph_differential(tmp_path):
    ws=Workspace.open(tmp_path)
    for seed in (73, 424, 2026):
        rng=random.Random(seed)
        nodes=[];edges=[];reference={}
        for i in range(9):
            name=f"n{i}"
            if i<3:
                v=rng.randint(-8,8)
                nodes.append(Node(id=name,operation_id="scalar.literal",parameters={"value":v}))
                reference[name]=v
            else:
                a,b=rng.choices(list(reference),k=2)
                nodes.append(Node(id=name,operation_id="scalar.add"))
                for src,port in ((a,"left"),(b,"right")):
                    edges.append(Edge(from_node=src,from_port="value",to_node=name,to_port=port))
                reference[name]=reference[a]+reference[b]
        targets=[OutputRef(node=n,port="value") for n in reference]
        wf=Workflow(graph_id=f"seed{seed}",nodes=nodes,edges=edges,targets=targets)
        rev=ws.save(wf)
        expected=ws.run_sequential(ws.compile(rev.id,settings=Settings(cache="off",workers=1)))
        for workers in (2,4):
            actual=ws.run(ws.compile(rev.id,settings=Settings(cache="off",workers=workers)))
            assert actual.status==expected.status=="succeeded"
            for node,value in reference.items():
                assert ws.read(actual.output(node,"value"))==value
                assert actual.output(node,"value")==expected.output(node,"value")
            assert len(actual.attempts)==len(reference)
        print("random seed",seed,"oracle",reference)

def test_ex17_cache_lineage_replay(tmp_path):
    ws=Workspace.open(tmp_path/"original")
    wf,layout=build("EX17",ws.store)
    first=ws.save(wf,layout)
    cold=ws.run(ws.compile(first.id))
    assert ws.read(cold.output("D","value"))==13
    warm=ws.run(ws.compile(first.id))
    assert not warm.attempts and len(warm.nodes)==6
    moved=ws.save(wf,Layout(node_positions={"A":[101.,21.]}),first.id)
    same=ws.run(ws.compile(moved.id))
    assert not same.attempts
    data=wf.document()
    next(n for n in data["nodes"] if n["id"]=="three")["parameters"]["value"]=4
    changed=ws.save(Workflow.model_validate(data),expected_revision=moved.id)
    result=ws.run(ws.compile(changed.id))
    assert ws.read(result.output("D","value"))==14
    assert {n for n,v in result.nodes.items() if v["state"]=="cached"}=={"A","four","three","C"}
    assert {a["node_id"] for a in result.attempts}=={"B","D"}
    assert result.nodes["three"]["cache_origin"]["node_id"]=="four"
    ancestry=ws.lineage(result.id,"D","value")
    assert len(ancestry["nodes"])==6 and len(ancestry["edges"])==6
    bundle=tmp_path/"ex17.zip"
    ws.export_bundle(result.id,bundle)
    assert verify_bundle(bundle)["execution_performed"] is False
    fresh=Workspace.open(tmp_path/"fresh")
    replay=fresh.replay(bundle)
    assert replay["comparison"]["status"]=="equal"
    assert len(replay["run"]["attempts"])==6

def test_ex18_real_resume(tmp_path):
    ws=Workspace.open(tmp_path/"original")
    wf,layout=build("EX18",ws.store)
    rev=ws.save(wf,layout)
    # A true controller exit during the next attempt after a committed output, not a synthetic ledger state.
    process=subprocess.run([sys.executable,str(Path(__file__).with_name("crash_harness.py")),str(ws.store.root),rev.id,"precommit:2"],timeout=60)
    assert process.returncode==73
    ws=Workspace.open(ws.store.root)
    with ws.store.connection() as c:run=c.execute("SELECT id FROM runs").fetchone()[0]
    prior=ws.status(run)
    assert prior.status=="interrupted"
    assert sum(n["state"]=="succeeded" for n in prior.nodes.values())==1
    resumed=ws.resume(run)
    assert resumed.id==run and resumed.status=="succeeded"
    assert ws.read(resumed.output("n20","value"))==21
    clean=ws.run(ws.compile(rev.id,settings=Settings(cache="off",workers=2)))
    assert clean.output("n20","value")==resumed.output("n20","value")
    assert len(resumed.attempts)==22
    assert sum(a["status"]=="interrupted" for a in resumed.attempts)==1
    bundle=tmp_path/"resume.zip";ws.export_bundle(resumed.id,bundle)
    assert verify_bundle(bundle)["execution_performed"] is False
    fresh=Workspace.open(tmp_path/"replay")
    assert fresh.replay(bundle)["comparison"]["status"]=="equal"
