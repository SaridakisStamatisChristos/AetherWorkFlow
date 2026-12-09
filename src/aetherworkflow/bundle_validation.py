"""Cross-document consistency for unsigned, inert evidence. No operation invocation."""
from .canonical import canonical
from .contracts import ArtifactRef,Schema,schema_equal
from .store import IntegrityError
from .ledger import SUCCESS,TERMINAL

def require(condition,message):
    if not condition:raise IntegrityError(message)

def verify_run(wf,plan,run,origins):
    body=plan.body;selection=body["selection"];order=selection["order"]
    require(body["graph"]==wf.semantic_document(),"plan graph differs from workflow")
    require(len(order)==len(set(order)) and set(order)==set(run["nodes"]),"invalid logical closure")
    pos={n:i for i,n in enumerate(order)}
    declared={n.id for n in wf.nodes}
    require(set(order)<=declared,"unknown selected node")
    bindings=selection["bindings"]
    actual={(e.from_node,e.from_port,e.to_node,e.to_port) for e in wf.edges if e.to_node in pos}
    selected={(e["from_node"],e["from_port"],e["to_node"],e["to_port"]) for e in bindings}
    require(actual==selected and len(selected)==len(bindings),"selected bindings differ from graph")
    require(all(a in pos and b in pos and pos[a]<pos[b] for a,p,b,q in selected),"invalid selected dependency order")
    schemas=body["output_schemas"]
    require(set(schemas)==set(order),"output contract closure mismatch")
    attempts={}
    by_node={n:[] for n in order}
    for a in run["attempts"]:
        aid=a["id"];n=a["node_id"]
        require(aid not in attempts and a["run_id"]==run["id"] and n in pos,"invalid attempt identity")
        require(a["status"] in {"running","succeeded","failed","cancelled","interrupted","timed_out","resource_refused"},"invalid attempt status")
        attempts[aid]=a;by_node[n].append(a)
    starts={};ends={}
    for e in run["events"]:
        aid=e["attempt"];n=e["node"]
        require(n is None or n in pos,"event refers to unknown logical node")
        if aid is not None:
            require(aid in attempts and attempts[aid]["node_id"]==n,"event refers to unknown attempt")
        k=e["kind"]
        if k=="attempt_started":
            require(aid is not None and aid not in starts,"duplicate attempt start")
            starts[aid]=e["seq"]
        elif k in {"attempt_succeeded","attempt_failed","attempt_cancelled","attempt_interrupted","attempt_timed_out","attempt_resource_refused","attempt_retryable_failed"}:
            require(aid in starts and aid not in ends and starts[aid]<e["seq"],"duplicate or unordered terminal attempt event")
            ends[aid]="failed" if k=="attempt_retryable_failed" else k.removeprefix("attempt_")
    require(set(starts)==set(attempts),"attempt start inventory mismatch")
    for aid,a in attempts.items():
        require(ends.get(aid)==(None if a["status"]=="running" else a["status"]),"attempt terminal event mismatch")
    used_origins=set()
    for n in order:
        node=run["nodes"][n];state=node["state"];out=node["outputs"];inp=node["inputs"]
        require(state in TERMINAL|{"pending","ready","running"},"unknown logical state")
        successful=[a for a in by_node[n] if a["status"]=="succeeded"]
        if state in SUCCESS:
            require(set(out)==set(schemas[n]),"successful node output set mismatch")
            for p,d in out.items():
                ref=ArtifactRef.model_validate(d);expected=schemas[n][p]
                if expected is not None:
                    require(schema_equal(ref.schema_,Schema.model_validate(expected)),"output scientific schema differs from frozen plan")
            expected_inputs=dict(body["external_inputs"].get(n,{}))
            for a,p,b,q in selected:
                if b==n:
                    up=run["nodes"][a]
                    require(up["state"] in SUCCESS and p in up["outputs"],"successful node has unresolved dependency")
                    expected_inputs[q]=up["outputs"][p]
            require(canonical(inp)==canonical(expected_inputs),"committed input lineage differs from bindings")
        else:
            require(not out,"non-successful node has committed outputs")
        if state=="succeeded":
            require(len(successful)==1 and node["cache_origin"] is None,"logical success lacks exactly one committed attempt")
            require(successful[0]["seed"]==node["seed"],"attempt seed differs")
        elif state=="cached":
            require(not by_node[n],"cache hit contains execution attempts")
            origin=node["cache_origin"];require(isinstance(origin,dict),"missing cache origin")
            aid=origin["attempt_id"];used_origins.add(aid);e=origins.get(aid)
            require(isinstance(e,dict) and e["origin"]==origin,"cache origin evidence missing")
            a=e["attempt"];old=e["node"]
            require(a["id"]==aid and a["run_id"]==origin["run_id"] and a["node_id"]==origin["node_id"] and a["status"]=="succeeded" and old["state"]=="succeeded","cache origin is not a successful attempt")
            require(canonical(old["outputs"])==canonical(out) and canonical(old["inputs"])==canonical(inp) and old["seed"]==node["seed"],"cache origin scientific identity mismatch")
        else:
            require(not successful and node["cache_origin"] is None,"non-successful logical node has success evidence")
    require(set(origins)==used_origins,"unused or missing cache origin evidence")
    targets=selection["targets"]
    require(bool(targets),"no selected outputs")
    for t in targets:
        require(t["node"] in pos and t["port"] in schemas[t["node"]],"unknown selected output")
    status=run["status"]
    if status not in {"queued","running"}:
        require(all(n["state"] in TERMINAL for n in run["nodes"].values()),"terminal run has unresolved logical state")
    ok=[run["nodes"][t["node"]]["state"] in SUCCESS for t in targets]
    if status=="succeeded":require(all(ok) and all(n["state"] in SUCCESS for n in run["nodes"].values()),"false run success")
    elif status=="partial_failed":require(any(ok) and not all(ok),"false partial failure")
    elif status=="failed":require(not any(ok),"failed run contains successful target")
    else:require(status in {"queued","running","cancelled","interrupted"},"unknown run status")
