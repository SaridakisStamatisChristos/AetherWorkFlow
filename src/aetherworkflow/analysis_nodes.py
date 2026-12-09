"""Descriptive statistics, deterministic signal analysis and real offline chart artifacts."""
import math,io
import numpy as np
from scipy import fft
from pydantic import Field,model_validator
from typing import Literal
from .contracts import Schema,Axis,schema_equal
from .canonical import canonical
from .registry import Params,Empty,Value,PortRule,OperationSpec
from .science import DIAG,DPORT,_schema,_axes,_float_array
from .artifacts import table_contract

ARRAY=_float_array("values")
FLOAT=PortRule("value",("scalar",),("float64",))
def _dimless(s):
    if s is not None and (s.unit!="1" or s.quantity_kind!="dimensionless"):raise ValueError("explicit dimensionless values required")
def _rank1(s):
    if s is not None and (len(s.shape)!=1 or s.shape[0]<1):raise ValueError("nonempty rank-one array required")
def _scalar(s):return _schema(s,kind="scalar",shape=[],axes=[])
class StatsParams(Params):
    ddof: Literal[0,1]=1
    missing: Literal["reject"]="reject"
def stats_schema(p,i):
    s=i.get("values");_rank1(s);_dimless(s)
    if s is not None and s.shape[0]<=p.ddof:raise ValueError("sample count must exceed ddof")
    return {"mean":None if s is None else _scalar(s),"variance":None if s is None else _scalar(s),"diagnostic":DIAG}
def stats(p,i,seed):
    s=stats_schema(p,{"values":i["values"].schema});a=i["values"].data
    with np.errstate(over="raise",invalid="raise"):
        mean=float(np.mean(a));variance=float(np.var(a,ddof=p.ddof))
    return {"mean":Value(s["mean"],mean),"variance":Value(s["variance"],variance),"diagnostic":Value(DIAG,{"count":len(a),"ddof":p.ddof,"missing":p.missing})}

class HistogramParams(Params):
    edges: list[float]=Field(min_length=2,max_length=1001)
    @model_validator(mode="after")
    def valid(self):
        if any(b<=a for a,b in zip(self.edges,self.edges[1:])):raise ValueError("strictly increasing histogram edges required")
        return self
def histogram_schema(p,i):
    s=i.get("values");_rank1(s)
    return {"counts":Schema(kind="array",dtype="int64",shape=[len(p.edges)-1]),
            "edges":None if s is None else _schema(s,shape=[len(p.edges)],axes=[]),"diagnostic":DIAG}
def histogram(p,i,seed):
    s=histogram_schema(p,{"values":i["values"].schema});a=i["values"].data
    if np.any(a<p.edges[0]) or np.any(a>p.edges[-1]):raise ValueError("histogram range excludes samples")
    counts,edges=np.histogram(a,bins=p.edges)
    return {"counts":Value(s["counts"],counts.astype(np.int64)),"edges":Value(s["edges"],edges),"diagnostic":Value(DIAG,{"count":len(a),"bin_rule":"left closed, right open; final bin right closed"})}

def ols_schema(p,i):
    a,b=i.get("x"),i.get("y")
    for s in (a,b):_rank1(s);_dimless(s)
    if a is not None and b is not None and (a.shape!=b.shape or _axes(a)!=_axes(b) or a.shape[0]<2):raise ValueError("paired axis-aligned x and y required")
    s=Schema(kind="scalar",dtype="float64")
    return {"intercept":s,"slope":s,"residual":s,"diagnostic":DIAG}
def ols(p,i,seed):
    schemas=ols_schema(p,{k:v.schema for k,v in i.items()});x,y=i["x"].data,i["y"].data
    a=np.column_stack([np.ones(len(x)),x])
    coeff,_,rank,sing=np.linalg.lstsq(a,y,rcond=None)
    cond=float(sing[0]/sing[-1]) if sing[-1]>0 else math.inf
    if rank!=2 or not math.isfinite(cond) or cond>1e12:raise ValueError("rank-deficient or ill-conditioned OLS")
    residual=float(np.linalg.norm(a@coeff-y))
    return {"intercept":Value(schemas["intercept"],float(coeff[0])),"slope":Value(schemas["slope"],float(coeff[1])),
            "residual":Value(schemas["residual"],residual),"diagnostic":Value(DIAG,{"rank":int(rank),"condition":cond,"count":len(x),"method":"numpy.linalg.lstsq"})}

def fft_schema(p,i):
    s=i.get("values");_rank1(s)
    if s is None:return {"frequency":None,"amplitude":None,"diagnostic":DIAG}
    if not 2<=s.shape[0]<=100000 or len(s.axes)!=1 or s.axes[0].unit!="s" or s.axes[0].labels is None:
        raise ValueError("FFT requires explicit bounded time coordinates in seconds")
    labels=s.axes[0].labels
    if any(type(x) not in (int,float) for x in labels):raise ValueError("numeric time coordinates required")
    t=np.asarray(labels,dtype=np.float64);dt=np.diff(t)
    if dt[0]<=0 or not np.all(dt>0) or not np.allclose(dt,dt[0],rtol=1e-10,atol=0):raise ValueError("irregular sample grid")
    n=s.shape[0];freq=fft.rfftfreq(n,float(dt[0]))
    axis=[Axis(name="frequency",unit="Hz",labels=freq.tolist()).document()]
    return {"frequency":Schema(kind="array",dtype="float64",shape=[len(freq)],unit="Hz",quantity_kind="frequency",axes=[Axis.model_validate(axis[0])]),
            "amplitude":_schema(s,shape=[len(freq)],axes=axis),"diagnostic":DIAG}
