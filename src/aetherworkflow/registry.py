"""Immutable reviewed operation registry. Project strings only select fixed IDs."""
from dataclasses import dataclass
from types import MappingProxyType
from pathlib import Path
from typing import Callable, Any, Literal
import inspect
import numpy as np
from pydantic import Field,model_validator
from .contracts import Contract,Schema,Axis,Node,ArtifactRef,schema_equal
from .canonical import canonical,digest,sha
from .units import validate_schema,validate_unit
from .artifacts import encode,decode

class Params(Contract):
    pass

class Empty(Params):
    pass

class TextParams(Params):
    value: str=Field(max_length=65536)

class IdentityParams(Params):
    value: str|None=Field(default=None,max_length=65536)

class ScalarParams(Params):
    value: int|float|bool
    dtype: Literal["int64","float64","bool"]="int64"
    unit: str="1"
    quantity_kind: str="dimensionless"
    @model_validator(mode="after")
    def valid(self):
        if type(self.value) is not {"int64":int,"float64":float,"bool":bool}[self.dtype]:
            raise ValueError("literal exact dtype mismatch")
        if self.dtype=="int64" and not -(2**63)<=self.value<2**63:
            raise ValueError("int64 overflow")
        validate_unit(self.unit,self.quantity_kind)
        return self

class LinspaceParams(Params):
    start: float
    stop: float
    count: int=Field(ge=1,le=1_000_000)
    unit: str="1"
    quantity_kind: str="dimensionless"
    axis_name: str|None=None
    @model_validator(mode="after")
    def valid(self):
        validate_unit(self.unit,self.quantity_kind)
        if self.axis_name is not None:
            Axis(name=self.axis_name)
        return self

class ScaleParams(Params):
    factor: int|float
    @model_validator(mode="after")
    def valid(self):
        canonical(self.document())
        if type(self.factor) not in (int,float):
            raise ValueError("factor must be numeric")
        return self

@dataclass(frozen=True)
class Value:
    schema: Schema
    data: Any
    reference: ArtifactRef|None=None
    raw: bytes|None=None

@dataclass(frozen=True)
class PortRule:
    name: str
    kinds: tuple[str,...]
    dtypes: tuple[str,...]=()
    optional: bool=False
    external: bool=False
    def accept(self,schema):
        validate_schema(schema)
        if schema.kind not in self.kinds or (self.dtypes and schema.dtype not in self.dtypes):
            raise ValueError(f"port {self.name}: incompatible kind/dtype {schema.kind}/{schema.dtype}")
    def document(self):
        return {"name":self.name,"kinds":list(self.kinds),"dtypes":list(self.dtypes),"optional":self.optional,"external":self.external}

@dataclass(frozen=True)
class OperationSpec:
    id: str
    version: str
    params: type[Params]
    inputs: tuple[PortRule,...]
    outputs: tuple[PortRule,...]
    infer: Callable
    compute: Callable
    seed_policy: Literal["none","required"]="none"
    pure: bool=True
    estimate_seconds: float=0.01
    @property
    def implementation_fingerprint(self):
        modules={Path(__file__),Path(inspect.getsourcefile(self.compute)),Path(inspect.getsourcefile(self.infer))}
        return digest({"id":self.id,"version":self.version,"files":sorted(sha(p.read_bytes()) for p in modules)})
    def document(self):
        return {"id":self.id,"version":self.version,"implementation_fingerprint":self.implementation_fingerprint,
                "parameters":self.params.model_json_schema(),"inputs":[p.document() for p in self.inputs],
                "outputs":[p.document() for p in self.outputs],"purity":"pure" if self.pure else "untracked",
                "seed_policy":self.seed_policy,"estimate_seconds":self.estimate_seconds}

def _schema_scalar(p,inputs):
    return {"value":Schema(kind="scalar",dtype=p.dtype,unit=p.unit,quantity_kind=p.quantity_kind)}
def _scalar(p,inputs,seed):
    return {"value":Value(_schema_scalar(p,{})["value"],p.value)}

TEXT=Schema(kind="text",dtype="utf8")
def _schema_text(p,inputs):
    return {"value":TEXT}
def _text(p,inputs,seed):
    return {"value":Value(TEXT,p.value)}
def _identity(p,inputs,seed):
    return {"value":Value(TEXT,p.value if p.value is not None else inputs["value"].data)}

def _schema_linspace(p,inputs):
    return {"values":Schema(kind="array",dtype="float64",shape=[p.count],unit=p.unit,quantity_kind=p.quantity_kind,axes=[] if p.axis_name is None else [Axis(name=p.axis_name)])}
def _linspace(p,inputs,seed):
    return {"values":Value(_schema_linspace(p,{})["values"],np.linspace(p.start,p.stop,p.count,dtype=np.float64))}

def _schema_scale(p,inputs):
    s=inputs.get("values")
    if s is not None:
        if s.quantity_kind=="absolute_temperature" and p.factor!=1:
            raise ValueError("scaling absolute temperature not admitted")
        if s.dtype=="int64" and type(p.factor) is not int:
            raise ValueError("integer scaling requires integer factor")
        if s.dtype=="float64" and type(p.factor) is int and abs(p.factor)>2**53:
            raise ValueError("integer factor not exactly admitted for float64")
    return {"values":s}

