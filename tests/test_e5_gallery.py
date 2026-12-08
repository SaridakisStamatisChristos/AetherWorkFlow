import pytest
from aetherworkflow.service import Workspace
from aetherworkflow.gallery import build,listing
from aetherworkflow.planner import Settings

def test_all_editable_gallery_entries(tmp_path):
    ws=Workspace.open(tmp_path)
    assert len(listing())==18
    for entry in listing():
        id=entry["id"];wf,layout=build(id,ws.store)
        assert wf.graph_id==id and wf.nodes and wf.targets
        revision=ws.save(wf,layout)
        if id=="EX14":
            with pytest.raises(ValueError):ws.compile(revision.id)
        else:
            plan=ws.compile(revision.id,settings=Settings(cache="off",workers=1),root_seed=2026)
            assert plan.targets
