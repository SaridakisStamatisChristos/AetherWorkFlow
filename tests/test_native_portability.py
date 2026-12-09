"""Regression coverage for actual Windows F5 failures, on every cell."""
import errno,os
from types import SimpleNamespace
import pytest
from aetherworkflow.scheduler import _message
from aetherworkflow.service import Workspace
from aetherworkflow.contracts import Workflow,Node,OutputRef
from aetherworkflow.bundles import verify_bundle

def test_broken_pipe_at_poll_is_terminal_channel():
    class Ended:
        def poll(self):
            raise BrokenPipeError(errno.EPIPE,"ended worker channel")
        def recv_bytes(self,**kwargs):
            pytest.fail("ended channel must not receive")
    a=SimpleNamespace(pipe_done=False,message={"stale":True},recv=Ended())
    _message(a)
    assert a.pipe_done and a.message is None
    _message(a)
    assert a.pipe_done and a.message is None

def test_bundle_fsync_has_writable_handle(tmp_path,monkeypatch):
    ws=Workspace.open(tmp_path/"p")
    w=Workflow(nodes=[Node(id="n",operation_id="scalar.literal",parameters={"value":42})],targets=[OutputRef(node="n",port="value")])
    r=ws.run_sequential(ws.compile(ws.save(w).id,settings={"workers":1,"cache":"off"}))
    import builtins
    import aetherworkflow.bundles as bundles
    original=builtins.open
    modes=[]
    def checked(path,mode="r",*args,**kwargs):
        if str(path).split(os.sep)[-1].startswith(".bundle-"):
            modes.append(mode)
            assert "+" in mode or "w" in mode
        return original(path,mode,*args,**kwargs)
    monkeypatch.setattr(bundles,"open",checked,raising=False)
    dest=tmp_path/"result.zip"
    ws.export_bundle(r.id,dest)
    assert modes==["r+b"]
    assert verify_bundle(dest)["integrity"]=="verified"
    with pytest.raises(FileExistsError):ws.export_bundle(r.id,dest)