def _scale(p,inputs,seed):
    x=inputs["values"]
    a=x.data
    if a.dtype==np.dtype("int64"):
        if not -(2**63)<=p.factor<2**63:
            raise ValueError("factor outside int64")
        if a.size:
            lo=int(a.min())*p.factor
            hi=int(a.max())*p.factor
            if min(lo,hi)<-(2**63) or max(lo,hi)>=2**63:
                raise ValueError("int64 scaling overflow")
        out=a*np.int64(p.factor)
    else:
        with np.errstate(over="raise",invalid="raise"):
            out=a*p.factor
    return {"values":Value(x.schema,out)}

TEXT_PORT=PortRule("value",("text",),("utf8",))
SCALAR_PORT=PortRule("value",("scalar",),("int64","float64","bool"))
ARRAY_PORT=PortRule("values",("array",),("int64","float64"))

class ArtifactSourceParams(Params):
    ref: ArtifactRef

def _source_schema(p,inputs):
    return {"artifact":p.ref.schema_}

def _source(p,inputs,seed):
    v=inputs["artifact"]
    if v.reference!=p.ref or v.raw is None:
        raise ValueError("external source identity mismatch")
    return {"artifact":v}

ARTIFACT_KINDS=("scalar","array","table","diagnostic","image","text","raw")
CORE=(
    OperationSpec("artifact.source","1",ArtifactSourceParams,(PortRule("artifact",ARTIFACT_KINDS,external=True),),(PortRule("artifact",ARTIFACT_KINDS),),_source_schema,_source),
    OperationSpec("diagnostic.identity","1",IdentityParams,(PortRule("value",("text",),("utf8",),True),),(TEXT_PORT,),_schema_text,_identity),
    OperationSpec("text.literal","1",TextParams,(),(TEXT_PORT,),_schema_text,_text),
    OperationSpec("scalar.literal","1",ScalarParams,(),(SCALAR_PORT,),_schema_scalar,_scalar),
    OperationSpec("array.linspace","1",LinspaceParams,(),(ARRAY_PORT,),_schema_linspace,_linspace),
    OperationSpec("array.scale","1",ScaleParams,(ARRAY_PORT,),(ARRAY_PORT,),_schema_scale,_scale),
)

def build_registry(specs):
    registry={}
    for spec in specs:
        if spec.id in registry:
            raise ValueError("duplicate registered operation")
        if len(spec.inputs)>32 or len(spec.outputs)>32 or len({p.name for p in spec.inputs})!=len(spec.inputs) or len({p.name for p in spec.outputs})!=len(spec.outputs):
            raise ValueError("invalid registered port declaration")
        registry[spec.id]=spec
    return MappingProxyType(registry)

from .transforms import TRANSFORMS
from .aggregation import AGGREGATIONS
from .seeded import SEEDED
from .tables import TABLE_OPS
from .science import MATH_OPS
from .analysis_nodes import ANALYSIS_OPS
REGISTRY=build_registry(CORE+TRANSFORMS+AGGREGATIONS+SEEDED+TABLE_OPS+MATH_OPS+ANALYSIS_OPS)

def resolve(node):
    spec=REGISTRY.get(node.operation_id)
    if spec is None or spec.version!=node.version:
        raise ValueError("unsupported operation/version: "+node.operation_id+"@"+node.version)
    return spec,spec.params.model_validate(node.parameters)

def inventory():
    return [REGISTRY[k].document() for k in sorted(REGISTRY)]

def required_inputs(spec,params,include_external=False):
    if spec.id=="diagnostic.identity":
        return set() if params.value is not None else {"value"}
    return {p.name for p in spec.inputs if not p.optional and (include_external or not p.external)}

def infer_outputs(spec,params,inputs,*,complete=False):
    ports={p.name:p for p in spec.inputs}
    if set(inputs)-set(ports):
        raise ValueError("unknown input port")
    for k,s in inputs.items():
        if s is not None:
            ports[k].accept(s)
    if spec.id=="diagnostic.identity" and params.value is not None and "value" in inputs:
        raise ValueError("input and parameter both assigned")
    if complete and required_inputs(spec,params,include_external=True)-set(inputs):
        raise ValueError("missing required input")
    out=spec.infer(params,inputs)
    if set(out)!={p.name for p in spec.outputs}:
        raise ValueError("operation inference contract violated")
    for p in spec.outputs:
        if out[p.name] is not None:
            p.accept(out[p.name])
    return out

def _value_bytes(v):
    if v.reference is None and v.raw is None:
        return encode(v.data,v.schema)
    if v.reference is None or v.raw is None or not schema_equal(v.reference.schema_,v.schema):
        raise ValueError("inconsistent exact artifact value")
    decode(v.reference,v.raw)
    return v.reference,v.raw

def invoke_spec(spec,params,inputs,seed=None):
    if spec.seed_policy=="required" and seed is None:
        raise ValueError("effective seed required")
    if spec.seed_policy=="none" and seed is not None:
        raise ValueError("unexpected seed")
    expected=infer_outputs(spec,params,{k:v.schema for k,v in inputs.items()},complete=True)
    verified={}
    for k,v in inputs.items():
        ref,raw=_value_bytes(v)
        verified[k]=Value(v.schema,decode(ref,raw),ref,raw)
    values=spec.compute(params,verified,seed)
    if set(values)!=set(expected):
        raise ValueError("output port set mismatch")
    result={}
    for p in spec.outputs:
        v=values[p.name]
        if not isinstance(v,Value):
            raise ValueError("invalid operation result")
        p.accept(v.schema)
        if expected[p.name] is not None and not schema_equal(expected[p.name],v.schema):
            raise ValueError("output schema mismatch")
        result[p.name]=_value_bytes(v)
    return result

def invoke(node,inputs,seed=None):
    spec,params=resolve(node)
    return invoke_spec(spec,params,inputs,seed)
