"""Reviewed seeded sources; deterministic streams depend on logical identity."""
from pydantic import Field,model_validator
from .registry import Params,Value,OperationSpec,ARRAY_PORT
from .contracts import Schema
from .units import validate_unit
from .seeds import generator

class NormalParams(Params):
    count: int=Field(ge=1,le=1_000_000)
    mean: float=0.0
    std: float=Field(default=1.0,ge=0)
    unit: str="1"
    quantity_kind: str="dimensionless"
    @model_validator(mode="after")
    def valid(self):
        validate_unit(self.unit,self.quantity_kind)
        return self

def normal_schema(p,i):
    return {"values":Schema(kind="array",dtype="float64",shape=[p.count],unit=p.unit,quantity_kind=p.quantity_kind)}
def normal(p,i,seed):
    return {"values":Value(normal_schema(p,i)["values"],generator(seed).normal(p.mean,p.std,p.count))}
SEEDED=(OperationSpec("random.normal","1",NormalParams,(),(ARRAY_PORT,),normal_schema,normal,seed_policy="required"),)


class UniformParams(Params):
    count: int=Field(ge=1,le=1_000_000)
    low: float=0.0
    high: float=1.0
    unit: str="1"
    quantity_kind: str="dimensionless"
    @model_validator(mode="after")
    def valid(self):
        import math
        validate_unit(self.unit,self.quantity_kind)
        if not self.low<self.high or not math.isfinite(self.high-self.low):
            raise ValueError("invalid uniform interval")
        return self
def uniform(p,i,seed):
    return {"values":Value(normal_schema(p,i)["values"],generator(seed).uniform(p.low,p.high,p.count))}
SEEDED=SEEDED+(OperationSpec("random.uniform","1",UniformParams,(),(ARRAY_PORT,),normal_schema,uniform,seed_policy="required"),)
