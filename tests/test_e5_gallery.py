import math, statistics, cmath
from dataclasses import replace
import numpy as np
import pytest
from aetherworkflow.service import Workspace
from aetherworkflow.gallery import build,listing
from aetherworkflow.planner import Settings
from aetherworkflow.contracts import Workflow,Node,Edge,OutputRef,Layout

@pytest.mark.parametrize("id",[f"EX{i:02}" for i in range(1,19)])
def test_master_gallery(tmp_path,id):
    ws=Workspace.open(tmp_path);wf,layout=build(id,ws.store)
    assert wf.graph_id==id and wf.nodes and wf.targets
    rev=ws.save(wf,layout)
    p=ws.compile(rev.id,settings=Settings(cache="off",workers=2),root_seed=42)
    r=ws.run(p)
    assert r.status==("partial_failed" if id=="EX16" else "succeeded")
    def value(n,port="value"):return ws.read(r.output(n,port))
    if id=="EX01":assert value("sum")==5 and value("D")==20
    elif id=="EX02":assert value("scale","values").tolist()==[0.,2.,4.]
    elif id in ("EX03","EX04","EX16","EX17"):
        assert value("D")==13
        assert sum(a["node_id"]=="A" for a in r.attempts)==1
        if id=="EX04":assert "bad" not in r.nodes and "blocked" not in r.nodes
        if id=="EX16":assert r.nodes["bad"]["state"]=="failed" and r.nodes["blocked"]["state"]=="blocked"
    elif id=="EX05":
        t=value("table","table")
        assert t["row_id"].to_pylist()==[1,2,3,9007199254740993]
        assert t["v"].to_pylist()==[10,None,30,40]
        assert value("extract","values").tolist()==[30,40]
        assert r.output("extract","values").schema_.axes[0].labels==[3,9007199254740993]
    elif id=="EX06":assert value("total")==pytest.approx(4.) and r.output("total","value").schema_.unit=="m"
    elif id=="EX07":
        assert value("zero_kelvin")==pytest.approx(273.15)
        assert value("boiling_kelvin")==pytest.approx(373.15)
        assert value("delta_kelvin")==pytest.approx(10.)
    elif id=="EX08":
        assert value("b","values").tolist()==[6.,8.]
        assert r.output("b","values").schema_.axes[0].labels==["r1","r2"]
    elif id=="EX09":
        x=value("solve","values")
        assert x.tolist()==pytest.approx([1.,2.])
        assert math.hypot(4*x[0]+x[1]-6,2*x[0]+3*x[1]-8)<=1e-10
        assert value("solve","residual")<=1e-10
    elif id=="EX10":assert value("integral")==pytest.approx(12.)
    elif id=="EX11":
        assert value("decay","values").tolist()==pytest.approx([2*math.exp(-.5*t) for t in range(5)],rel=1e-6,abs=1e-8)
        assert value("chart","image").startswith(b"\x89PNG")
    elif id=="EX12":
        assert value("sample_stats","mean")==2.5
        assert value("sample_stats","variance")==pytest.approx(5/3)
        assert value("population_stats","variance")==1.25
    elif id=="EX13":
        assert len(value("sample","values"))==32
        assert r.nodes["sample"]["seed"]!=r.nodes["other"]["seed"]
        q=ws.run(ws.compile(rev.id,settings=Settings(cache="off",workers=1),root_seed=42))
        assert q.output("sample","values")==r.output("sample","values")
    elif id=="EX14":
        assert value("fit","slope")==pytest.approx(2)
        assert value("fit","intercept")==pytest.approx(1)
        assert value("fit","residual")<=1e-10
    elif id=="EX15":
        f=value("fft","frequency");a=value("fft","amplitude")
        assert f[int(np.argmax(a))]==5 and max(a)==pytest.approx(3)
        direct=[abs(sum(3*math.cos(2*math.pi*5*n/64)*cmath.exp(-2j*math.pi*k*n/64) for n in range(64)))/64*(1 if k in (0,32) else 2) for k in range(33)]
        assert a.tolist()==pytest.approx(direct,abs=1e-12)
        assert value("fft","diagnostic")["time_energy"]==pytest.approx(288)
    elif id=="EX18":assert value("n20")==21
    print(id,r.status,len(r.attempts))
