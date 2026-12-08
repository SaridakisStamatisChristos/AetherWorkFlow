"""Actual bounded §8 benchmarks; scoped scale is explicit and target scale is retained."""
import argparse,hashlib,json,math,os,platform,statistics,subprocess,sys,tempfile,time
from pathlib import Path
import numpy as np
from aetherworkflow.service import Workspace
from aetherworkflow.contracts import Workflow,Node,Edge,OutputRef,Schema,Axis,Layout
from aetherworkflow.planner import Settings,compile_workflow,environment
from aetherworkflow.bundles import verify_bundle
from aetherworkflow.evidence import graph_svg

def timed(fn):
    start=time.perf_counter();v=fn();return v,time.perf_counter()-start
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def peak():
    if os.name=="nt":return None
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=="darwin" else 1024)
def close(a,b,rtol=1e-10,atol=1e-10):np.testing.assert_allclose(a,b,rtol=rtol,atol=atol)
def node(id,op,**params):return Node(id=id,operation_id=op,parameters=params)
def edge(a,b,port,source="value"):return Edge(from_node=a,from_port=source,to_node=b,to_port=port)
def target(n,p="value"):return OutputRef(node=n,port=p)
def lit(n,v):return node(n,"scalar.literal",value=v,dtype="int64")
def arr(n,x,unit="1",kind="dimensionless",axes=None):
    a=np.asarray(x,dtype=np.float64)
    s=Schema(kind="array",dtype="float64",shape=list(a.shape),unit=unit,quantity_kind=kind,axes=axes or [])
    return node(n,"array.literal",schema=s.document(),values=a.tolist())
def graph(ns,es,ts,id="bench"):return Workflow(graph_id=id,nodes=ns,edges=es,targets=ts)
def metrics(r,wall):
    ms=[a["worker_meta"] for a in r.attempts]
    return {"wall_seconds":wall,"logical_nodes":len(r.nodes),"attempts":len(r.attempts),
            "cache_hits":sum(n["state"]=="cached" for n in r.nodes.values()),
            "failed_attempts":sum(a["status"]!="succeeded" for a in r.attempts),
            "worker_cpu_seconds":sum(m.get("cpu_seconds",0) or 0 for m in ms) if any("cpu_seconds" in m for m in ms) else None,
            "worker_compute_wall_seconds":sum(m.get("worker_seconds",0) or 0 for m in ms) if any("worker_seconds" in m for m in ms) else None,
            "attempt_wall_seconds":sum(a["elapsed"] or 0 for a in r.attempts),
            "worker_peak_rss_bytes":max((m.get("peak_rss_bytes",0) or 0 for m in ms),default=0) or None,
            "parent_process_peak_rss_bytes":peak()}
def execute(ws,rev,workers=2,cache="off",sequential=False):
    p=ws.compile(rev.id,root_seed=42,settings=Settings(workers=workers,numerical_threads=1,cache=cache))
    run,elapsed=timed(lambda:ws.run_sequential(p) if sequential else ws.run(p))
    assert run.status=="succeeded",run.document()
    return run,metrics(run,elapsed)
def add_metrics(record,prefix,mm):record.update({prefix+"_"+k:v for k,v in mm.items()})
def chain(size,id="chain"):
    ns=[lit("n0",1)];es=[]
    for i in range(1,size):
        n="n"+str(i);ns.append(node(n,"scalar.add"));es.extend([edge("n"+str(i-1),n,"left"),edge("n0",n,"right")])
    return graph(ns,es,[target("n"+str(size-1))],id)
def wide(branches,count):
    ns=[];es=[];prev=None
    for i in range(branches):
        a,b=f"a{i}",f"b{i}"
        ns.extend([node(a,"array.linspace",start=float(i),stop=float(i+2),count=count),node(b,"array.reduce",axis=0,method="mean")])
        es.append(edge(a,b,"values","values"))
        if prev is None:prev=b
        else:
            c=f"r{i}";ns.append(node(c,"scalar.add"));es.extend([edge(prev,c,"left","result" if prev=="b0" else "value"),edge(b,c,"right","result")]);prev=c
    return graph(ns,es,[target(prev,"value")],"wide")
def incremental(depth):
    ns=[lit("a0",10),lit("b0",100),lit("inc",1)];es=[]
    for prefix in ("a","b"):
        for i in range(1,depth+1):
            n=f"{prefix}{i}";ns.append(node(n,"scalar.add"));es.extend([edge(f"{prefix}{i-1}",n,"left"),edge("inc",n,"right")])
    ns.append(node("merge","scalar.add"));es.extend([edge(f"a{depth}","merge","left"),edge(f"b{depth}","merge","right")])
    return graph(ns,es,[target("merge")],"incremental")
