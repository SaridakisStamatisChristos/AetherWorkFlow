"""Fixed explicit scalar fan-in, useful for typed aggregation and graph stress tests."""
import math
from .registry import Params,Empty,Value,PortRule,OperationSpec
from .contracts import schema_equal

NUMERIC=("int64","float64")
def _schema(p,i):
    concrete=[s for s in i.values() if s is not None]
    if not concrete:
        return {"value":None}
    first=concrete[0]
    if any(not schema_equal(first,s) for s in concrete[1:]):
        raise ValueError("scalar addition requires exact matching schemas")
    if first.quantity_kind=="absolute_temperature":
        raise ValueError("addition of absolute temperatures is not admitted")
    return {"value":first}

def _sum(p,i,seed):
    s=_schema(p,{k:v.schema for k,v in i.items()})["value"]
    data=[v.data for _,v in sorted(i.items())]
    value=sum(data) if s.dtype=="int64" else math.fsum(data)
    return {"value":Value(s,value)}

def _ports(names):
    return tuple(PortRule(n,("scalar",),NUMERIC) for n in names)
OUTPUT=(PortRule("value",("scalar",),NUMERIC),)
AGGREGATIONS=(
    OperationSpec("scalar.add","1",Empty,_ports(("left","right")),OUTPUT,_schema,_sum),
    OperationSpec("scalar.sum6","1",Empty,_ports(tuple("abcdef")),OUTPUT,_schema,_sum),
)
