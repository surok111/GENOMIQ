"""Query immutable runs or submit a verified GN-edit outcome."""
import argparse
import base64
import json
from pathlib import Path
import sys

import psycopg

from dbconfig import validate_database_configuration, wes_wgs_database_url
from wes_wgs_ingest.edit import NormalizationOutcome
from . import domain, engine, service


def execute(conn, args):
    cmd = args.command
    if cmd == "history":
        return {"runs": engine.history(conn, args.semantic_key)}
    if cmd == "compare":
        return service.compare(conn, args.left, args.right)
    if cmd == "status":
        return service.status(conn, args.request_id)
    if cmd in ("get", "replay", "raw", "coverage", "reprocess"):
        run = engine.query(conn, args.run_id)
        if cmd in ("get", "replay"):
            return run
        if cmd == "coverage":
            return {"coverage": run["output"].get("coverage"), "status": run["status"],
                    "reason": run["output"].get("reason")}
        if cmd == "raw":
            artifact = engine.saved_artifact(conn, run)
            return dict(rights=run["rights"], payload_base64=base64.b64encode(artifact.raw).decode())
        outcome = NormalizationOutcome.from_json(json.dumps(run["manifest"]["normalized"]))
        request_id = service.submit(conn, outcome=outcome, provider=run["manifest"].get("mode", "remote"),
                                    reprocess_of=args.run_id, key=args.key)
    elif cmd == "retry":
        request_id = args.request_id
    else:
        outcome = NormalizationOutcome.from_json(args.outcome.read_text(encoding="utf-8"))
        provider = args.provider or ("remote" if args.send_to_ensembl else "local")
        request_id = service.submit(conn, outcome=outcome, provider=provider,
                                    send=args.send_to_ensembl, key=args.key)
    paths = tuple(a or b for a, b in zip((args.fasta, args.fai, args.index_id), service.configured_paths()))
    result = service.execute(conn, request_id, paths=paths, retry=cmd == "retry")
    if result["run_id"]:
        return dict(engine.query(conn, result["run_id"]), request_id=request_id)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("get", "coverage", "raw"):
        commands.add_parser(name).add_argument("run_id")
    commands.add_parser("history").add_argument("semantic_key")
    commands.add_parser("status").add_argument("request_id")
    compare = commands.add_parser("compare")
    compare.add_argument("left")
    compare.add_argument("right")
    for name in ("capabilities", "check"):
        info = commands.add_parser(name)
        info.add_argument("provider", choices=("local", "remote"))
        info.add_argument("--fasta", type=Path)
    run = commands.add_parser("run")
    run.add_argument("outcome", type=Path)
    run.add_argument("--provider", choices=("local", "remote"))
    run.add_argument("--send-to-ensembl", action="store_true")
    replay = commands.add_parser("replay", help="read the stored result without recomputing")
    replay.add_argument("run_id")
    reprocess = commands.add_parser("reprocess", help="process saved bytes offline")
    reprocess.add_argument("run_id")
    retry = commands.add_parser("retry")
    retry.add_argument("request_id")
    for command in (run, reprocess):
        command.add_argument("--key")
    for command in (run, replay, reprocess, retry):
        command.add_argument("--fasta", type=Path)
        command.add_argument("--fai", type=Path)
        command.add_argument("--index-id")

    args = parser.parse_args(argv)
    try:
        if args.command == "capabilities":
            result = domain.capabilities(args.provider)
        elif args.command == "check":
            result = service.readiness(args.provider, args.fasta or service.configured_paths()[0])
        else:
            validate_database_configuration()
            url = wes_wgs_database_url()
            if not url:
                raise ValueError("WES_WGS_DATABASE_URL_required")
            with psycopg.connect(url, autocommit=True) as conn:
                result = execute(conn, args)
    except (KeyError, ValueError, OSError, psycopg.Error, RuntimeError) as exc:
        error = "NOT_FOUND" if isinstance(exc, KeyError) else type(exc).__name__
        print(json.dumps({"error": error, "reason": str(exc) if isinstance(exc, ValueError) else None}),
              file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    if args.command in ("run", "retry", "replay", "reprocess") and result["status"] != "COMPLETED":
        return 1
    return int(result.get("readiness") == "BLOCKED")


if __name__ == "__main__":
    raise SystemExit(main())
