"""Bounded reviewed mathematical operations; never accept expressions or user code."""
import math
import numpy as np
from scipy import integrate,linalg
from pydantic import Field
from typing import Literal
from .contracts import Schema,Axis,schema_equal
from .canonical import canonical
from .registry import Params,Empty,Value,PortRule,OperationSpec

NUM=("int64","float64")
DIAG=Schema(kind="diagnostic",dtype="json")
DPORT=PortRule("diagnostic",("diagnostic",))
SCALAR=PortRule("value",("scalar",),NUM)
ARRAY=PortRule("values",("array",),NUM)
def _float_array(name):return PortRule(name,("array",),("float64",))
def _schema(s,**updates):return Schema.model_validate({**s.document(),**updates})
def _axes(s):return canonical([a.document() for a in s.axes])
def _multiply_schema(i,kind):
    a,b=i.get("left"),i.get("right")
    if a is None or b is None:return None
    if a.dtype!=b.dtype or a.shape!=b.shape or _axes(a)!=_axes(b) or a.conventions!=b.conventions:
        raise ValueError("multiplication requires equal dtype, shape, axes, conventions")
    if "absolute_temperature" in (a.quantity_kind,b.quantity_kind):raise ValueError("absolute temperature multiplication unsupported")
    if a.unit=="1" and a.quantity_kind=="dimensionless":return b
    if b.unit=="1" and b.quantity_kind=="dimensionless":return a
    raise ValueError("one multiplicand must be explicitly dimensionless")
def scalar_mult_schema(p,i):return {"value":_multiply_schema(i,"scalar")}
def array_mult_schema(p,i):return {"values":_multiply_schema(i,"array")}
def scalar_mult(p,i,seed):
    s=_multiply_schema({k:v.schema for k,v in i.items()},"scalar")
    return {"value":Value(s,i["left"].data*i["right"].data)}
def array_mult(p,i,seed):
    s=_multiply_schema({k:v.schema for k,v in i.items()},"array")
    a,b=i["left"].data,i["right"].data
    if s.dtype=="int64":
        vals=[int(x)*int(y) for x,y in zip(a.flat,b.flat)]
        if any(not -(2**63)<=v<2**63 for v in vals):raise ValueError("int64 product overflow")
        out=np.array(vals,dtype=np.int64).reshape(a.shape)
    else:
        with np.errstate(over="raise",invalid="raise"):out=a*b
    return {"values":Value(s,out)}

class ReduceParams(Params):
    axis: int=Field(ge=0,le=1)
    method: Literal["sum","mean","min","max"]="sum"
def reduction_schema(p,i):
    s=i.get("values")
    if s is None:return {"result":None}
    if p.axis>=len(s.shape) or s.shape[p.axis]==0:raise ValueError("invalid or empty reduction axis")
    if s.quantity_kind=="absolute_temperature" and p.method=="sum":raise ValueError("absolute temperature sum unsupported")
    if p.method=="mean" and s.dtype!="float64":raise ValueError("mean requires explicit float64 cast")
    shape=[n for j,n in enumerate(s.shape) if j!=p.axis]
    axes=[a.document() for j,a in enumerate(s.axes) if j!=p.axis]
    return {"result":_schema(s,kind="array" if shape else "scalar",shape=shape,axes=axes)}
def reduce_array(p,i,seed):
    x=i["values"];s=reduction_schema(p,{"values":x.schema})["result"]
    a=x.data
    if p.method=="sum" and s.dtype=="int64":
        vals=np.sum(a.astype(object),axis=p.axis)
        if any(not -(2**63)<=int(v)<2**63 for v in np.asarray(vals).flat):raise ValueError("int64 sum overflow")
        out=np.asarray(vals,dtype=np.int64)
    else:
        with np.errstate(over="raise",invalid="raise"):
            out=getattr(np,p.method)(a,axis=p.axis)
    return {"result":Value(s,out.item() if s.kind=="scalar" else np.asarray(out,dtype=s.dtype))}

