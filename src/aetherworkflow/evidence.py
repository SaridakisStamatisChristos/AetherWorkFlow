"""Read-only comparison, verified lineage and escaped standalone reports."""
import base64,html,math
from fractions import Fraction
import numpy as np
import pyarrow as pa
from .canonical import canonical
from .contracts import ArtifactRef,schema_equal
from .ledger import SUCCESS
from .store import IntegrityError

def _tolerances(atol,rtol):
    if any(type(t) not in (int,float) or not math.isfinite(t) or t<0 for t in (atol,rtol)):
        raise ValueError("finite nonnegative tolerances required")
def _numeric_match(a,b,atol,rtol):
    error=abs(a-b);limit=atol+rtol*abs(b)
    if math.isfinite(error) and math.isfinite(limit):return error<=limit,error
    aa,bb=Fraction.from_float(a),Fraction.from_float(b)
    err=abs(aa-bb)
    return err<=Fraction.from_float(float(atol))+Fraction.from_float(float(rtol))*abs(bb),error

def compare_refs(store,left,right,*,atol=0.0,rtol=0.0):
    _tolerances(atol,rtol)
    a=ArtifactRef.model_validate(left.document() if isinstance(left,ArtifactRef) else left)
    b=ArtifactRef.model_validate(right.document() if isinstance(right,ArtifactRef) else right)
    x,y=store.read(a),store.read(b)
    result={"actual":a.document(),"reference":b.document(),"raw_digest_equal":a.digest==b.digest,
            "semantic_digest_equal":a.semantic_digest==b.semantic_digest,"atol":atol,"rtol":rtol,
            "reference_side":"right","status":"equal","mismatch_count":0,"examples":[],"max_abs_error":None}
    # A scientific chart compares its underlying typed data, not pixel resemblance.
    if a.schema_.kind==b.schema_.kind=="image":
        ac,bc=a.schema_.conventions,b.schema_.conventions
        if "source_semantic_digest" in ac or "source_semantic_digest" in bc:
            if "source_semantic_digest" not in ac or "source_semantic_digest" not in bc or canonical({k:v for k,v in ac.items() if k!="source_semantic_digest"})!=canonical({k:v for k,v in bc.items() if k!="source_semantic_digest"}):
                result.update(status="incomparable",reason="chart specification or source convention differs");return result
            ar=store.ref(ac["source_semantic_digest"]);br=store.ref(bc["source_semantic_digest"])
            if ar.schema_.kind!="array" or br.schema_.kind!="array":raise IntegrityError("chart source must be a numeric array")
            nested=compare_refs(store,ar,br,atol=atol,rtol=rtol)
            result.update(status=nested["status"],mismatch_count=nested["mismatch_count"],max_abs_error=nested["max_abs_error"],chart_source_comparison=nested,comparison_basis="underlying typed numeric artifacts; image byte identity reported separately")
            return result
    if not schema_equal(a.schema_,b.schema_):
        result.update(status="incomparable",reason="scientific schema differs",schema_fields=[k for k in a.schema_.document() if canonical(a.schema_.document()[k])!=canonical(b.schema_.document()[k])])
        return result
    max_error=0.;float_seen=False;mask_mismatch=0
    def check(v,w,pos,is_float=False):
        nonlocal max_error,float_seen,mask_mismatch
        if v is None or w is None:
            ok=v is None and w is None
            if not ok:mask_mismatch+=1
        elif is_float:
            ok,error=_numeric_match(float(v),float(w),atol,rtol)
            float_seen=True;max_error=max(max_error,error)
        else:
            ok=type(v) is type(w) and v==w
        if not ok:
            result["mismatch_count"]+=1
            if len(result["examples"])<20:result["examples"].append({"position":pos,"actual":v,"reference":w})
    s=a.schema_
    if s.kind=="scalar":check(x,y,[],s.dtype=="float64")
    elif s.kind=="array":
        for idx in np.ndindex(x.shape):check(x[idx].item(),y[idx].item(),list(idx),s.dtype=="float64")
    elif s.kind=="table":
        if not x.schema.equals(y.schema,check_metadata=True):
            result.update(status="incomparable",reason="Arrow schema differs");return result
        for field in x.schema:
            for j,(v,w) in enumerate(zip(x[field.name].to_pylist(),y[field.name].to_pylist())):
                check(v,w,[j,field.name],pa.types.is_float64(field.type))
    else:
        if a.digest!=b.digest:result["mismatch_count"]=1
    result["max_abs_error"]=max_error if float_seen and math.isfinite(max_error) else None
    result["absolute_error_overflow"]=float_seen and not math.isfinite(max_error)
    result["missing_mask_mismatch_count"]=mask_mismatch
    if result["mismatch_count"]:result["status"]="different"
    return result