def compiler_graph():
    ns=[lit(f"n{i:04}",i) for i in range(166)];es=[]
    for i in range(166,999):
        n=f"n{i:04}";ns.append(node(n,"scalar.sum6"))
        for j,p in enumerate("abcdef"):es.append(edge(f"n{i-1-j:04}",n,p))
    ns.append(node("n0999","scalar.add"));es.extend([edge("n0998","n0999","left"),edge("n0000","n0999","right")])
    assert len(ns)==1000 and len(es)==5000
    return graph(ns,es,[target(n.id) for n in ns],"compile")
def crash(root,revision,index):
    from aetherworkflow.scheduler import run_parallel
    ws=Workspace.open(root);p=ws.compile(revision,settings=Settings(workers=1,cache="off"),root_seed=42)
    hits=0
    def hook(phase,a):
        nonlocal hits
        if phase=="precommit":
            hits+=1
            if hits==index:os._exit(73)
    run_parallel(ws.store,p,_fault_hook=hook)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True);parser.add_argument("--sha",required=True)
    parser.add_argument("--profile",choices=["scoped","target"],default="scoped")
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    scoped=args.profile=="scoped"
    sizes={"W1_nodes":1000,"W1_edges":5000,"W2_nodes":12 if scoped else 200,"W3_branches":4 if scoped else 32,"W3_samples":100000,"W4_rows":100000,"W4_columns":8,
           "W5_nodes":10 if scoped else 100,"W6_matrix":64,"W6_fft":4096,"W6_ode":200,"W7_nodes":8 if scoped else 64,"W8_nodes":8 if scoped else 100}
    report={"source_sha":args.sha,"profile":args.profile,"scoped_reason":"F1 cumulative run took 206.11s on hosted Ubuntu; a fresh spawn per lightweight node makes full repeated chain/recovery/export targets expensive. W1/W4/W6 retain target scale; W2/W3/W5/W7/W8 reduce only graph width/length, retain same algorithms, three repetitions and parity checks. Target profile remains runnable." if scoped else None,
            "sizes":sizes,"target_sizes":{"W1_nodes":1000,"W1_edges":5000,"W2_nodes":200,"W3_branches":32,"W4_rows":100000,"W4_columns":8,"W5_nodes":100,"W6_matrix":64,"W6_fft":4096,"W6_ode":200,"W7_nodes":64,"W8_nodes":100},
            "environment":environment(),"cpu":platform.processor(),"logical_cpus":os.cpu_count(),"platform":platform.platform(),"seed":42,"threads":1,"warmups":1,"repetitions":3,
            "memory_scope":"parent process lifetime max RSS and per-attempt child peak where available; not aggregate simultaneous memory; unavailable on Windows", "workloads":{}}
    def bench(name,fn):
        with tempfile.TemporaryDirectory(prefix="awbench-") as directory:
            root=Path(directory);warm=fn(root/"warm",-1);rows=[fn(root/f"rep{i}",i) for i in range(3)]
        numeric={}
        for k in rows[0]:
            v=[r[k] for r in rows]
            if k.endswith("_seconds") and all(type(x) in (float,int) for x in v):
                numeric[k]={"raw":v,"median":statistics.median(v),"spread":max(v)-min(v)}
        report["workloads"][name]={"warmup":warm,"repetitions":rows,"timings":numeric,"parity":"passed"}
        (out/"benchmarks.json").write_text(json.dumps(report,indent=2,allow_nan=False),encoding="utf-8")
        print("BENCHMARK",name,json.dumps(numeric),flush=True)
    wf=compiler_graph()
    def w1(root,i):
        p,wall=timed(lambda:compile_workflow(wf,settings=Settings(cache="off")))
        pos={n:j for j,n in enumerate(p.order)}
        assert len(pos)==1000 and all(pos[e.from_node]<pos[e.to_node] for e in wf.edges)
        assert p.body["graph_digest"]==wf.semantic_digest
        return {"compile_seconds":wall,"plan_id":p.id,"graph_digest":wf.semantic_digest,"nodes":1000,"edges":5000,"parent_process_peak_rss_bytes":peak()}
    bench("W1",w1)
    assert len({r["plan_id"] for r in report["workloads"]["W1"]["repetitions"]})==1
    wf=chain(sizes["W2_nodes"])
    def w2(root,i):
        ws=Workspace.open(root);rev=ws.save(wf);n=sizes["W2_nodes"]
        def direct():
            x=1
            for _ in range(n-1):x+=1
            return x
        v,elapsed=timed(direct);assert v==n
        record={"direct_seconds":elapsed,"nodes":n,"graph_digest":wf.semantic_digest}
        baseline,mm=execute(ws,rev,1,sequential=True);assert ws.read(baseline.output("n"+str(n-1),"value"))==n
        add_metrics(record,"sequential",mm)
        for w in (1,2,4):
            run,mm=execute(ws,rev,w)
            assert run.output("n"+str(n-1),"value")==baseline.output("n"+str(n-1),"value")
            add_metrics(record,f"workers{w}",mm)
        return record
    bench("W2",w2)
    wf=wide(sizes["W3_branches"],sizes["W3_samples"])
    def w3(root,i):
        ws=Workspace.open(root);rev=ws.save(wf);n=sizes["W3_branches"];t=wf.targets[0];reference=n*(n+1)/2
        a,ma=execute(ws,rev,1,sequential=True);b,mb=execute(ws,rev,4)
        close(ws.read(a.output(t.node,t.port)),reference);assert a.output(t.node,t.port)==b.output(t.node,t.port)
        record={"graph_digest":wf.semantic_digest,"branches":n,"samples_per_branch":sizes["W3_samples"]}
        add_metrics(record,"sequential",ma);add_metrics(record,"parallel",mb);return record
    bench("W3",w3)
    def w4(root,i):
        ws=Workspace.open(root);n=sizes["W4_rows"];cols=[{"name":"row_id","dtype":"int64"}]+[{"name":f"v{j}","dtype":"int64","nullable":True} for j in range(7)]
        base=2**53+1
        raw=("row_id,"+",".join(c["name"] for c in cols[1:])+"\n"+"\n".join(str(base+j)+","+",".join("" if (j+k)%17==0 else str(j+k) for k in range(7)) for j in range(n))+"\n").encode()
        ref,ingest=timed(lambda:ws.store.put(raw,Schema(kind="raw",dtype="bytes"),origin="benchmark"))
        g=graph([node("src","artifact.source",ref=ref.document()),node("table","table.csv",columns=cols),node("filter","table.filter",column="row_id",predicate="ge",value=base+n//2)],[edge("src","table","raw","artifact"),edge("table","filter","table","table")],[target("filter","table")],"table")
        run,m=execute(ws,ws.save(g));r=run.output("filter","table");table,decode_seconds=timed(lambda:ws.read(r))
        assert table["row_id"].to_pylist()==list(range(base+n//2,base+n))
        for k in range(7):assert table[f"v{k}"].to_pylist()==[None if (j+k)%17==0 else j+k for j in range(n//2,n)]
        return {**m,"source_ingest_seconds":ingest,"output_decode_seconds":decode_seconds,"source_bytes":len(raw),"output_bytes":r.size,"source_sha256":ref.digest,"output_semantic_digest":r.semantic_digest}
    bench("W4",w4)
    depth=(sizes["W5_nodes"]-4)//2;wf=incremental(depth)
    def w5(root,i):
        ws=Workspace.open(root);rev=ws.save(wf);record={"graph_digest":wf.semantic_digest,"nodes":len(wf.nodes)}
        def measure(name,r,cache):
            run,m=execute(ws,r,2,cache);add_metrics(record,name,m);return run
        cold=measure("cold",rev,"on");assert ws.read(cold.output("merge","value"))==110+2*depth
        warm=measure("warm",rev,"on");assert not warm.attempts
        moved=ws.save(wf,Layout(node_positions={"a0":[1.,2.]}),rev.id)
        layout=measure("layout",moved,"on");assert not layout.attempts
        d=wf.document();next(n for n in d["nodes"] if n["id"]=="a0")["parameters"]["value"]=10000
        changed=ws.save(Workflow.model_validate(d),expected_revision=moved.id)
        edited=measure("edited",changed,"on");fresh=measure("no_cache",changed,"off")
        assert ws.read(edited.output("merge","value"))==10100+2*depth
        assert edited.output("merge","value")==fresh.output("merge","value")
        assert {n for n,s in edited.nodes.items() if s["state"]=="cached"}==({"inc"}|{f"b{k}" for k in range(depth+1)})
        return record
    bench("W5",w5)
    def w6(root,i):
        ws=Workspace.open(root);m=64;N=4096
        A=[[4. if j==k else (1. if abs(j-k)==1 else 0.) for k in range(m)] for j in range(m)]
        x=[float(j+1)/m for j in range(m)];b=[sum(v*u for v,u in zip(row,x)) for row in A]
        axis=Axis(name="time",unit="s",labels=[j/N for j in range(N)])
        samples=[3*math.cos(2*math.pi*7*j/N) for j in range(N)];t=[4*j/199 for j in range(200)]
        ns=[arr("A",A),arr("b",b),node("solve","matrix.solve"),arr("signal",samples,axes=[axis]),node("fft","signal.fft"),arr("time",t,"s","time"),node("ode","ode.decay",initial=2.,rate_per_s=.5),node("chart","chart.numeric",title="Exponential decay: y(t)=2 exp(-0.5t)")]
        es=[edge("A","solve","matrix","values"),edge("b","solve","rhs","values"),edge("signal","fft","values","values"),edge("time","ode","time","values"),edge("ode","chart","values","values")]
        g=graph(ns,es,[target("solve","values"),target("fft","amplitude"),target("fft","frequency"),target("ode","values"),target("chart","image")],"science")
        run,mm=execute(ws,ws.save(g),4);solved=ws.read(run.output("solve","values"));close(solved,x)
        assert math.sqrt(sum((sum(v*u for v,u in zip(row,solved))-rhs)**2 for row,rhs in zip(A,b)))<=1e-10
        a=ws.read(run.output("fft","amplitude"));freq=ws.read(run.output("fft","frequency"))
        assert freq[int(np.argmax(a))]==7;close(a[7],3.)
        close(ws.read(run.output("ode","values")),[2*math.exp(-.5*v) for v in t],rtol=1e-6,atol=1e-8)
        html,report_time=timed(lambda:ws.report(run.id))
        if i==2:
            (out/"scientific-chart.png").write_bytes(ws.read(run.output("chart","image")))
            (out/"scientific-report.html").write_text(html,encoding="utf-8")
            (out/"scientific-graph.svg").write_text(graph_svg(run),encoding="utf-8")
        return {**mm,"report_seconds":report_time,"graph_digest":g.semantic_digest,"matrix_dimension":m,"fft_samples":N,"ode_samples":200}
    bench("W6",w6)
    wf=chain(sizes["W7_nodes"],"recovery")
    def w7(root,i):
        ws=Workspace.open(root);rev=ws.save(wf);n=len(wf.nodes);index=min(4,n)
        p,crash_time=timed(lambda:subprocess.run([sys.executable,__file__,"--crash",str(root),rev.id,str(index)],timeout=120))
        assert p.returncode==73
        ws,recover_time=timed(lambda:Workspace.open(root))
        with ws.store.connection() as c:run=c.execute("SELECT id FROM runs").fetchone()[0]
        prior=ws.status(run);assert prior.status=="interrupted"
        assert sum(x["state"]=="succeeded" for x in prior.nodes.values())==index-1
        resumed,resume_time=timed(lambda:ws.resume(run));assert resumed.status=="succeeded"
        clean,mm=execute(ws,rev,1,sequential=True)
        t=wf.targets[0];assert ws.read(resumed.output(t.node,t.port))==n
        assert resumed.output(t.node,t.port)==clean.output(t.node,t.port)
        assert len(resumed.attempts)==n+1
        return {"crash_seconds":crash_time,"recovery_seconds":recover_time,"resume_seconds":resume_time,"clean_sequential_seconds":mm["wall_seconds"],"attempts":len(resumed.attempts),"interrupted_attempts":1,"orphan_count":len(ws.store.orphan_inventory()),"graph_digest":wf.semantic_digest}
    bench("W7",w7)
    def w8(root,i):
        ws=Workspace.open(root/"original");n=sizes["W8_nodes"]
        ns=[node("a0","array.linspace",start=0.,stop=255.,count=256)];es=[]
        for j in range(1,n-1):
            ns.append(node(f"a{j}","array.scale",factor=2));es.append(edge(f"a{j-1}",f"a{j}","values","values"))
        last=f"a{n-2}";ns.append(node("chart","chart.numeric",title="Bounded numeric evidence"));es.append(edge(last,"chart","values","values"))
        g=graph(ns,es,[target(last,"values"),target("chart","image")],"archive")
        run,mm=execute(ws,ws.save(g),2,sequential=True)
        close(ws.read(run.output(last,"values")),np.arange(256,dtype=np.float64)*2.**(n-2))
        bundle=root/"run.zip";exp,export_time=timed(lambda:ws.export_bundle(run.id,bundle));v,verify_time=timed(lambda:verify_bundle(bundle))
        assert v["execution_performed"] is False
        fresh=Workspace.open(root/"fresh");rep,replay_time=timed(lambda:fresh.replay(bundle))
        assert rep["comparison"]["status"]=="equal" and len(rep["run"]["attempts"])==n
        return {"source_sequential_seconds":mm["wall_seconds"],"export_seconds":export_time,"verify_seconds":verify_time,"fresh_replay_seconds":replay_time,"zip_bytes":bundle.stat().st_size,"zip_sha256":sha(bundle),"manifest_id":v["id"],"nodes":n}
    bench("W8",w8)
    report["complete"]=True
    (out/"benchmarks.json").write_text(json.dumps(report,indent=2,allow_nan=False),encoding="utf-8")
if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--crash":crash(sys.argv[2],sys.argv[3],int(sys.argv[4]))
    else:main()
