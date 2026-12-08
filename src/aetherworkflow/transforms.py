"""Explicit transformations. Imported only by the reviewed built-in registry."""
from typing import Any,Literal
import numpy as np
from pydantic import Field,model_validator
from .contracts import Schema,Axis,schema_equal
from .canonical import canonical
from .units import conversion,validate_unit,validate_schema
from .registry import Params,Value,PortRule,OperationSpec,ARRAY_PORT,Empty

class ArrayLiteralParams(Params):
    schema_: Schema=Field(alias="schema")
    values: list[Any]=Field(max_length=1_000_000)
    @model_validator(mode="after")
    def valid(self):
        s=self.schema_
        if s.kind!="array" or s.dtype not in ("int64","float64","bool"):
            raise ValueError("literal requires numeric array schema")
        validate_schema(s)
        if len(self.values)!=s.shape[0]:
            raise ValueError("literal shape mismatch")
        if len(s.shape)==2:
            if any(type(r) is not list or len(r)!=s.shape[1] for r in self.values):
                raise ValueError("literal shape mismatch")
            flat=(x for r in self.values for x in r)
        else:
            flat=iter(self.values)
        typ={"int64":int,"float64":float,"bool":bool}[s.dtype]
        for x in flat:
            if type(x) is not typ or (typ is int and not -(2**63)<=x<2**63):
                raise ValueError("literal exact dtype mismatch")
        return self

ANY_ARRAY=PortRule("values",("array",),("int64","float64","bool"))

def literal_schema(p,i):
    return {"values":p.schema_}
def literal(p,i,seed):
    return {"values":Value(p.schema_,np.array(p.values,dtype=p.schema_.dtype).reshape(p.schema_.shape))}

class ConvertParams(Params):
    target_unit: str=Field(max_length=64)
def _converted(p,s):
    if s is None:
        return None
    if s.dtype!="float64":
        raise ValueError("unit conversion requires explicit float64 input")
    validate_unit(p.target_unit,s.quantity_kind)
    return Schema.model_validate({**s.document(),"unit":p.target_unit})
def scalar_convert_schema(p,i):
    return {"value":_converted(p,i.get("value"))}
def array_convert_schema(p,i):
    return {"values":_converted(p,i.get("values"))}
def scalar_convert(p,i,seed):
    x=i["value"]
    out=_converted(p,x.schema)
    return {"value":Value(out,float(conversion(x.data,x.schema.unit,out.unit,out.quantity_kind)))}
def array_convert(p,i,seed):
    x=i["values"]
    out=_converted(p,x.schema)
    data=conversion(x.data,x.schema.unit,out.unit,out.quantity_kind)
    return {"values":Value(out,np.asarray(data,dtype=np.float64))}

class CastParams(Params):
    dtype: Literal["int64","float64"]
def cast_schema(p,i):
    s=i.get("values")
    return {"values":None if s is None else Schema.model_validate({**s.document(),"dtype":p.dtype})}
def cast(p,i,seed):
    x=i["values"]
    target=cast_schema(p,{"values":x.schema})["values"]
    if x.schema.dtype==p.dtype:
        return {"values":Value(target,x.data.copy())}
    if p.dtype=="int64":
        for v in x.data.flat:
            z=float(v)
            if not z.is_integer() or not -(2**63)<=int(z)<2**63 or (z==0.0 and np.signbit(z)):
                raise ValueError("lossy int64 cast")
    else:
        for v in x.data.flat:
            if int(float(int(v)))!=int(v):
                raise ValueError("lossy float64 cast")
    return {"values":Value(target,x.data.astype(p.dtype))}

class AlignParams(Params):
    labels: list[int|float|str]=Field(max_length=100000)
def align_schema(p,i):
    s=i.get("values")
    if s is None:
        return {"values":None}
    if len(s.shape)!=1 or len(s.axes)!=1 or s.axes[0].labels is None:
        raise ValueError("alignment requires rank-one labeled axis")
    old=[canonical(x) for x in s.axes[0].labels]
    new=[canonical(x) for x in p.labels]
    if len(old)!=len(new) or set(old)!=set(new) or len(set(new))!=len(new):
        raise ValueError("alignment must be an exact coordinate permutation")
    axis=Axis.model_validate({**s.axes[0].document(),"labels":p.labels})
    return {"values":Schema.model_validate({**s.document(),"axes":[axis.document()]})}
