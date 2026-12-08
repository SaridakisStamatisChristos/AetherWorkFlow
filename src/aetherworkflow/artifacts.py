"""Reviewed bounded codecs. Artifact semantic identity includes scientific metadata."""
import io
import math
import warnings
import numpy as np
import pyarrow as pa
from PIL import Image
from .canonical import canonical, loads, sha, digest
from .contracts import Schema, ArtifactRef

MAX_ARTIFACT = 64 * 1024 * 1024
MAX_INPUT = 32 * 1024 * 1024
MAX_PIXELS = 4_000_000
FORMATS = {"scalar":"json","diagnostic":"json","array":"npy","table":"arrow-ipc","image":"png","text":"utf8","raw":"raw"}
NUMERIC = {"int64":np.dtype("<i8"),"float64":np.dtype("<f8"),"bool":np.dtype("?")}

def _bound(data):
    if type(data) is not bytes or len(data)>MAX_ARTIFACT:
        raise ValueError("artifact byte limit")
    return data

def _scalar(value, schema):
    wanted = {"int64":int,"float64":float,"bool":bool}[schema.dtype]
    if type(value) is not wanted:
        raise ValueError("scalar exact dtype mismatch")
    if wanted is int and not -(2**63)<=value<2**63:
        raise ValueError("int64 overflow")
    if wanted is float and not math.isfinite(value):
        raise ValueError("nonfinite scalar")
    return value

def _array(value,schema):
    if not isinstance(value,np.ndarray) or value.dtype != NUMERIC[schema.dtype] or list(value.shape)!=schema.shape:
        raise ValueError("array dtype or shape mismatch")
    if value.dtype.kind=="f" and not np.isfinite(value).all():
        raise ValueError("nonfinite array")
    return value

def table_contract(table):
    if not isinstance(table,pa.Table):
        raise ValueError("expected Arrow table")
    return {"arrow_schema_sha256":sha(table.schema.serialize().to_pybytes()),"row_count":table.num_rows,"row_identity":"row_id"}

def _table(value,schema):
    if not isinstance(value,pa.Table) or value.num_rows>100000 or value.num_columns>128 or value.nbytes>MAX_ARTIFACT:
        raise ValueError("table bound")
    value.validate(full=True)
    if len(set(value.column_names)) != len(value.column_names):
        raise ValueError("duplicate table column")
    if any(not (pa.types.is_int64(f.type) or pa.types.is_float64(f.type) or pa.types.is_boolean(f.type) or pa.types.is_string(f.type)) for f in value.schema):
        raise ValueError("unsupported Arrow field type")
    if "row_id" not in value.column_names or not pa.types.is_int64(value["row_id"].type):
        raise ValueError("explicit int64 row_id required")
    ids=value["row_id"].to_pylist()
    if None in ids or len(set(ids))!=len(ids):
        raise ValueError("row_id must be unique and nonnull")
    if schema.null_policy=="forbid" and any(c.null_count for c in value.columns):
        raise ValueError("table null forbidden")
    for f,c in zip(value.schema,value.columns):
        if not f.nullable and c.null_count:
            raise ValueError("nonnull Arrow field has null")
        if pa.types.is_float64(f.type) and any(x is not None and not math.isfinite(x) for x in c.to_pylist()):
            raise ValueError("nonfinite table value")
    if any(schema.conventions.get(k)!=v for k,v in table_contract(value).items()):
        raise ValueError("table schema/row metadata mismatch")
    return value

def _image(data):
    with warnings.catch_warnings():
        warnings.simplefilter("error",Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(data),formats=["PNG"]) as img:
            if img.width*img.height>MAX_PIXELS or getattr(img,"n_frames",1)!=1:
                raise ValueError("image pixel/frame limit")
            img.verify()
        with Image.open(io.BytesIO(data),formats=["PNG"]) as img:
            img.load()
    return data

def encode(value,schema):
    kind=schema.kind
    if kind=="scalar":
        raw=canonical(_scalar(value,schema))
    elif kind=="diagnostic":
        raw=canonical(value)
    elif kind=="array":
        buffer=io.BytesIO()
        np.save(buffer,_array(value,schema),allow_pickle=False)
        raw=buffer.getvalue()
    elif kind=="table":
        value=_table(value,schema)
        buffer=pa.BufferOutputStream()
        with pa.ipc.new_file(buffer,value.schema,options=pa.ipc.IpcWriteOptions(compression=None)) as writer:
            writer.write_table(value)
        raw=buffer.getvalue().to_pybytes()
    elif kind=="text":
        if type(value) is not str:
            raise ValueError("text dtype mismatch")
        raw=value.encode("utf-8")
    elif kind=="image":
        raw=_image(_bound(value))
    elif kind=="raw":
        raw=value
    else:
        raise ValueError("unknown artifact kind")
    raw=_bound(raw)
    body={"digest":sha(raw),"size":len(raw),"schema":schema.document(),"format":FORMATS[kind]}
    ref=ArtifactRef(**body,semantic_digest=digest(body))
    return ref,raw

def decode(ref,raw):
    ref=ArtifactRef.model_validate(ref.document()) if isinstance(ref,ArtifactRef) else ArtifactRef.model_validate(ref)
    _bound(raw)
    if len(raw)!=ref.size or sha(raw)!=ref.digest:
        raise ValueError("artifact byte integrity failure")
    schema=ref.schema_
    if FORMATS[schema.kind]!=ref.format:
        raise ValueError("artifact encoding mismatch")
    if ref.format=="json":
        v=loads(raw)
        return _scalar(v,schema) if schema.kind=="scalar" else v
    if ref.format=="npy":
        f=io.BytesIO(raw)
        version=np.lib.format.read_magic(f)
        reader={(1,0):np.lib.format.read_array_header_1_0,(2,0):np.lib.format.read_array_header_2_0}.get(version)
        if reader is None:
            raise ValueError("unsupported npy header")
        shape,fortran,dtype=reader(f,max_header_size=10000)
        if list(shape)!=schema.shape or dtype!=NUMERIC[schema.dtype] or dtype.hasobject:
            raise ValueError("npy metadata mismatch")
        if math.prod(shape)*dtype.itemsize!=len(raw)-f.tell():
            raise ValueError("npy payload length mismatch")
        f.seek(0)
        return _array(np.load(f,allow_pickle=False,max_header_size=10000),schema)
    if ref.format=="arrow-ipc":
        from .arrow_guard import preflight
        preflight(raw)
        with pa.ipc.open_file(pa.BufferReader(raw)) as reader:
            if reader.num_record_batches>100000 or len(reader.schema)>128:
                raise ValueError("Arrow batch/column bound")
            if any(not (pa.types.is_int64(f.type) or pa.types.is_float64(f.type) or pa.types.is_boolean(f.type) or pa.types.is_string(f.type)) for f in reader.schema):
                raise ValueError("unsupported Arrow field type before batch decoding")
            batches=[]
            rows=0
            nbytes=0
            for i in range(reader.num_record_batches):
                b=reader.get_batch(i)
                rows+=b.num_rows
                nbytes+=b.nbytes
                if rows>100000 or nbytes>MAX_ARTIFACT:
                    raise ValueError("Arrow decoded limit")
                batches.append(b)
            return _table(pa.Table.from_batches(batches,schema=reader.schema),schema)
    if ref.format=="utf8":
        return raw.decode("utf-8")
    if ref.format=="png":
        return _image(raw)
    return raw
