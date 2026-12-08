import numpy as np,pyarrow as pa,pytest
from aetherworkflow.service import Workspace
from aetherworkflow.contracts import Schema
from aetherworkflow.artifacts import table_contract
from aetherworkflow.exports import artifact_export,write_export

def test_native_exact_export_and_no_clobber(tmp_path):
    ws=Workspace.open(tmp_path/"project")
    r=ws.store.put(np.array([1.,2.]),Schema(kind="array",dtype="float64",shape=[2]))
    p=tmp_path/"values.npy"
    result=artifact_export(ws.store,r.semantic_digest,p)
    assert result["sha256"]==r.digest and np.load(p,allow_pickle=False).tolist()==[1.,2.]
    with pytest.raises(FileExistsError):artifact_export(ws.store,r.semantic_digest,p)
    assert result["reference"]==r.document()

def test_explicit_csv_policy(tmp_path):
    ws=Workspace.open(tmp_path/"project")
    t=pa.table({"row_id":[9007199254740993,9007199254740994],"value":pa.array([None,3],type=pa.int64()),"text":["=1+1","literal"]})
    r=ws.store.put(t,Schema(kind="table",dtype="arrow",null_policy="explicit",conventions=table_contract(t)))
    p=tmp_path/"values.csv"
    with pytest.raises(ValueError):artifact_export(ws.store,r.semantic_digest,p,format="csv",null_token="NULL")
    assert not p.exists()
    result=artifact_export(ws.store,r.semantic_digest,p,format="csv",null_token="NULL",allow_formula_text=True)
    assert "9007199254740993,NULL,=1+1" in p.read_text()
    assert result["warning"] and result["reference"]==r.document()
