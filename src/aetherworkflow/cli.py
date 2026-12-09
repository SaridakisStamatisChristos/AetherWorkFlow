import argparse
import json
import sys
from .capabilities import doctor, diagnostic, operation_inventory

def main(argv=None):
    parser=argparse.ArgumentParser(prog="aetherworkflow")
    parser.add_argument("--root",default="project")
    sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("doctor")
    ops=sub.add_parser("operations");ops.add_argument("--json",action="store_true")
    d=sub.add_parser("diagnostic");d.add_argument("value");d.add_argument("--persist",action="store_true")
    v=sub.add_parser("validate");v.add_argument("workflow")
    s=sub.add_parser("save");s.add_argument("workflow");s.add_argument("--expected-revision")
    r=sub.add_parser("revision");r.add_argument("id")
    a=sub.add_parser("artifact");asub=a.add_subparsers(dest="artifact_command",required=True)
    i=asub.add_parser("inspect");i.add_argument("digest")
    ingest=asub.add_parser("ingest");ingest.add_argument("path")
    ax=asub.add_parser("export");ax.add_argument("digest");ax.add_argument("--output",required=True);ax.add_argument("--format",choices=["native","csv"],default="native");ax.add_argument("--null-token");ax.add_argument("--allow-formula-text",action="store_true")
    sub.add_parser("schemas")
    p=sub.add_parser("plan");p.add_argument("workflow");p.add_argument("--target",action="append");p.add_argument("--seed",type=int);p.add_argument("--workers",type=int,default=2)
    st=sub.add_parser("status");st.add_argument("run")
    re=sub.add_parser("resume");re.add_argument("run")
    ca=sub.add_parser("cancel");ca.add_argument("run")
    run=sub.add_parser("run");run.add_argument("workflow");run.add_argument("--target",action="append");run.add_argument("--seed",type=int);run.add_argument("--workers",type=int,default=2);run.add_argument("--no-cache",action="store_true")
    cp=sub.add_parser("compare");cp.add_argument("actual");cp.add_argument("reference");cp.add_argument("--atol",type=float,default=0.0);cp.add_argument("--rtol",type=float,default=0.0)
    li=sub.add_parser("lineage");li.add_argument("run");li.add_argument("node");li.add_argument("port")
    rp=sub.add_parser("report");rp.add_argument("run");rp.add_argument("path")
    exp=sub.add_parser("export");exp.add_argument("run");exp.add_argument("--format",choices=["html","json","zip","svg"],required=True);exp.add_argument("--output",required=True)
    ver=sub.add_parser("verify");ver.add_argument("bundle")
    imp=sub.add_parser("import");imp.add_argument("bundle")
    rep=sub.add_parser("replay");rep.add_argument("bundle");rep.add_argument("--no-cache",action="store_true",required=True);rep.add_argument("--atol",type=float,default=0.0);rep.add_argument("--rtol",type=float,default=0.0)
    server=sub.add_parser("serve");server.add_argument("--root",dest="serve_root");server.add_argument("--port",type=int,default=8765)
    args=parser.parse_args(argv)
    code=0
    try:
        if args.command=="doctor":
            result=doctor(args.root)
        elif args.command=="serve":
            from .webapp import serve
            serve(args.serve_root or args.root,args.port)
            return 0
        elif args.command=="verify":
            from .bundles import verify_bundle
            result=verify_bundle(args.bundle)
        elif args.command=="operations":
            result=operation_inventory()
        elif args.command=="diagnostic" and not args.persist:
            result={"value":diagnostic(args.value)}
        else:
            from .service import Workspace,load_workflow,validate,schemas
            from .store import IntegrityError,BusyError
            if args.command=="validate":
                issues=validate(load_workflow(args.workflow))
                result={"valid":not issues,"diagnostics":issues};code=0 if not issues else 2
            elif args.command=="schemas":
                result=schemas()
            else:
                ws=Workspace(args.root,initialize=False) if args.command in ("status","cancel") else Workspace.open(args.root)
                if args.command=="diagnostic":
                    result=ws.diagnostic_graph(args.value)
                elif args.command=="cancel":
                    result=ws.cancel(args.run)
                elif args.command=="resume":
                    result=ws.resume(args.run).document();code=0 if result["status"]=="succeeded" else (4 if result["status"] in ("interrupted","cancelled") else 3)
                elif args.command=="compare":
                    result=ws.compare(args.actual,args.reference,atol=args.atol,rtol=args.rtol)
                elif args.command=="lineage":
                    result=ws.lineage(args.run,args.node,args.port)
                elif args.command=="export":
                    from pathlib import Path
                    from .evidence import graph_svg
                    if args.format=="zip":result=ws.export_bundle(args.run,args.output)
                    else:
                        value=ws.report(args.run) if args.format=="html" else graph_svg(ws.status(args.run)) if args.format=="svg" else json.dumps(ws.status(args.run).document(),ensure_ascii=False,allow_nan=False)
                        from .exports import write_export
                        result=write_export(args.output,value.encode("utf-8"))
                elif args.command=="import":result=ws.import_bundle(args.bundle)
                elif args.command=="replay":
                    result=ws.replay(args.bundle,atol=args.atol,rtol=args.rtol)
                    code=0 if result["run"]["status"]=="succeeded" else (4 if result["run"]["status"] in ("interrupted","cancelled") else 3)
                elif args.command=="report":
                    from pathlib import Path
                    from .exports import write_export
                    result=write_export(args.path,ws.report(args.run).encode("utf-8"))
                elif args.command=="status":
                    result=ws.status(args.run).document()
                elif args.command=="run":
                    from .planner import Settings
                    from .contracts import OutputRef
                    wf=load_workflow(args.workflow)
                    targets=None if args.target is None else [OutputRef(node=t.split(":",1)[0],port=t.split(":",1)[1]) for t in args.target if ":" in t]
                    if args.target is not None and len(targets)!=len(args.target):raise ValueError("target must be node:port")
                    with ws.store.connection() as c:
                        row=c.execute("SELECT revision FROM heads WHERE graph_id=?",(wf.graph_id,)).fetchone()
                    rev=ws.save(wf,expected_revision=row[0] if row else None)
                    plan=ws.compile(rev.id,targets,settings=Settings(workers=args.workers,cache="off" if args.no_cache else "on"),root_seed=args.seed)
                    result=ws.run(plan).document()
                    code=0 if result["status"]=="succeeded" else (4 if result["status"] in ("cancelled","interrupted") else 3)
                elif args.command=="plan":
                    from .planner import compile_workflow,Settings
                    from .contracts import OutputRef
                    targets=None if args.target is None else [OutputRef(node=t.split(":",1)[0],port=t.split(":",1)[1]) for t in args.target if ":" in t]
                    if args.target is not None and len(targets)!=len(args.target):
                        raise ValueError("target must be node:port")
                    result=compile_workflow(load_workflow(args.workflow),targets,store=ws.store,settings=Settings(workers=args.workers),root_seed=args.seed).document()
                elif args.command=="save":
                    rev=ws.save(load_workflow(args.workflow),expected_revision=args.expected_revision)
                    result={"id":rev.id,"semantic_digest":rev.semantic_digest,"layout_digest":rev.layout_digest}
                elif args.command=="revision":
                    rev=ws.revision(args.id)
                    result={"id":rev.id,"parent":rev.parent,"workflow":rev.workflow.document(),"layout":rev.layout.document(),"semantic_digest":rev.semantic_digest}
                elif args.artifact_command=="export":
                    from .exports import artifact_export
                    result=artifact_export(ws.store,args.digest,args.output,format=args.format,null_token=args.null_token,allow_formula_text=args.allow_formula_text)
                elif args.artifact_command=="inspect":
                    result=ws.inspect(args.digest)
                else:
                    result=ws.ingest(args.path).document()
        print(json.dumps(result,ensure_ascii=True,allow_nan=False))
        return code
    except (ValueError,OSError,RuntimeError,ImportError) as exc:
        print(str(exc),file=sys.stderr)
        return 5 if isinstance(exc,(OSError,RuntimeError,ImportError)) or type(exc).__name__=="IntegrityError" else 2

if __name__=="__main__":
    raise SystemExit(main())
