"""Explicit typed tables and bounded CSV. Nulls and row identities are not inferred."""
import csv,io,math,re
from typing import Any,Literal
import numpy as np
import pyarrow as pa
from pydantic import Field,model_validator
from .contracts import Contract,Schema,Axis,Identifier
from .registry import Params,Value,PortRule,OperationSpec
from .artifacts import table_contract
from .units import validate_unit

TYPES={"int64":pa.int64(),"float64":pa.float64(),"bool":pa.bool_(),"utf8":pa.string()}
TABLE=PortRule("table",("table",))
RAW=PortRule("raw",("raw",))
ARRAY=PortRule("values",("array",))

class Column(Contract):
    name: Identifier
    dtype: Literal["int64","float64","bool","utf8"]
    nullable: bool=False
    unit: str="1"
    quantity_kind: str="dimensionless"
    @model_validator(mode="after")
    def check(self):
        validate_unit(self.unit,self.quantity_kind)
        if self.dtype in ("bool","utf8") and self.unit!="1":raise ValueError("non-numeric unit")
        return self

class TableParams(Params):
    columns: list[Column]=Field(min_length=1,max_length=128)
    @model_validator(mode="after")
    def check(self):
        names=[c.name for c in self.columns]
        if len(set(names))!=len(names):raise ValueError("duplicate columns")
        ids=[c for c in self.columns if c.name=="row_id"]
        if not ids or ids[0].dtype!="int64" or ids[0].nullable or ids[0].unit!="1":raise ValueError("explicit nonnullable int64 row_id required")
        return self

class LiteralParams(TableParams):
    rows: list[list[Any]]=Field(max_length=100000)

class CSVParams(TableParams):
    null_token: str=Field(default="",max_length=64)
    delimiter: Literal[",",";","\t"]=","

def _schema_for(table,previous=None):
    conventions=dict(previous.conventions) if previous else {}
    conventions.update(table_contract(table))
    return Schema(kind="table",dtype="arrow",null_policy="explicit",conventions=conventions)

def _table_value(table,previous=None):
    return {"table":Value(_schema_for(table,previous),table)}

def _validate_exact(x,c):
    if x is None:
        if not c.nullable:raise ValueError("null in nonnullable column "+c.name)
        return x
    typ={"int64":int,"float64":float,"bool":bool,"utf8":str}[c.dtype]
    if type(x) is not typ:raise ValueError("exact type mismatch in "+c.name)
    if typ is int and not -(2**63)<=x<2**63:raise ValueError("int64 overflow")
    if typ is float and not math.isfinite(x):raise ValueError("nonfinite float")
    return x

def _construct(columns,rows):
    vals=[[] for c in columns]
    for index,row in enumerate(rows):
        if index>=100000:raise ValueError("CSV/table row limit")
        if len(row)!=len(columns):raise ValueError("row width mismatch")
        for j,c in enumerate(columns):vals[j].append(_validate_exact(row[j],c))
    fields=[pa.field(c.name,TYPES[c.dtype],nullable=c.nullable,metadata={b"unit":c.unit.encode(),b"quantity_kind":c.quantity_kind.encode()}) for c in columns]
    table=pa.Table.from_arrays([pa.array(v,type=f.type) for v,f in zip(vals,fields)],schema=pa.schema(fields))
    return _table_value(table)

def _parse(x,c,null_token):
    if x==null_token and c.nullable:return None
    if c.dtype=="utf8":return x
    if c.dtype=="int64":
        if not re.fullmatch(r"[+-]?[0-9]{1,20}",x):raise ValueError("invalid int64 CSV token")
        return int(x)
    if c.dtype=="float64":
        if not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?",x):raise ValueError("invalid float64 CSV token")
        return float(x)
    if x not in ("true","false"):raise ValueError("bool token must be true or false")
    return x=="true"

