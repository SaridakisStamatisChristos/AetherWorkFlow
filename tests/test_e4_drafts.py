from aetherworkflow.drafts import DraftStore
def test_recover_inert_invalid_parameter_draft(tmp_path):
    p={"graph_id":"draft","nodes":[{"parameters_json":"not json yet"}],"revision":None}
    a=DraftStore(tmp_path);i="a"*32;a.save(i,p)
    b=DraftStore(tmp_path)
    assert b.read(i)["project"]==p
    assert b.list()[0]["id"]==i
