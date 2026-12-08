import subprocess,sys
from pathlib import Path
import pytest
from aetherworkflow.service import Workspace
from aetherworkflow.contracts import Workflow,Node,OutputRef
from aetherworkflow.store import IntegrityError

def workflow():
    return Workflow(nodes=[Node(id="n",operation_id="scalar.literal",parameters={"value":42})],targets=[OutputRef(node="n",port="value")])

@pytest.mark.parametrize("phase",["prepublish","postpublish","precommit","postcommit"])
def test_crash_commit_boundaries(tmp_path,phase):
    ws=Workspace.open(tmp_path)
    rev=ws.save(workflow())
    p=subprocess.run([sys.executable,str(Path(__file__).with_name("crash_harness.py")),str(tmp_path),rev.id,phase],timeout=45)
    assert p.returncode==73
    ws=Workspace.open(tmp_path)
    with ws.store.connection() as c:run=c.execute("SELECT id FROM runs").fetchone()[0]
    old=ws.status(run)
    assert old.status=="interrupted"
    committed=phase=="postcommit"
    assert old.nodes["n"]["state"]==("succeeded" if committed else "interrupted")
    assert bool(ws.store.orphan_inventory())==(phase in ("postpublish","precommit"))
    done=ws.resume(run)
    assert done.id==run and done.status=="succeeded"
    assert ws.read(done.output("n","value"))==42
    assert len(done.attempts)==(1 if committed else 2)
    assert sum(a["status"]=="succeeded" for a in done.attempts)==1
    events=done.document()["events"]
    assert sum(e["kind"]=="attempt_succeeded" for e in events)==1
    assert [e["seq"] for e in events]==list(range(1,len(events)+1))
    with pytest.raises(ValueError):ws.resume(run)
