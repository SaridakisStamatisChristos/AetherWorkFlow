"""Real process exits inside the Store.save transaction; test-only invocation."""
import os,sys
from aetherworkflow import Workspace,Workflow,Layout
if __name__=="__main__":
    root,revision,phase=sys.argv[1:]
    ws=Workspace.open(root)
    d=ws.revision(revision).workflow.document()
    d["nodes"][0]["parameters"]["value"]=17
    def fault(point):
        if point==phase:os._exit(73)
    ws.store.save(Workflow.model_validate(d),Layout(node_positions={"n":[12.,34.]}),revision,_fault_hook=fault)