def _linear_schema(i,solve):
    a,b=i.get("matrix"),i.get("rhs" if solve else "vector")
    if a is None or b is None:return None
    if len(a.shape)!=2 or len(b.shape)!=1 or a.dtype!="float64" or b.dtype!="float64" or a.unit!="1" or a.quantity_kind!="dimensionless":
        raise ValueError("dimensionless float64 matrix and float64 vector required")
    if min(a.shape)<1 or max(a.shape)>256:raise ValueError("matrix dimension bound")
    dim=a.shape[0 if solve else 1]
    if b.shape!=[dim] or (solve and a.shape[0]!=a.shape[1]):raise ValueError("matrix/vector dimension mismatch")
    if b.quantity_kind=="absolute_temperature":raise ValueError("absolute temperature linear transform unsupported")
    if bool(a.axes)!=bool(b.axes):raise ValueError("axis metadata must be explicit on both operands or neither")
    if a.axes and canonical(a.axes[0 if solve else 1].document())!=canonical(b.axes[0].document()):
        raise ValueError("matrix/vector axis mismatch")
    axes=[a.axes[1 if solve else 0].document()] if a.axes else []
    return _schema(b,shape=[a.shape[1 if solve else 0]],axes=axes)
def matvec_schema(p,i):return {"values":_linear_schema(i,False)}
def matvec(p,i,seed):
    s=_linear_schema({k:v.schema for k,v in i.items()},False)
    with np.errstate(over="raise",invalid="raise"):out=i["matrix"].data@i["vector"].data
    return {"values":Value(s,out)}
class SolveParams(Params):
    max_condition: float=Field(default=1e12,ge=1.0,le=1e12)
def solve_schema(p,i):
    s=_linear_schema(i,True)
    return {"values":s,"residual":None if s is None else _schema(s,kind="scalar",shape=[],axes=[]),"diagnostic":DIAG}
def solve(p,i,seed):
    schemas=solve_schema(p,{k:v.schema for k,v in i.items()})
    a,b=i["matrix"].data,i["rhs"].data
    rank=int(np.linalg.matrix_rank(a));cond=float(np.linalg.cond(a))
    if rank!=a.shape[0] or not math.isfinite(cond) or cond>p.max_condition:raise ValueError("singular or ill-conditioned linear system")
    x=linalg.solve(a,b,assume_a="gen",check_finite=True)
    residual=float(np.linalg.norm(a@x-b))
    return {"values":Value(schemas["values"],x),"residual":Value(schemas["residual"],residual),
            "diagnostic":Value(DIAG,{"rank":rank,"condition":cond,"residual_norm":residual,"method":"scipy.linalg.solve","condition_limit":p.max_condition})}

def _time_schema(t):
    if t is not None and (len(t.shape)!=1 or t.dtype!="float64" or t.unit!="s" or t.quantity_kind!="time" or not 1<=t.shape[0]<=100000):
        raise ValueError("bounded rank-one float64 time grid in seconds required")
def _grid(t,minimum=2):
    if len(t)<minimum or np.any(np.diff(t)<=0):raise ValueError("strictly increasing time grid required")
def integration_schema(p,i):
    t,y=i.get("time"),i.get("values");_time_schema(t)
    if t is None or y is None:return {"value":None}
    if y.shape!=t.shape or _axes(y)!=_axes(t) or y.dtype!="float64" or t.shape[0]<2:raise ValueError("integration requires matching float64 grid and sample axes")
    kinds={"1":("1*s","integral_dimensionless_time"),"m":("m*s","integral_length_time")}
    if y.unit not in kinds:raise ValueError("unsupported explicit integral product unit")
    unit,kind=kinds[y.unit]
    return {"value":Schema(kind="scalar",dtype="float64",unit=unit,quantity_kind=kind,conventions={"method":"trapezoid","grid_unit":"s"})}
def trapezoid(p,i,seed):
    s=integration_schema(p,{k:v.schema for k,v in i.items()})["value"]
    t=i["time"].data;_grid(t)
    with np.errstate(over="raise",invalid="raise"):v=float(integrate.trapezoid(i["values"].data,x=t))
    return {"value":Value(s,v)}