def compare_runs(store,left,right,pairs=None,*,atol=0.0,rtol=0.0):
    _tolerances(atol,rtol)
    a,b=left.document(),right.document()
    if pairs is None:
        targets=sorted({(t["node"],t["port"]) for r in (a,b) for t in r["plan"]["body"]["selection"]["targets"]})
        pairs=[{"actual":{"node":n,"port":p},"reference":{"node":n,"port":p}} for n,p in targets]
    if not isinstance(pairs,list) or not 1<=len(pairs)<=1000:raise ValueError("comparison requires bounded explicit pairs")
    outputs=[]
    for pair in pairs:
        from .contracts import OutputRef
        x=OutputRef.model_validate(pair["actual"]);y=OutputRef.model_validate(pair["reference"])
        try:
            u=left.output(x.node,x.port);v=right.output(y.node,y.port)
        except ValueError:
            result={"status":"unavailable","reason":"one or both selected outputs not committed"}
        else:result=compare_refs(store,u,v,atol=atol,rtol=rtol)
        outputs.append({"actual_port":x.document(),"reference_port":y.document(),**result})
    statuses={r["status"] for r in outputs}
    environment_equal=a["plan"]["body"]["environment_fingerprint"]==b["plan"]["body"]["environment_fingerprint"]
    return {"actual_run":left.id,"reference_run":right.id,"actual_status":left.status,"reference_status":right.status,
            "environment_equal":environment_equal,"plan_equal":a["plan_id"]==b["plan_id"],"status":"incomparable" if statuses&{"incomparable","unavailable"} else ("different" if "different" in statuses else "equal"),
            "outputs":outputs,"warning":"environment differs; numeric agreement is not identical provenance" if not environment_equal else None}

def lineage(store,record,node,port):
    data=record.document();plan=data["plan"]["body"];states=data["nodes"]
    record.output(node,port)
    graph_nodes={n["id"]:n for n in plan["graph"]["nodes"]}
    incoming={}
    for e in plan["selection"]["bindings"]:incoming.setdefault(e["to_node"],[]).append(e)
    todo=[node];seen=set();edges=[];nodes=[]
    while todo:
        n=todo.pop()
        if n in seen:continue
        seen.add(n);state=states[n]
        if state["state"] not in SUCCESS:raise IntegrityError("successful lineage contains uncommitted dependency")
        for p,r in state["outputs"].items():store.read(ArtifactRef.model_validate(r))
        for e in incoming.get(n,[]):
            up=states[e["from_node"]]["outputs"].get(e["from_port"])
            ref=state["inputs"].get(e["to_port"])
            if up is None or ref!=up:raise IntegrityError("lineage binding identity mismatch")
            edges.append({**e,"semantic_digest":ref["semantic_digest"]});todo.append(e["from_node"])
        for r in state["inputs"].values():store.read(ArtifactRef.model_validate(r))
        operation=graph_nodes[n]["operation_id"]
        nodes.append({"id":n,"state":state["state"],"operation":operation,"version":graph_nodes[n]["version"],
                      "implementation":plan["operations"][operation],"parameters":plan["resolved_parameters"][n],
                      "seed":state["seed"],"inputs":state["inputs"],"outputs":state["outputs"],"cache_origin":state["cache_origin"],
                      "attempts":[a for a in data["attempts"] if a["node_id"]==n]})
    return {"run_id":record.id,"target":{"node":node,"port":port},"nodes":sorted(nodes,key=lambda x:x["id"]),
            "edges":sorted(edges,key=lambda e:(e["from_node"],e["from_port"],e["to_node"],e["to_port"]))}

def summary(record):
    r=record.document();counts={}
    for n in r["nodes"].values():counts[n["state"]]=counts.get(n["state"],0)+1
    return {"run_id":record.id,"status":record.status,"plan_id":r["plan_id"],"revision":r["revision"],
            "logical_nodes":len(r["nodes"]),"attempts":len(r["attempts"]),"state_counts":counts,
            "cache_hits":counts.get("cached",0),"independent_executions_not_inferred":True,
            "attempt_wall_seconds":sum(a["elapsed"] or 0 for a in r["attempts"]),
            "worker_cpu_seconds":sum(a["worker_meta"].get("cpu_seconds",0) or 0 for a in r["attempts"])}