def spectrum(p,i,seed):
    x=i["values"];schemas=fft_schema(p,{"values":x.schema});a=x.data;n=len(a)
    freq=np.asarray(schemas["frequency"].axes[0].labels,dtype=np.float64)
    coeff=fft.rfft(a);amp=np.abs(coeff)/n
    amp[1:]*=2
    if n%2==0:amp[-1]/=2
    full=fft.fft(a);time_energy=float(np.sum(a*a));freq_energy=float(np.sum(np.abs(full)**2)/n)
    return {"frequency":Value(schemas["frequency"],freq),"amplitude":Value(schemas["amplitude"],amp),
            "diagnostic":Value(DIAG,{"count":n,"sample_rate_hz":1/float(x.schema.axes[0].labels[1]-x.schema.axes[0].labels[0]),"normalization":"one-sided amplitude; DC and even Nyquist singleton","time_energy":time_energy,"frequency_energy":freq_energy})}

class ChartParams(Params):
    title: str=Field(default="Scientific values",max_length=120)
    style: Literal["line","scatter"]="line"
def chart_schema(p,i):
    s=i.get("values");_rank1(s)
    if s is not None and s.shape[0]>100000:raise ValueError("chart point limit")
    return {"image":None,"table":None,"diagnostic":DIAG}
def chart(p,i,seed):
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    import pyarrow as pa
    x=i["values"];chart_schema(p,{"values":x.schema})
    axis=x.schema.axes[0] if x.schema.axes else None
    labels=axis.labels if axis and axis.labels is not None else list(range(len(x.data)))
    if any(type(v) not in (int,float) for v in labels):raise ValueError("chart requires numeric coordinates")
    if any(type(v) is int and abs(v)>2**53 for v in labels):raise ValueError("chart coordinate cannot be represented exactly as float64")
    if p.style=="line" and any(b<=a for a,b in zip(labels,labels[1:])):raise ValueError("line chart requires increasing coordinates")
    fig=Figure(figsize=(8,4.5),dpi=120,layout="constrained");FigureCanvasAgg(fig)
    ax=fig.subplots()
    if p.style=="line":ax.plot(labels,x.data,color="#246ca5",linewidth=1.6)
    else:ax.scatter(labels,x.data,color="#246ca5",s=12)
    ax.set(title=p.title,xlabel=(axis.name+" ["+axis.unit+"]") if axis else "index",ylabel="value ["+x.schema.unit+"]")
    ax.grid(alpha=.22);buf=io.BytesIO();fig.savefig(buf,format="png",metadata={"Software":"AetherWorkflow"})
    dtype=pa.int64() if all(type(v) is int for v in labels) else pa.float64()
    table=pa.table({"row_id":pa.array(list(range(len(labels))),type=pa.int64()),"coordinate":pa.array(labels,type=dtype),"value":pa.array(x.data,type=pa.float64())})
    source=x.reference.semantic_digest
    schema=Schema(kind="table",dtype="arrow",null_policy="forbid",conventions={**table_contract(table),"source_semantic_digest":source,"coordinate_unit":axis.unit if axis else "1","value_unit":x.schema.unit})
    image_schema=Schema(kind="image",dtype="png",conventions={"source_semantic_digest":source,"style":p.style,"title":p.title,"renderer":"matplotlib-agg","source_unit":x.schema.unit})
    return {"image":Value(image_schema,buf.getvalue()),"table":Value(schema,table),"diagnostic":Value(DIAG,{"source_semantic_digest":source,"count":len(labels),"style":p.style,"units":{"x":axis.unit if axis else "1","y":x.schema.unit}})}

ANALYSIS_OPS=(
    OperationSpec("stats.describe","1",StatsParams,(ARRAY,),(PortRule("mean",("scalar",),("float64",)),PortRule("variance",("scalar",),("float64",)),DPORT),stats_schema,stats),
    OperationSpec("stats.histogram","1",HistogramParams,(ARRAY,),(PortRule("counts",("array",),("int64",)),_float_array("edges"),DPORT),histogram_schema,histogram),
    OperationSpec("stats.ols","1",Empty,(_float_array("x"),_float_array("y")),(PortRule("intercept",("scalar",),("float64",)),PortRule("slope",("scalar",),("float64",)),PortRule("residual",("scalar",),("float64",)),DPORT),ols_schema,ols),
    OperationSpec("signal.fft","1",Empty,(ARRAY,),(_float_array("frequency"),_float_array("amplitude"),DPORT),fft_schema,spectrum),
    OperationSpec("chart.numeric","1",ChartParams,(ARRAY,),(PortRule("image",("image",)),PortRule("table",("table",)),DPORT),chart_schema,chart,estimate_seconds=0.2),
)
