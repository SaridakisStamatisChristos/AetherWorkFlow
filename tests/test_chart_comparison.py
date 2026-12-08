import numpy as np
from aetherworkflow.service import Workspace
from aetherworkflow.contracts import Workflow,Node,Edge,OutputRef,Schema
from aetherworkflow.evidence import compare_refs

def test_chart_comparison_uses_actual_numeric_source(tmp_path):
    ws=Workspace.open(tmp_path)
    def run(values,id):
        s=Schema(kind="array",dtype="float64",shape=[2])
        w=Workflow(graph_id=id,nodes=[Node(id="data",operation_id="array.literal",parameters={"schema":s.document(),"values":values}),Node(id="chart",operation_id="chart.numeric")],edges=[Edge(from_node="data",from_port="values",to_node="chart",to_port="values")],targets=[OutputRef(node="chart",port="image")])
        r=ws.run_sequential(ws.compile(ws.save(w).id,settings={"workers":1,"cache":"off"}))
        return r.output("chart","image")
    a=run([1.,2.],"one");b=run([1.,2.01],"two")
    exact=compare_refs(ws.store,a,b);assert exact["status"]=="different"
    approx=compare_refs(ws.store,a,b,atol=.02)
    assert approx["status"]=="equal" and not approx["raw_digest_equal"]
    assert approx["chart_source_comparison"]["max_abs_error"]>0