class DecayParams(Params):
    rate_per_s: float=Field(ge=0,le=1000)
    initial: float
    atol: float=Field(default=1e-10,gt=0,le=1e-5)
    rtol: float=Field(default=1e-9,gt=0,le=1e-5)
def decay_schema(p,i):
    t=i.get("time");_time_schema(t)
    return {"values":None,"diagnostic":DIAG}
def decay(p,i,seed):
    t=i["time"].data;_grid(t)
    if t[0]!=0 or t[-1]>10000 or p.rate_per_s*t[-1]>10000:raise ValueError("decay domain requires t0=0 and bounded time/rate product")
    result=integrate.solve_ivp(lambda _,y:-p.rate_per_s*y,(0,float(t[-1])),[p.initial],t_eval=t,rtol=p.rtol,atol=p.atol,method="RK45")
    if not result.success or result.y.shape!=(1,len(t)):raise ValueError("ODE solver failure: "+str(result.message))
    s=Schema(kind="array",dtype="float64",shape=[len(t)],axes=[Axis(name="time",unit="s",labels=t.tolist())])
    return {"values":Value(s,result.y[0]),"diagnostic":Value(DIAG,{"method":"RK45","status":int(result.status),"nfev":int(result.nfev),"atol":p.atol,"rtol":p.rtol,"rate_per_s":p.rate_per_s,"initial":p.initial})}

class AssertParams(Params):
    atol: float=Field(default=0.0,ge=0)
    rtol: float=Field(default=0.0,ge=0)
def assertion_schema(p,i):
    a,b=i.get("actual"),i.get("reference")
    if a is not None and b is not None and not schema_equal(a,b):raise ValueError("assertion schema mismatch")
    return {"diagnostic":DIAG}
def assertion(p,i,seed):
    assertion_schema(p,{k:v.schema for k,v in i.items()})
    a,b=i["actual"],i["reference"]
    if a.schema.dtype=="float64":
        x,y=np.asarray(a.data),np.asarray(b.data)
        with np.errstate(over="raise",invalid="raise"):
            errors=np.abs(x-y);ok=bool(np.all(errors<=p.atol+p.rtol*np.abs(y)));error=float(np.max(errors,initial=0))
    else:
        ok=bool(np.array_equal(a.data,b.data));error=None
    if not ok:raise ValueError("scientific assertion failed")
    return {"diagnostic":Value(DIAG,{"passed":True,"max_abs_error":error,"atol":p.atol,"rtol":p.rtol,"policy":"reference-side; exact integers/bools"})}

MATH_OPS=(
    OperationSpec("scalar.multiply","1",Empty,(PortRule("left",("scalar",),NUM),PortRule("right",("scalar",),NUM)),(SCALAR,),scalar_mult_schema,scalar_mult),
    OperationSpec("array.multiply","1",Empty,(PortRule("left",("array",),NUM),PortRule("right",("array",),NUM)),(ARRAY,),array_mult_schema,array_mult),
    OperationSpec("array.reduce","1",ReduceParams,(ARRAY,),(PortRule("result",("array","scalar"),NUM),),reduction_schema,reduce_array),
    OperationSpec("matrix.matvec","1",Empty,(_float_array("matrix"),_float_array("vector")),(_float_array("values"),),matvec_schema,matvec),
    OperationSpec("matrix.solve","1",SolveParams,(_float_array("matrix"),_float_array("rhs")),(_float_array("values"),PortRule("residual",("scalar",),("float64",)),DPORT),solve_schema,solve,estimate_seconds=0.1),
    OperationSpec("numeric.trapezoid","1",Empty,(_float_array("time"),_float_array("values")),(PortRule("value",("scalar",),("float64",)),),integration_schema,trapezoid),
    OperationSpec("ode.decay","1",DecayParams,(_float_array("time"),),(_float_array("values"),DPORT),decay_schema,decay,estimate_seconds=0.1),
    OperationSpec("diagnostic.assert","1",AssertParams,(PortRule("actual",("scalar","array"),("int64","float64","bool")),PortRule("reference",("scalar","array"),("int64","float64","bool"))),(DPORT,),assertion_schema,assertion),
)
