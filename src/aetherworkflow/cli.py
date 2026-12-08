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
    sub.add_parser("schemas")
    args=parser.parse_args(argv)
    code=0
    try:
        if args.command=="doctor":
            result=doctor()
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
                ws=Workspace.open(args.root)
                if args.command=="diagnostic":
                    result=ws.diagnostic_graph(args.value)
                elif args.command=="save":
                    rev=ws.save(load_workflow(args.workflow),expected_revision=args.expected_revision)
                    result={"id":rev.id,"semantic_digest":rev.semantic_digest,"layout_digest":rev.layout_digest}
                elif args.command=="revision":
                    rev=ws.revision(args.id)
                    result={"id":rev.id,"parent":rev.parent,"workflow":rev.workflow.document(),"layout":rev.layout.document(),"semantic_digest":rev.semantic_digest}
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
