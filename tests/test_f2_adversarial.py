import json,zipfile,stat
import pytest
from aetherworkflow.service import Workspace
from aetherworkflow.contracts import Workflow,Node,OutputRef,Schema
from aetherworkflow.bundles import verify_bundle
from aetherworkflow.canonical import sha
from aetherworkflow.store import IntegrityError

def fixture(ws):
    w=Workflow(nodes=[Node(id="n",operation_id="scalar.literal",parameters={"value":42})],targets=[OutputRef(node="n",port="value")])
    return ws.run(ws.compile(ws.save(w).id,settings={"workers":1,"cache":"off"}))

def rewrite(src,dst,change):
    with zipfile.ZipFile(src) as z:entries={i.filename:z.read(i) for i in z.infolist()}
    change(entries)
    manifest=json.loads(entries["manifest.json"])
    manifest["entries"]={k:{"size":len(v),"sha256":sha(v)} for k,v in entries.items() if k!="manifest.json"}
    entries["manifest.json"]=json.dumps(manifest).encode()
    with zipfile.ZipFile(dst,"w",compression=zipfile.ZIP_STORED) as z:
        for k,v in entries.items():z.writestr(k,v)

@pytest.mark.parametrize("attack",["duplicate_attempt","missing_output","wrong_state","false_cache","duplicate_event"])
def test_rehashed_forged_evidence_refused(tmp_path,attack):
    ws=Workspace.open(tmp_path/"origin");run=fixture(ws)
    p=tmp_path/"good.zip";ws.export_bundle(run.id,p)
    bad=tmp_path/"bad.zip"
    def change(entries):
        d=json.loads(entries["run.json"]);n=d["nodes"]["n"]
        if attack=="duplicate_attempt":d["attempts"].append(d["attempts"][0])
        if attack=="missing_output":n["outputs"]={};entries["artifacts.json"]=b"[]";entries.pop(next(k for k in entries if k.startswith("blobs/")))
        if attack=="wrong_state":n["state"]="failed"
        if attack=="false_cache":n["state"]="cached"
        if attack=="duplicate_event":d["events"].append(d["events"][-1])
        entries["run.json"]=json.dumps(d).encode()
    rewrite(p,bad,change)
    fresh=Workspace.open(tmp_path/"fresh")
    with pytest.raises(ValueError):verify_bundle(bad)
    with pytest.raises(ValueError):fresh.import_bundle(bad)
    with fresh.store.connection() as c:
        assert c.execute("SELECT COUNT(*) FROM artifacts").fetchone()[0]==0
        assert c.execute("SELECT COUNT(*) FROM runs").fetchone()[0]==0

def test_archive_links_and_expansion(tmp_path):
    ws=Workspace.open(tmp_path/"origin");p=tmp_path/"good.zip";ws.export_bundle(fixture(ws).id,p)
    for attack in ("symlink","duplicate","expansion"):
        q=tmp_path/(attack+".zip")
        with zipfile.ZipFile(p) as original,zipfile.ZipFile(q,"w") as out:
            for info in original.infolist():
                name=info.filename;data=original.read(info)
                if attack=="symlink" and name=="report.html":
                    info=zipfile.ZipInfo(name);info.create_system=3;info.external_attr=(stat.S_IFLNK|0o777)<<16
                if attack=="expansion" and name=="report.html":
                    out.writestr(name,b"0"*1000000,compress_type=zipfile.ZIP_DEFLATED);continue
                out.writestr(info,data)
            if attack=="duplicate":
                with pytest.warns(UserWarning):out.writestr("run.json",b"{}")
        with pytest.raises(IntegrityError):verify_bundle(q)

def test_portable_names_and_preallocation_ingestion(tmp_path):
    from aetherworkflow.store import Store,_safe
    from aetherworkflow.artifacts import MAX_INPUT
    ws=Workspace.open(tmp_path/"project")
    for name in ("CON","aux.txt","LPT9.csv","file:stream","trailing."):
        with pytest.raises(IntegrityError):_safe(tmp_path/name)
    p=tmp_path/"huge.csv"
    with p.open("wb") as stream:stream.truncate(MAX_INPUT+1)
    with pytest.raises(ValueError,match="input byte limit"):ws.ingest(p)
    with ws.store.connection() as c:assert c.execute("SELECT COUNT(*) FROM artifacts").fetchone()[0]==0
