"""Query immutable runs or annotate an explicit GN-edit outcome."""
import argparse
import json
from pathlib import Path
import sys

import psycopg

from dbconfig import validate_database_configuration, wes_wgs_database_url
from wes_wgs_ingest.edit import NormalizationOutcome
from wes_wgs_ingest.reference_resources import open_registered_reference
from .engine import annotate, compare_runs, history, query, saved_artifact
from . import local_vep


def execute(conn, args):
    if args.command == "get":
        return query(conn, args.run_id)
    if args.command == "history":
        return {"runs": history(conn, args.semantic_key)}
    if args.command == "compare":
        return compare_runs(conn, args.left_run_id, args.right_run_id)

    artifact = None
    if args.command == "replay":
        previous = query(conn, args.run_id)
        artifact = saved_artifact(conn, previous)
        outcome = NormalizationOutcome.from_json(json.dumps(previous["manifest"]["normalized"]))
    else:
        outcome = NormalizationOutcome.from_json(args.outcome.read_text(encoding="utf-8"))
    config = None
    if args.command == "run-local":
        config = local_vep.Config(
            executable=args.vep_executable,
            cache_dir=args.cache_dir,
            cache_release=str(args.cache_release),
            fasta_path=args.fasta,
            timeout_seconds=args.timeout_seconds,
        )
    if outcome.result_edit is None:
        return annotate(conn, outcome, None, online=args.command == "run",
                        artifact=artifact, local_config=config)

    with open_registered_reference(conn, outcome.reference.release_id, fasta_path=args.fasta,
                                   index_path=args.fai, index_id=args.index_id) as reader:
        return annotate(conn, outcome, reader, online=args.command == "run",
                        artifact=artifact, local_config=config)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("get").add_argument("run_id")
    commands.add_parser("history").add_argument("semantic_key")
    compare = commands.add_parser("compare", help="compare two immutable annotation runs")
    compare.add_argument("left_run_id")
    compare.add_argument("right_run_id")

    run = commands.add_parser("run", help="annotate through the Ensembl REST API")
    run.add_argument("outcome", type=Path)
    run.add_argument("--send-to-ensembl", action="store_true", required=True,
                     help="share normalized coordinates and alternate with Ensembl")

    local = commands.add_parser("run-local", help="annotate with a pinned local VEP cache (offline)")
    local.add_argument("outcome", type=Path)
    local.add_argument("--vep-executable", default="vep")
    local.add_argument("--cache-dir", required=True, type=Path)
    local.add_argument("--cache-release", required=True, type=int)
    local.add_argument("--timeout-seconds", type=int, default=180)

    replay = commands.add_parser("replay", help="reuse stored response with installed engine")
    replay.add_argument("run_id")

    for command in (run, local, replay):
        command.add_argument("--fasta", required=True, type=Path)
        command.add_argument("--fai", required=True, type=Path)
        command.add_argument("--index-id", required=True)

    args = parser.parse_args(argv)
    validate_database_configuration()
    url = wes_wgs_database_url()
    if not url:
        parser.error("WES_WGS_DATABASE_URL is required")
    with psycopg.connect(url, autocommit=True) as conn:
        try:
            result = execute(conn, args)
        except KeyError:
            print(json.dumps({"error": "NOT_FOUND"}), file=sys.stderr)
            return 1
    print(json.dumps(result, indent=2))
    if args.command in ("run", "run-local", "replay") and result["status"] != "COMPLETED":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
