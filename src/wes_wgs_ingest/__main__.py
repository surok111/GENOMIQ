"""Command line: ``python -m wes_wgs_ingest PATH --germline true|false|absent``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from wes_wgs_ingest.model import IngestError
from wes_wgs_ingest.persist import ingest_vcf


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stream a GenomIQ MVP VCF into the WES/WGS database. The file bytes are not stored."
    )
    parser.add_argument("vcf", type=Path)
    parser.add_argument("--germline", required=True, choices=("true", "false", "absent"))
    parser.add_argument("--subject-id", default=None)
    parser.add_argument("--database-url", default=None)
    parser.add_argument("--reference-release")
    parser.add_argument("--fasta", type=Path)
    parser.add_argument("--fai", type=Path)
    parser.add_argument("--index-id")
    args = parser.parse_args(argv)
    resources = (args.reference_release, args.fasta, args.fai, args.index_id)
    if any(resources) and not all(resources):
        parser.error("--reference-release, --fasta, --fai and --index-id are required together")
    from .pipeline import ReleaseFiles
    try:
        result = ingest_vcf(
            args.vcf,
            germline=args.germline,
            database_url=args.database_url,
            subject_id=args.subject_id,
            normalization_release=ReleaseFiles(*resources) if all(resources) else None,
        )
    except IngestError as exc:
        json.dump(exc.as_dict(), sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 1
    payload = {
        "analysis_id": result.analysis_id,
        "source_artifact_id": result.source_artifact_id,
        "source_extraction_id": result.source_extraction_id,
        "parser_execution_id": result.parser_execution_id,
        "file_level_rejection_id": result.file_level_rejection_id,
        "file_outcome_adopted": False,
        "subject_id": result.subject_id,
        "file_outcome": result.file_outcome,
        "structural_outcome": result.structural_outcome,
        "reference_status": result.reference_status,
        "normalization_status": result.normalization_status,
        "analysis_ready": result.analysis_ready,
        "complete": result.complete,
        "content_sha256": result.content_sha256,
        "byte_size": result.byte_size,
        "vcf_version": result.vcf_version,
        "declared_build": result.declared_build,
        "parsed_records": result.parsed_records,
        "allele_count": result.allele_count,
        "reused_artifact": result.reused_artifact,
        "reference_checked": result.reference_checked,
        "normalized_allele_count": result.normalized_allele_count,
        "findings": [item.as_dict() for item in result.findings],
    }
    json.dump(payload, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
