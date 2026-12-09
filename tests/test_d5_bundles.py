import zipfile
import pytest
from aetherworkflow.service import Workspace
from aetherworkflow.contracts import Workflow,Node,OutputRef
from aetherworkflow.bundles import verify_bundle
from aetherworkflow.store import IntegrityError

def test_bundle_fresh_replay(tmp_path):
    a=Workspace.open(tmp_path/"a")
    w=Workflow(nodes=[Node(id="n",operation_id="scalar.literal",parameters={"value":9007199254740993})],targets=[OutputRef(node="n",port="value")])
    r=a.run(a.compile(a.save(w).id,settings={"workers":1,"cache":"off"}))
    p=tmp_path/"evidence.zip";a.export_bundle(r.id,p)
    assert verify_bundle(p)["execution_performed"] is False
    b=Workspace.open(tmp_path/"b")
    imported=b.import_bundle(p)
    assert imported["execution_performed"] is False
    with b.store.connection() as c:assert c.execute("SELECT COUNT(*) FROM runs").fetchone()[0]==0
    replay=b.replay(p)
    assert replay["run"]["id"]!=r.id and replay["comparison"]["status"]=="equal"
    assert replay["fresh_no_cache"] and len(replay["run"]["attempts"])==1
    assert b.read(b.status(replay["run"]["id"]).output("n","value"))==9007199254740993
    for name in ("../escape","CON","BLOBS/ABC","/absolute"):
        q=tmp_path/"bad.zip"
        with zipfile.ZipFile(p) as original,zipfile.ZipFile(q,"w") as out:
            for info in original.infolist():out.writestr(info,original.read(info))
            out.writestr(name,b"no")
        with pytest.raises(IntegrityError):verify_bundle(q)
    q=tmp_path/"tamper.zip"
    with zipfile.ZipFile(p) as original,zipfile.ZipFile(q,"w") as out:
        for info in original.infolist():
            data=original.read(info)
            out.writestr(info,data+b"x" if info.filename.startswith("blobs/") else data)
    with pytest.raises(IntegrityError):verify_bundle(q)

def test_arrow_compression_refused():
    import pyarrow as pa
    from aetherworkflow.arrow_guard import preflight
    table=pa.table({"row_id":[1,2,3],"v":[4,5,6]})
    buf=pa.BufferOutputStream()
    with pa.ipc.new_file(buf,table.schema,options=pa.ipc.IpcWriteOptions(compression="zstd")) as out:out.write_table(table)
    with pytest.raises(ValueError,match="compressed"):preflight(buf.getvalue().to_pybytes())
