import pyarrow as pa
from aetherworkflow.service import Workspace
from aetherworkflow.contracts import Schema
from aetherworkflow.inspectors import preview

def test_exact_scalar_preview(tmp_path):
    ws=Workspace.open(tmp_path)
    r=ws.store.put(9007199254740993,Schema(kind="scalar",dtype="int64"))
    v=preview(ws.store,r.semantic_digest)
    assert v["rows"]==[["9007199254740993"]]
    assert v["semantic_digest"]==r.semantic_digest
    assert preview(ws.store,r.semantic_digest,1)["rows"]==[]
