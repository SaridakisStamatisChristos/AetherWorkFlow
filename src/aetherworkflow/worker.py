"""Fixed child entrypoint: immutable references in, staged bytes and bounded JSON out."""
import os
import time
import warnings
from pathlib import Path

THREAD_VARIABLES=("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS","VECLIB_MAXIMUM_THREADS","BLIS_NUM_THREADS")

def worker_entry(root,stage,node_doc,refs_doc,seed,lease,attempt_id,threads,send):
    for k in THREAD_VARIABLES:os.environ[k]=str(threads)
    from .canonical import canonical
    from .contracts import Node,ArtifactRef
    from .store import Store,_safe,IntegrityError
    from .execution import execute_node
    from .errors import ResourceRefused
    start=time.perf_counter();cpu=time.process_time()
    captured=[]
    try:
        with warnings.catch_warnings(record=True) as captured:
            warnings.simplefilter("always")
            store=Store(root,initialize=False)
            node=Node.model_validate(node_doc)
            refs={k:ArtifactRef.model_validate(v) for k,v in refs_doc.items()}
            out=execute_node(store,node,refs,seed)
            docs={}
            for port,(ref,raw) in out.items():
                with _safe(Path(stage)/(port+".bin")).open("xb") as f:
                    f.write(raw);f.flush();os.fsync(f.fileno())
                docs[port]=ref.document()
        message={"ok":True,"outputs":docs}
    except Exception as exc:
        category="integrity" if isinstance(exc,IntegrityError) else ("resource" if isinstance(exc,(MemoryError,ResourceRefused)) else ("scientific" if isinstance(exc,(ValueError,ArithmeticError)) else "worker_error"))
        message={"ok":False,"category":category,"diagnostic":(type(exc).__name__+": "+str(exc))[:4096]}
    meta={"worker_seconds":time.perf_counter()-start,"cpu_seconds":time.process_time()-cpu,
          "warnings":[{"category":w.category.__name__,"message":str(w.message)[:1024]} for w in captured[:32]],
          "warnings_truncated":max(0,len(captured)-32),"threads_requested":threads}
    try:
        import resource
        if os.name!="nt":
            import sys
            meta["peak_rss_bytes"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=="darwin" else 1024)
            meta["rss_scope"]="child process peak"
    except (ImportError,OSError):
        pass
    message.update({"lease":lease,"attempt_id":attempt_id,"meta":meta})
    try:send.send_bytes(canonical(message))
    finally:send.close()
