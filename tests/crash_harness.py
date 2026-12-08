import os,sys
from aetherworkflow.service import Workspace
from aetherworkflow.scheduler import run_parallel
if __name__=="__main__":
    root,revision,phase=sys.argv[1:]
    ws=Workspace.open(root)
    plan=ws.compile(revision,settings={"workers":1,"cache":"off"})
    def fault(p,a):
        if p==phase:os._exit(73)
    run_parallel(ws.store,plan,_fault_hook=fault)
