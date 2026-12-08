"""Durable cancellation request, consumed only by the active controller."""
import os
import tempfile
from .store import _safe,_syncdir

def marker(store,run):
    if type(run) is not str or len(run)!=32 or any(c not in "0123456789abcdef" for c in run):
        raise ValueError("invalid run ID")
    return _safe(store.root/"requests"/(run+".cancel"))

def request_cancel(store,run):
    target=marker(store,run)
    with store.connection() as c:
        row=c.execute("SELECT status FROM runs WHERE id=?",(run,)).fetchone()
    if row is None:raise ValueError("unknown run")
    if row[0] not in ("queued","running"):
        return {"run":run,"request":"already_terminal","status":row[0]}
    fd,temp=tempfile.mkstemp(prefix="cancel-",dir=target.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(run.encode("ascii"));f.flush();os.fsync(f.fileno())
        os.replace(temp,target);_syncdir(target.parent)
    finally:
        if os.path.exists(temp):os.unlink(temp)
    return {"run":run,"request":"accepted","status_observed":row[0],"note":"controller transaction is the cancellation linearization point"}
