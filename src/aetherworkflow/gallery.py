"""Editable local reference workflows. Opening a gallery entry never executes it."""
import math
from .contracts import Workflow,Node,Edge,OutputRef,Schema,Axis,Layout

TITLES=dict(zip([f"EX{i:02}" for i in range(1,19)],["Scalar arithmetic","Array creation and scale","Diamond fan-out/fan-in","Selected-output closure","Typed CSV pipeline","Physical unit pipeline","Temperature conversion","Matrix-vector pipeline","Linear system and residual","Numerical integration","ODE trajectory","Descriptive statistics","Seeded sample pipeline","Regression calibration","Signal analysis","Branch failure","Revision and incremental cache","Persistent resume and evidence"]))
def listing():
    return [{"id":k,"title":v} for k,v in TITLES.items()]
def build(id,store=None):
    if id not in TITLES:raise ValueError("unknown gallery entry")
    ns=[];es=[];ts=[]
    def n(i,op,p=None):
        ns.append(Node(id=i,operation_id=op,parameters=p or {}));return i
    def e(a,b,p,source="values"):
        es.append(Edge(from_node=a,from_port=source,to_node=b,to_port=p))
    def t(a,p="values"):ts.append(OutputRef(node=a,port=p))
    def scalar(i,v,unit="1",kind="dimensionless",dtype="int64"):
        return n(i,"scalar.literal",{"value":v,"unit":unit,"quantity_kind":kind,"dtype":dtype})
    def array(i,v,unit="1",kind="dimensionless",axes=None):
        shape=[len(v)]+([len(v[0])] if v and isinstance(v[0],list) else [])
        s=Schema(kind="array",dtype="float64",shape=shape,unit=unit,quantity_kind=kind,axes=axes or [])
        return n(i,"array.literal",{"schema":s.document(),"values":v})
    def lin(i,a,b,c):return n(i,"array.linspace",{"start":a,"stop":b,"count":c})
    def mul(i,a,b):
        n(i,"scalar.multiply");e(a,i,"left","value");e(b,i,"right","value")
    def add(i,a,b):
        n(i,"scalar.add");e(a,i,"left","value");e(b,i,"right","value")
    def diamond():
        scalar("A",2);scalar("three",3);scalar("four",4);add("B","A","three");mul("C","A","four");add("D","B","C");t("D","value")
    def matrix(singular=False):
        row=Axis(name="row",labels=["r1","r2"]);col=Axis(name="column",labels=["x1","x2"])
        array("matrix",[[1.,2.],[2.,4.]] if singular else [[4.,1.],[2.,3.]],axes=[row,col])
        return row,col
    def singular_branch():
        row=Axis(name="row",labels=["r1","r2"]);col=Axis(name="column",labels=["x1","x2"])
        array("bad_matrix",[[1.,2.],[2.,4.]],axes=[row,col]);array("bad_rhs",[1.,2.],axes=[row])
        n("bad","matrix.solve");e("bad_matrix","bad","matrix");e("bad_rhs","bad","rhs")
        n("blocked","array.scale",{"factor":2});e("bad","blocked","values")
    if id=="EX01":
        scalar("A",2);scalar("B",3);scalar("four",4);add("sum","A","B");mul("D","sum","four");t("D","value")
    elif id=="EX02":
        lin("source",0.,2.,3);n("scale","array.scale",{"factor":2});e("source","scale","values");t("scale")
    elif id in ("EX03","EX04","EX16","EX17"):
        diamond()
        if id in ("EX04","EX16"):singular_branch()
        if id=="EX16":t("blocked")
    elif id=="EX05":
        if store is None:raise ValueError("CSV gallery needs a local artifact store")
        columns=[{"name":"row_id","dtype":"int64"},{"name":"v","dtype":"int64","nullable":True}]
        ref=store.put(b"row_id,v\n1,10\n2,\n3,30\n9007199254740993,40\n",Schema(kind="raw",dtype="bytes"),origin="gallery:EX05")
        n("source","artifact.source",{"ref":ref.document()});n("table","table.csv",{"columns":columns});e("source","table","raw","artifact")
        n("filter","table.filter",{"column":"row_id","predicate":"ge","value":3});e("table","filter","table","table")
        n("extract","table.extract",{"column":"v"});e("filter","extract","table","table");t("table","table");t("extract")
    elif id=="EX06":
        scalar("centimeters",250.,"cm","length","float64");n("meters","scalar.convert",{"target_unit":"m"});e("centimeters","meters","value","value")
        scalar("extra",1.5,"m","length","float64");add("total","meters","extra");t("total","value")
    elif id=="EX07":
        for name,value,unit,kind,target in [("zero",0.,"degC","absolute_temperature","K"),("boiling",100.,"degC","absolute_temperature","K"),("delta",10.,"delta_degC","delta_temperature","delta_K")]:
            scalar(name,value,unit,kind,"float64");n(name+"_kelvin","scalar.convert",{"target_unit":target});e(name,name+"_kelvin","value","value");t(name+"_kelvin","value")
    elif id=="EX08":
        row,col=matrix();array("x",[1.,2.],axes=[col]);n("b","matrix.matvec");e("matrix","b","matrix");e("x","b","vector");t("b")
    elif id=="EX09":
        row,col=matrix();array("rhs",[6.,8.],axes=[row]);n("solve","matrix.solve");e("matrix","solve","matrix");e("rhs","solve","rhs");t("solve");t("solve","residual")
    elif id=="EX10":
        array("time",[0.,1.,2.,3.],"s","time");array("samples",[1.,3.,5.,7.]);n("integral","numeric.trapezoid");e("time","integral","time");e("samples","integral","values");t("integral","value")
    elif id=="EX11":
        array("time",[0.,1.,2.,3.,4.],"s","time");n("decay","ode.decay",{"rate_per_s":0.5,"initial":2.});e("time","decay","time");t("decay")
        n("chart","chart.numeric",{"title":"Linear decay trajectory"});e("decay","chart","values");t("chart","image")
    elif id=="EX12":
        array("sample",[1.,2.,3.,4.])
        for name,ddof in [("sample_stats",1),("population_stats",0)]:
            n(name,"stats.describe",{"ddof":ddof});e("sample",name,"values");t(name,"mean");t(name,"variance")
    elif id=="EX13":
        n("sample","random.normal",{"count":32});n("other","random.normal",{"count":32});t("sample");t("other")
    elif id=="EX14":
        array("x",[0.,1.,2.,3.]);array("y",[1.,3.,5.,7.]);n("fit","stats.ols");e("x","fit","x");e("y","fit","y");t("fit","slope");t("fit","intercept");t("fit","residual")
    elif id=="EX15":
        axis=Axis(name="time",unit="s",labels=[i/64 for i in range(64)]);array("signal",[3*math.cos(2*math.pi*5*i/64) for i in range(64)],axes=[axis]);n("fft","signal.fft");e("signal","fft","values");t("fft","frequency");t("fft","amplitude");t("fft","diagnostic")
    elif id=="EX18":
        scalar("n0",1)
        for i in range(1,21):add("n"+str(i),"n"+str(i-1),"n0")
        t("n20","value")
    return Workflow(graph_id=id,nodes=ns,edges=es,targets=ts),Layout(node_positions={v.id:[35+(i%3)*245,35+(i//3)*130] for i,v in enumerate(ns)})