def align(p,i,seed):
    x=i["values"]
    target=align_schema(p,{"values":x.schema})["values"]
    positions={canonical(v):k for k,v in enumerate(x.schema.axes[0].labels)}
    return {"values":Value(target,x.data[[positions[canonical(v)] for v in p.labels]])}

def binary_schema(p,i):
    a,b=i.get("left"),i.get("right")
    if a is not None and b is not None and not schema_equal(a,b):
        raise ValueError("exact dtype, shape, units, axes and metadata required; no implicit conversion or broadcasting")
    s=a if a is not None else b
    if s is not None and s.quantity_kind=="absolute_temperature":
        raise ValueError("addition of absolute temperatures is not admitted")
    return {"values":s}
def add(p,i,seed):
    a,b=i["left"],i["right"]
    if a.schema.dtype=="int64":
        vals=[int(x)+int(y) for x,y in zip(a.data.flat,b.data.flat)]
        if any(not -(2**63)<=v<2**63 for v in vals):
            raise ValueError("int64 addition overflow")
        out=np.array(vals,dtype=np.int64).reshape(a.schema.shape)
    else:
        with np.errstate(over="raise",invalid="raise"):
            out=a.data+b.data
    return {"values":Value(a.schema,out)}

FLOAT_SCALAR=PortRule("value",("scalar",),("float64",))
FLOAT_ARRAY=PortRule("values",("array",),("float64",))
TRANSFORMS=(
    OperationSpec("array.literal","1",ArrayLiteralParams,(),(ANY_ARRAY,),literal_schema,literal),
    OperationSpec("scalar.convert","1",ConvertParams,(FLOAT_SCALAR,),(FLOAT_SCALAR,),scalar_convert_schema,scalar_convert),
    OperationSpec("array.convert","1",ConvertParams,(FLOAT_ARRAY,),(FLOAT_ARRAY,),array_convert_schema,array_convert),
    OperationSpec("array.cast","1",CastParams,(ARRAY_PORT,),(ARRAY_PORT,),cast_schema,cast),
    OperationSpec("array.align","1",AlignParams,(ANY_ARRAY,),(ANY_ARRAY,),align_schema,align),
    OperationSpec("array.add","1",Empty,(PortRule("left",("array",),("int64","float64")),PortRule("right",("array",),("int64","float64"))),(ARRAY_PORT,),binary_schema,add),
)


class ReshapeParams(Params):
    shape: list[int]=Field(min_length=1,max_length=2)
    axes: list[Axis]=Field(default_factory=list,max_length=2)
    discard_axes: bool=False
def reshape_schema(p,i):
    s=i.get("values")
    if s is None:return {"values":None}
    from math import prod
    if prod(p.shape)!=prod(s.shape):raise ValueError("reshape element count mismatch")
    if s.axes and (s.shape!=p.shape or [a.document() for a in s.axes]!=[a.document() for a in p.axes]) and not p.discard_axes:
        raise ValueError("explicit discard_axes required for coordinate change")
    return {"values":Schema.model_validate({**s.document(),"shape":p.shape,"axes":[a.document() for a in p.axes]})}
def reshape(p,i,seed):
    x=i["values"];s=reshape_schema(p,{"values":x.schema})["values"]
    return {"values":Value(s,x.data.reshape(p.shape))}

class ArraySelectParams(Params):
    indices: list[int]=Field(max_length=100000)
    @model_validator(mode="after")
    def check(self):
        if any(n<0 for n in self.indices) or len(set(self.indices))!=len(self.indices):raise ValueError("selection needs unique nonnegative indices")
        return self
def select_schema(p,i):
    s=i.get("values")
    if s is None:return {"values":None}
    if len(s.shape)!=1 or any(n>=s.shape[0] for n in p.indices):raise ValueError("rank-one selection bounds")
    axes=[a.document() if a.labels is None else {**a.document(),"labels":[a.labels[n] for n in p.indices]} for a in s.axes]
    return {"values":Schema.model_validate({**s.document(),"shape":[len(p.indices)],"axes":axes})}
def array_select(p,i,seed):
    x=i["values"];s=select_schema(p,{"values":x.schema})["values"]
    return {"values":Value(s,x.data[np.asarray(p.indices,dtype=np.int64)])}
TRANSFORMS=TRANSFORMS+(
    OperationSpec("array.reshape","1",ReshapeParams,(ANY_ARRAY,),(ANY_ARRAY,),reshape_schema,reshape),
    OperationSpec("array.select","1",ArraySelectParams,(ANY_ARRAY,),(ANY_ARRAY,),select_schema,array_select),
)
