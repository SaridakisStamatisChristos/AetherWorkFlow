"""Cross-contract release audit: negative inputs are refused before unsafe use."""
import io,json,sqlite3,sys,subprocess
from pathlib import Path
import numpy as np
import pyarrow as pa
import pytest
from aetherworkflow.service import Workspace
from aetherworkflow.contracts import Schema,ArtifactRef,Workflow,Node,OutputRef
from aetherworkflow.canonical import sha,digest,loads
from aetherworkflow.artifacts import decode,table_contract
from aetherworkflow.store import IntegrityError
from aetherworkflow.evidence import compare_refs,compare_runs
from aetherworkflow.ledger import RunRecord
from aetherworkflow.planner import Settings

def test_npy_header_refused_before_numpy_load(monkeypatch):
    s=Schema(kind="array",dtype="float64",shape=[1])
    buffer=io.BytesIO()
    np.lib.format.write_array_header_1_0(buffer,{"shape":(10**12,),"fortran_order":False,"descr":"<f8"})
    raw=buffer.getvalue();body={"digest":sha(raw),"size":len(raw),"schema":s.document(),"format":"npy"}
    ref=ArtifactRef(**body,semantic_digest=digest(body))
    monkeypatch.setattr(np,"load",lambda *a,**k:pytest.fail("untrusted header reached allocation"))
    with pytest.raises(ValueError):decode(ref,raw)

def test_backup_references_and_missing_mask(tmp_path):
    ws=Workspace.open(tmp_path)
    a=pa.table({"row_id":[1,2],"v":pa.array([None,3],type=pa.int64())})
    b=pa.table({"row_id":[1,2],"v":pa.array([2,None],type=pa.int64())})
    ra=ws.store.put(a,Schema(kind="table",dtype="arrow",null_policy="explicit",conventions=table_contract(a)))
    rb=ws.store.put(b,Schema(kind="table",dtype="arrow",null_policy="explicit",conventions=table_contract(b)))
    comparison=compare_refs(ws.store,ra,rb)
    assert comparison["status"]=="different" and comparison["missing_mask_mismatch_count"]==2
    backup=ws.store.backup()
    with sqlite3.connect(backup) as c:
        refs=[ArtifactRef.model_validate(loads(r[0])) for r in c.execute("SELECT reference FROM artifacts")]
    assert len(refs)==2
    for r in refs:assert ws.read(r).num_rows==2
    assert not ws.store.orphan_inventory()

def test_optional_capability_and_cli_integrity_exit(monkeypatch,tmp_path,capsys):
    import importlib.metadata as md
    from aetherworkflow.capabilities import doctor
    from aetherworkflow.cli import main
    old=md.version
    def version(name):
        if name=="playwright":raise md.PackageNotFoundError(name)
        return old(name)
    monkeypatch.setattr(md,"version",version)
    d=doctor(tmp_path)
    assert d["dependencies"]["playwright"] is None and d["required_available"] and d["limits"]["workers"]==4
    assert main(["--root",str(tmp_path/"missing"),"status","no-run"])==5
    assert capsys.readouterr().err

def test_plan_inert_and_environment_mismatch(tmp_path,monkeypatch):
    ws=Workspace.open(tmp_path)
    w=Workflow(nodes=[Node(id="n",operation_id="scalar.literal",parameters={"value":2})],targets=[OutputRef(node="n",port="value")])
    rev=ws.save(w)
    import aetherworkflow.registry as registry
    with monkeypatch.context() as mp:
        mp.setattr(registry,"invoke",lambda *a,**k:pytest.fail("compile invoked operation"))
        plan=ws.compile(rev.id)
    a=ws.run_sequential(ws.compile(rev.id,settings=Settings(cache="off",workers=1)))
    d=a.document();d["plan"]["body"]["environment_fingerprint"]="f"*64
    report=compare_runs(ws.store,a,RunRecord(d))
    assert report["status"]=="equal" and not report["environment_equal"] and report["warning"]

def test_failed_bundle_inert(tmp_path):
    from aetherworkflow.gallery import build
    from aetherworkflow.bundles import verify_bundle
    a=Workspace.open(tmp_path/"origin");w,l=build("EX16",a.store)
    run=a.run_sequential(a.compile(a.save(w,l).id,settings=Settings(cache="off",workers=1)))
    assert run.status=="partial_failed" and a.read(run.output("D","value"))==13
    path=tmp_path/"failed.zip";a.export_bundle(run.id,path)
    assert verify_bundle(path)["status"]=="partial_failed"
    b=Workspace.open(tmp_path/"fresh");x=b.import_bundle(path)
    assert x["run"]["nodes"]["blocked"]["outputs"]=={} and not x["execution_performed"]
    with b.store.connection() as c:assert c.execute("SELECT COUNT(*) FROM runs").fetchone()[0]==0
