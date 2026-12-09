import sqlite3
import pytest
from aetherworkflow.store import Store,Conflict,BusyError,IntegrityError
from aetherworkflow.contracts import Workflow,Node,Layout,Schema
from aetherworkflow.artifacts import encode

def test_store_revision(tmp_path):
    s=Store(tmp_path)
    w=Workflow(nodes=[Node(id="a",operation_id="scalar.literal")])
    a=s.save(w)
    b=s.save(w,Layout(node_positions={"a":[1.,2.]}),a["id"])
    assert a["semantic_digest"]==b["semantic_digest"]
    assert a["layout_digest"]!=b["layout_digest"]
    with pytest.raises(Conflict):
        s.save(w,expected_revision=a["id"])
    assert s.restore(a["id"],b["id"])["parent"]==b["id"]
    with s.owner():
        with pytest.raises(BusyError):
            Store(tmp_path)
    assert Store(tmp_path).revision(a["id"])["workflow"]==w

def test_dedup_tamper_backup(tmp_path):
    s=Store(tmp_path)
    schema=Schema(kind="scalar",dtype="int64")
    a=s.put(9007199254740993,schema)
    b=s.put(9007199254740993,schema)
    assert a==b and len(list(s.blobs.iterdir()))==1
    with sqlite3.connect(s.backup()) as c:
        assert c.execute("SELECT COUNT(*) FROM origins").fetchone()[0]==2
    assert s.read(a)==9007199254740993
    (s.blobs/a.digest).write_bytes(b"0")
    with pytest.raises(IntegrityError):
        s.read(a)

def test_orphan(tmp_path):
    s=Store(tmp_path)
    r,b=encode("orphan",Schema(kind="text",dtype="utf8"))
    with s.owner():
        s.publish(r,b)
        with pytest.raises(RuntimeError):
            with s.transaction() as c:
                s.register(c,r,"fixture")
                raise RuntimeError("before commit")
    assert s.orphan_inventory()==[r.digest]
    with pytest.raises(IntegrityError):
        s.ref(r.semantic_digest)
