import numpy as np
import pyarrow as pa
import pytest
import io
from PIL import Image
from aetherworkflow.artifacts import encode,decode,table_contract
from aetherworkflow.contracts import Schema,Axis

def test_exact_scalar_and_units():
    n=9007199254740993
    s=Schema(kind="scalar",dtype="int64")
    r,b=encode(n,s)
    assert decode(r,b)==n
    t=Schema(kind="scalar",dtype="int64",unit="m",quantity_kind="length")
    q,c=encode(n,t)
    assert b==c and q.digest==r.digest and q.semantic_digest!=r.semantic_digest
    with pytest.raises(ValueError):
        decode(r,b[:-1]+b"0")
    with pytest.raises(ValueError):
        encode(True,s)

def test_array():
    a=np.array([[1.,2.],[3.,4.]])
    s=Schema(kind="array",dtype="float64",shape=[2,2],axes=[Axis(name="row",labels=["a","b"]),Axis(name="col",labels=[1,2])])
    r,b=encode(a,s)
    assert np.array_equal(decode(r,b),a)
    with pytest.raises(ValueError):
        encode(a.astype(object),s)
    with pytest.raises(ValueError):
        encode(np.array([[np.nan,2.],[3.,4.]]),s)

def test_arrow_exact():
    a=pa.table({"row_id":pa.array([1,9007199254740993],type=pa.int64()),"value":pa.array([None,40],type=pa.int64()),"text":["=1+1","Δ"]})
    s=Schema(kind="table",dtype="arrow",null_policy="explicit",conventions=table_contract(a))
    r,b=encode(a,s)
    assert decode(r,b).equals(a,check_metadata=True)

def test_image():
    f=io.BytesIO()
    Image.new("RGB",(2,2)).save(f,format="PNG")
    r,b=encode(f.getvalue(),Schema(kind="image",dtype="png"))
    assert decode(r,b)==b
    with pytest.raises(Exception):
        encode(b"not an image",Schema(kind="image",dtype="png"))