def unknown_table(p,i):return {"table":None}
def literal(p,i,seed):return _construct(p.columns,p.rows)
def csv_import(p,i,seed):
    text=i["raw"].data.decode("utf-8",errors="strict")
    reader=csv.reader(io.StringIO(text,newline=""),delimiter=p.delimiter,strict=True)
    if next(reader,None)!=[c.name for c in p.columns]:raise ValueError("CSV header differs from declaration")
    def rows():
        for row in reader:
            if len(row)!=len(p.columns):raise ValueError("CSV width mismatch")
            yield [_parse(x,c,p.null_token) for x,c in zip(row,p.columns)]
    return _construct(p.columns,rows())

class SelectParams(Params):
    row_ids: list[int]=Field(max_length=100000)
    @model_validator(mode="after")
    def check(self):
        if len(set(self.row_ids))!=len(self.row_ids):raise ValueError("duplicate selection IDs")
        return self

def select(p,i,seed):
    x=i["table"];ids=x.data["row_id"].to_pylist();wanted=set(p.row_ids)
    if not wanted<=set(ids):raise ValueError("unknown row ID")
    return _table_value(x.data.filter(pa.array([v in wanted for v in ids])),x.schema)

class FilterParams(Params):
    column: Identifier
    predicate: Literal["eq","ne","lt","le","gt","ge","is_null","not_null"]
    value: Any=None
    nulls: Literal["exclude","include","error"]="exclude"

def filter_rows(p,i,seed):
    import operator
    x=i["table"]
    if p.column not in x.data.column_names:raise ValueError("unknown column")
    arr=x.data[p.column];vals=arr.to_pylist()
    if p.predicate in ("is_null","not_null"):
        if p.value is not None:raise ValueError("null predicate takes no value")
        mask=[(v is None)==(p.predicate=="is_null") for v in vals]
    else:
        dtype=next((k for k,t in TYPES.items() if t==arr.type),None)
        _validate_exact(p.value,Column(name=p.column,dtype=dtype))
        op={"eq":operator.eq,"ne":operator.ne,"lt":operator.lt,"le":operator.le,"gt":operator.gt,"ge":operator.ge}[p.predicate]
        if p.nulls=="error" and None in vals:raise ValueError("filter encountered null")
        mask=[p.nulls=="include" if v is None else op(v,p.value) for v in vals]
    return _table_value(x.data.filter(pa.array(mask,type=pa.bool_())),x.schema)

class ProjectParams(Params):
    columns: list[Identifier]=Field(min_length=1,max_length=128)
    @model_validator(mode="after")
    def check(self):
        if "row_id" not in self.columns or len(set(self.columns))!=len(self.columns):raise ValueError("projection requires unique columns including row_id")
        return self

def project(p,i,seed):
    x=i["table"]
    return _table_value(x.data.select(p.columns),x.schema)

class ExtractParams(Params):
    column: Identifier

def unknown_array(p,i):return {"values":None}
def extract(p,i,seed):
    x=i["table"];arr=x.data[p.column]
    if arr.null_count:raise ValueError("explicit null resolution required before numeric extraction")
    dtype=next((k for k,t in TYPES.items() if t==arr.type and k!="utf8"),None)
    if dtype is None:raise ValueError("numeric/boolean column required")
    meta=x.data.schema.field(p.column).metadata or {}
    unit=meta.get(b"unit",b"1").decode();kind=meta.get(b"quantity_kind",b"dimensionless").decode()
    schema=Schema(kind="array",dtype=dtype,shape=[len(arr)],unit=unit,quantity_kind=kind,axes=[Axis(name="row_id",labels=x.data["row_id"].to_pylist())])
    return {"values":Value(schema,np.array(arr.to_pylist(),dtype=dtype))}

TABLE_OPS=(
    OperationSpec("table.literal","1",LiteralParams,(),(TABLE,),unknown_table,literal),
    OperationSpec("table.csv","1",CSVParams,(RAW,),(TABLE,),unknown_table,csv_import),
    OperationSpec("table.select","1",SelectParams,(TABLE,),(TABLE,),unknown_table,select),
    OperationSpec("table.filter","1",FilterParams,(TABLE,),(TABLE,),unknown_table,filter_rows),
    OperationSpec("table.project","1",ProjectParams,(TABLE,),(TABLE,),unknown_table,project),
    OperationSpec("table.extract","1",ExtractParams,(TABLE,),(ARRAY,),unknown_array,extract),
)
