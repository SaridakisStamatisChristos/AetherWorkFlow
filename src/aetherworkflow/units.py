"""Explicit admitted scientific unit conventions; no graph-defined unit registry."""
from functools import lru_cache

UNITS={
    "1":"dimensionless","m":"length","cm":"length","mm":"length","km":"length",
    "s":"time","ms":"time","min":"time","Hz":"frequency",
    "K":"absolute_temperature","degC":"absolute_temperature",
    "delta_K":"delta_temperature","delta_degC":"delta_temperature",
    "rad":"angle","deg":"angle","kg":"mass","g":"mass",
    "m*s":"integral_length_time","1*s":"integral_dimensionless_time"
}

def validate_unit(unit,quantity_kind):
    if UNITS.get(unit)!=quantity_kind:
        raise ValueError(f"unsupported unit/quantity kind: {unit}/{quantity_kind}")

@lru_cache(maxsize=1)
def _registry():
    import pint
    return pint.UnitRegistry()

def conversion(value,source,target,quantity_kind):
    validate_unit(source,quantity_kind)
    validate_unit(target,quantity_kind)
    if source==target:
        return value
    if quantity_kind=="delta_temperature":
        return value
    reg=_registry()
    return reg.Quantity(value,source).to(target).magnitude

def validate_schema(schema):
    if schema.kind in ("scalar","array"):
        validate_unit(schema.unit,schema.quantity_kind)
        for axis in schema.axes:
            if axis.unit not in UNITS:
                raise ValueError("unsupported axis unit")
    return schema
