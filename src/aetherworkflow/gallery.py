"""Editable local reference workflows. Opening a gallery entry never executes it."""
import math
from .contracts import Workflow,Node,Edge,OutputRef,Schema,Axis,Layout

TITLES={
"EX01":"Scalar diamond","EX02":"Linspace and scaling","EX03":"Explicit unit conversion","EX04":"Labeled axis alignment","EX05":"Typed CSV and missingness","EX06":"Linear system","EX07":"Trapezoid integral","EX08":"Linear decay ODE","EX09":"Seeded descriptive statistics","EX10":"OLS line","EX11":"One-sided FFT","EX12":"Scientific chart","EX13":"Failure and independent branch","EX14":"Invalid cyclic draft","EX15":"Incremental recomputation","EX16":"Cancellation and recovery","EX17":"Portable bundle replay","EX18":"Exact integer and null data"}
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
    if id in ("EX01","EX15","EX17"):
        scalar("A",2);scalar("one",1);scalar("three",3);add("B","A","one");mul("C","A","three");add("D","B","C");t("D","value")
    elif id=="EX02":
        lin("source",0.,2.,3);n("scale","array.scale",{"factor":2});e("source","scale","values");t("scale")
    elif id=="EX03":
        scalar("centimeters",100.,"cm","length","float64");n("meters","scalar.convert",{"target_unit":"m"});e("centimeters","meters","value","value");t("meters","value")
        scalar("temperature",0.,"degC","absolute_temperature","float64");n("kelvin","scalar.convert",{"target_unit":"K"});e("temperature","kelvin","value","value");t("kelvin","value")
        scalar("delta",10.,"delta_degC","delta_temperature","float64");n("delta_kelvin","scalar.convert",{"target_unit":"delta_K"});e("delta","delta_kelvin","value","value");t("delta_kelvin","value")
    elif id=="EX04":
        array("source",[10.,20.,30.],axes=[Axis(name="x",labels=["a","b","c"])]);n("aligned","array.align",{"labels":["c","a","b"]});e("source","aligned","values");t("aligned")
    elif id in ("EX05","EX18"):
        columns=[{"name":"row_id","dtype":"int64"},{"name":"v","dtype":"int64","nullable":True},{"name":"text","dtype":"utf8"}]
        if id=="EX05":
            if store is None:raise ValueError("CSV gallery needs a local artifact store")
            ref=store.put(b"row_id,v,text\n1,10,=1+1\n2,,literal\n3,30,test\n9007199254740993,40,end\n",Schema(kind="raw",dtype="bytes"),origin="gallery:EX05")
            n("source","artifact.source",{"ref":ref.document()});n("table","table.csv",{"columns":columns});e("source","table","raw","artifact")
        else:
            n("table","table.literal",{"columns":columns,"rows":[[1,10,"=1+1"],[2,None,"literal"],[3,30,"test"],[9007199254740993,40,"end"]]})
        n("filter","table.filter",{"column":"row_id","predicate":"ge","value":3});e("table","filter","table","table");n("extract","table.extract",{"column":"v"});e("filter","extract","table","table");t("table","table");t("extract")
    elif id=="EX06":
        array("matrix",[[4.,1.],[2.,3.]]);array("rhs",[6.,8.]);n("solve","matrix.solve");e("matrix","solve","matrix");e("rhs","solve","rhs");t("solve");t("solve","residual")
    elif id=="EX07":
        array("time",[0.,1.,2.,3.],"s","time");array("samples",[1.,3.,5.,7.]);n("integral","numeric.trapezoid");e("time","integral","time");e("samples","integral","values");t("integral","value")
    elif id=="EX08":
        array("time",[0.,1.,2.,3.,4.],"s","time");n("decay","ode.decay",{"rate_per_s":0.5,"initial":2.});e("time","decay","time");t("decay")
    elif id=="EX09":
        n("sample","random.normal",{"count":1024});n("stats","stats.describe",{"ddof":1});e("sample","stats","values");t("sample");t("stats","mean");t("stats","variance")
    elif id=="EX10":
        array("x",[0.,1.,2.,3.]);array("y",[1.,3.,5.,7.]);n("fit","stats.ols");e("x","fit","x");e("y","fit","y");t("fit","slope");t("fit","intercept")
    elif id=="EX11":
        axis=Axis(name="time",unit="s",labels=[i/64 for i in range(64)]);array("signal",[3*math.sin(2*math.pi*5*i/64) for i in range(64)],axes=[axis]);n("fft","signal.fft");e("signal","fft","values");t("fft","frequency");t("fft","amplitude")
    elif id=="EX12":
        lin("grid",0.,10.,101);n("scale","array.scale",{"factor":2});e("grid","scale","values");n("chart","chart.numeric",{"title":"Scaled linear series"});e("scale","chart","values");t("chart","image");t("chart","table")
    elif id=="EX13":
        scalar("max",2**63-1);scalar("one",1);add("overflow","max","one");add("blocked","overflow","one");scalar("independent",42);t("blocked","value");t("independent","value")
    elif id=="EX14":
        n("a","array.scale",{"factor":2});n("b","array.scale",{"factor":3});e("a","b","values");e("b","a","values");t("a")
    elif id=="EX16":
        scalar("n0",1)
        for i in range(1,21):add("n"+str(i),"n"+str(i-1),"n0")
        t("n20","value")
    return Workflow(graph_id=id,nodes=ns,edges=es,targets=ts),Layout(node_positions={v.id:[35+(i%3)*245,35+(i//3)*130] for i,v in enumerate(ns)})
