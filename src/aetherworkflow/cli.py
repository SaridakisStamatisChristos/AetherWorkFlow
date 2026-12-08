import argparse
import json
import sys
from .capabilities import doctor, diagnostic, operation_inventory

def main(argv=None):
    parser = argparse.ArgumentParser(prog="aetherworkflow")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor")
    sub.add_parser("operations")
    d = sub.add_parser("diagnostic")
    d.add_argument("value")
    args = parser.parse_args(argv)
    try:
        if args.command == "doctor":
            result = doctor()
        elif args.command == "operations":
            result = operation_inventory()
        else:
            result = {"value": diagnostic(args.value)}
        print(json.dumps(result, ensure_ascii=True, allow_nan=False))
        return 0
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
