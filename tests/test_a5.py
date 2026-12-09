import json
from aetherworkflow import Workspace,Workflow,Node
from aetherworkflow.canonical import canonical
from aetherworkflow.cli import main

def test_sdk_cli(tmp_path,capsys):
    ws=Workspace.open(tmp_path/"project")
    w=Workflow(nodes=[Node(id="identity",operation_id="diagnostic.identity",parameters={"value":"Δ"})])
    path=tmp_path/"workflow.json";path.write_bytes(canonical(w.document()))
    assert main(["--root",str(tmp_path/"project"),"validate",str(path)])==0
    assert json.loads(capsys.readouterr().out)["valid"]
    assert main(["--root",str(tmp_path/"project"),"save",str(path)])==0
    rid=json.loads(capsys.readouterr().out)["id"]
    assert ws.revision(rid).workflow==w
    actual=ws.diagnostic_graph("Δ")
    assert actual["value"]=="Δ"
    assert actual["input"]==actual["output"]
    assert main(["--root",str(tmp_path/"project"),"artifact","inspect",actual["output"]["semantic_digest"]])==0
    assert json.loads(capsys.readouterr().out)==actual["output"]

def test_bad_workflow(tmp_path,capsys):
    p=tmp_path/"bad.json";p.write_text('{"nodes":[{"id":"a","operation_id":"foo.bar"}]}')
    assert main(["validate",str(p)])==2
    assert json.loads(capsys.readouterr().out)["diagnostics"][0]["path"]=="nodes.a.operation_id"