def graph_svg(record):
    r=record.document();body=r["plan"]["body"];order=body["selection"]["order"]
    if len(order)>1000:raise ValueError("graph display bound")
    levels={n:0 for n in order};pred={n:[] for n in order}
    for e in body["selection"]["bindings"]:pred[e["to_node"]].append(e["from_node"])
    for n in order:levels[n]=max((levels[p]+1 for p in pred[n]),default=0)
    slots={};pos={}
    for n in order:
        level=levels[n];row=slots.get(level,0);slots[level]=row+1;pos[n]=(20+level*180,20+row*68)
    width=max(x for x,y in pos.values())+160;height=max(y for x,y in pos.values())+65
    pieces=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="Actual selected workflow dependency graph">']
    for e in body["selection"]["bindings"]:
        x,y=pos[e["from_node"]];u,v=pos[e["to_node"]]
        pieces.append(f'<path d="M {x+140} {y+22} L {u} {v+22}" fill="none" stroke="#64748b"/>')
    for n,(x,y) in pos.items():
        state=r["nodes"][n]["state"];color="#dcfce7" if state in SUCCESS else "#fee2e2" if state in ("failed","blocked") else "#e2e8f0"
        pieces.append(f'<rect x="{x}" y="{y}" width="140" height="44" rx="6" fill="{color}" stroke="#475569"/><text x="{x+7}" y="{y+17}" font-size="12">{html.escape(n[:19])}</text><text x="{x+7}" y="{y+33}" font-size="11">{html.escape(state)}</text>')
    return "".join(pieces)+"</svg>"

def report(store,record):
    r=record.document();s=summary(record);escape=html.escape
    parts=['<!doctype html><html lang="en"><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data:; style-src \'unsafe-inline\'"><title>AetherWorkflow evidence</title><style>body{font:15px system-ui;max-width:1100px;margin:2rem auto;padding:1rem;color:#17233b}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ccc;padding:8px;text-align:left}pre{white-space:pre-wrap;overflow-wrap:anywhere}svg,img{max-width:100%;height:auto}.digest{font-size:12px;overflow-wrap:anywhere}</style><h1>AetherWorkflow run evidence</h1>',
           '<p>Run '+escape(record.id)+' · '+escape(record.status)+'</p>',
           '<h2>Selected graph</h2>'+graph_svg(record),
           '<h2>Run summary</h2><pre>'+escape(canonical(s).decode())+'</pre><h2>Logical nodes</h2><table><thead><tr><th>Node</th><th>State</th><th>Diagnostic</th></tr></thead><tbody>']
    for n,node in r["nodes"].items():
        parts.append('<tr><td>'+escape(n)+'</td><td>'+escape(node["state"])+'</td><td>'+escape(node["diagnostic"] or "")+'</td></tr>')
    parts.append('</tbody></table><h2>Committed scientific outputs</h2>')
    image_bytes=0
    for n,node in r["nodes"].items():
        for port,doc in node["outputs"].items():
            ref=ArtifactRef.model_validate(doc);v=store.read(ref)
            parts.append('<h3>'+escape(n+":"+port)+'</h3><p class="digest">Semantic SHA-256 '+ref.semantic_digest+' · raw SHA-256 '+ref.digest+'</p><pre>'+escape(canonical(ref.schema_.document()).decode())+'</pre>')
            if ref.schema_.kind=="image":
                image_bytes+=len(v)
                if image_bytes>32*1024*1024:raise ValueError("report image budget exceeded")
                parts.append('<img alt="Computed scientific chart" src="data:image/png;base64,'+base64.b64encode(v).decode("ascii")+'">')
            elif ref.schema_.kind=="scalar":parts.append('<pre>'+escape(repr(v))+'</pre>')
            elif ref.schema_.kind=="array":parts.append('<pre>'+escape(repr(v.ravel()[:30].tolist()))+'</pre><p>First 30 values, full typed artifact retained.</p>')
            elif ref.schema_.kind=="table":parts.append('<pre>'+escape(repr(v.slice(0,20).to_pylist()))+'</pre><p>First 20 rows.</p>')
            elif ref.schema_.kind in ("text","diagnostic"):parts.append('<pre>'+escape(str(v)[:4000])+'</pre>')
    parts.append('<h2>Reproducibility conditions</h2><pre>'+escape(canonical({"environment":r["plan"]["body"]["environment"],"root_seed":r["plan"]["body"]["root_seed"],"settings":r["plan"]["body"]["settings"]}).decode())+'</pre><p>Cache hits and retries are not new independent observations. Runtime supervision is not an OS sandbox or an exactly-once computation guarantee.</p></html>')
    return "".join(parts)
