import os,sys
from aetherworkflow.service import Workspace
from aetherworkflow.scheduler import run_parallel
if __name__=="__main__":
    root,revision,phase=sys.argv[1:]
    ws=Workspace.open(root)
    plan=ws.compile(revision,settings={"workers":1,"cache":"off"})
    point,_,index=phase.partition(":");hit=0
    def fault(p,a):
        global hit
        if p==point:
            hit+=1
            if hit==int(index or "1"):os._exit(73)
    run_parallel(ws.store,plan,_fault_hook=fault)
