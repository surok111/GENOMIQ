#!/usr/bin/env python3
"""Full PostgreSQL ingestion check for the pinned 1000 Genomes VCF 4.1 file."""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

EXPECTED_SHA256 = "8bb706a76dbb9b825c6c7fbed729dfc36cf2a9b0af5360f1f0bc9976e9cd07b7"
EXPECTED_BYTES = 16_975_917
EXPECTED_RECORDS = 922_022
EXPECTED_SAMPLES = 11


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: validate_1000g_full_ingest.py FILE.vcf.gz")
    path = Path(sys.argv[1])
    database_url = os.environ.get("TEST_DATABASE_URL")
    if not database_url:
        raise SystemExit("TEST_DATABASE_URL is required")
    if not path.is_file():
        raise SystemExit(f"VCF file does not exist: {path}")

    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    actual_sha256 = digest.hexdigest()
    if actual_sha256 != EXPECTED_SHA256 or path.stat().st_size != EXPECTED_BYTES:
        raise SystemExit(
            f"dataset identity mismatch: bytes={path.stat().st_size}, sha256={actual_sha256}"
        )

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    import psycopg
    from wes_wgs_ingest.persist import ingest_vcf

    started = time.monotonic()
    result = ingest_vcf(path, germline="true", database_url=database_url)
    elapsed = time.monotonic() - started

    if not result.complete:
        raise AssertionError("GENOMIQ did not complete source preservation")
    if result.content_sha256 != EXPECTED_SHA256 or result.byte_size != EXPECTED_BYTES:
        raise AssertionError("GENOMIQ stored a different source identity")
    if result.vcf_version != "4.1":
        raise AssertionError(f"unexpected VCF version: {result.vcf_version!r}")
    if not result.preservation_only or result.sample_count != EXPECTED_SAMPLES:
        raise AssertionError(
            f"expected preservation-only with {EXPECTED_SAMPLES} samples; "
            f"got preservation_only={result.preservation_only}, samples={result.sample_count}"
        )
    if result.source_record_count != EXPECTED_RECORDS:
        raise AssertionError(
            f"GENOMIQ counted {result.source_record_count} records; expected {EXPECTED_RECORDS}"
        )
    if result.parsed_records != 0 or result.allele_count != 0:
        raise AssertionError("preservation-only import must not invent allele interpretations")
    if result.analysis_ready or result.reference_checked or result.normalization_status != "not_run":
        raise AssertionError("unassessed VCF unexpectedly became analysis-ready")
    if result.declared_build == "GRCh37":
        raise AssertionError("b37/hs37d5 was incorrectly promoted to GRCh37")
    if not result.source_extraction_id or not result.parser_execution_id:
        raise AssertionError("full ingestion did not create extraction and parser execution IDs")

    with psycopg.connect(database_url) as conn:
        source = conn.execute(
            """
            SELECT count(*),
                   count(*) FILTER (WHERE retention = 'unparsed'),
                   count(*) FILTER (WHERE retained_line IS NULL)
            FROM wes_wgs.source_record
            WHERE source_extraction_id = %s
            """,
            (result.source_extraction_id,),
        ).fetchone()
        interpretation = conn.execute(
            """
            SELECT count(*),
                   count(*) FILTER (WHERE structural_disposition = 'unparsed'),
                   count(*) FILTER (WHERE record_state = 'NOT_ASSESSED'),
                   count(*) FILTER (WHERE record_state = 'INVALID'),
                   count(*) FILTER (
                       WHERE genotype_state <> 'MISSING' OR genotype_text IS NOT NULL
                   )
            FROM wes_wgs.parser_record_interpretation
            WHERE parser_execution_id = %s
            """,
            (result.parser_execution_id,),
        ).fetchone()
        execution = conn.execute(
            """
            SELECT execution_status, header_shape, build_result
            FROM wes_wgs.parser_execution
            WHERE parser_execution_id = %s
            """,
            (result.parser_execution_id,),
        ).fetchone()
        header = conn.execute(
            """
            SELECT line_text
            FROM wes_wgs.source_header_line
            WHERE source_extraction_id = %s AND left(line_text, 6) = '#CHROM'
            """,
            (result.source_extraction_id,),
        ).fetchone()
        allele_rows = conn.execute(
            """
            SELECT count(*)
            FROM wes_wgs.source_allele AS allele
            JOIN wes_wgs.source_record AS record USING (source_record_id)
            WHERE record.source_extraction_id = %s
            """,
            (result.source_extraction_id,),
        ).fetchone()[0]
        allele_interpretations = conn.execute(
            """
            SELECT count(*)
            FROM wes_wgs.parser_allele_interpretation
            WHERE parser_execution_id = %s
            """,
            (result.parser_execution_id,),
        ).fetchone()[0]
        storage_bytes = conn.execute(
            """
            SELECT pg_total_relation_size('wes_wgs.source_record')
                 + pg_total_relation_size('wes_wgs.parser_record_interpretation')
                 + pg_total_relation_size('wes_wgs.source_header_line')
            """
        ).fetchone()[0]

    if source != (EXPECTED_RECORDS, EXPECTED_RECORDS, 0):
        raise AssertionError(f"source rows were not fully retained: {source!r}")
    if interpretation[0] != EXPECTED_RECORDS or interpretation[1] != EXPECTED_RECORDS:
        raise AssertionError(f"parser coverage is incomplete: {interpretation!r}")
    if interpretation[2] + interpretation[3] != EXPECTED_RECORDS or interpretation[4] != 0:
        raise AssertionError(f"unexpected parser/genotype states: {interpretation!r}")
    if execution is None or execution[0] != "completed" or execution[1] != "unassessed":
        raise AssertionError(f"unexpected parser execution state: {execution!r}")
    if header is None:
        raise AssertionError("the original #CHROM header was not retained")
    header_samples = len(header[0].split("\t")) - 9
    if header_samples != EXPECTED_SAMPLES:
        raise AssertionError(f"stored #CHROM sample count is {header_samples}")
    if allele_rows != 0 or allele_interpretations != 0:
        raise AssertionError(
            f"preservation-only path created allele rows: {allele_rows}, {allele_interpretations}"
        )

    report = {
        "dataset": path.name,
        "sha256": actual_sha256,
        "compressed_bytes": path.stat().st_size,
        "vcf_version": result.vcf_version,
        "samples": result.sample_count,
        "declared_build": result.declared_build,
        "record_count_expected": EXPECTED_RECORDS,
        "record_count_ingested": source[0],
        "unparsed_source_rows": source[1],
        "parser_interpretation_rows": interpretation[0],
        "not_assessed_rows": interpretation[2],
        "invalid_rows": interpretation[3],
        "genotype_interpretations": interpretation[4],
        "source_allele_rows": allele_rows,
        "allele_interpretation_rows": allele_interpretations,
        "execution_status": execution[0],
        "header_shape": execution[1],
        "build_result": execution[2],
        "file_outcome": result.file_outcome,
        "analysis_ready": result.analysis_ready,
        "reference_checked": result.reference_checked,
        "normalization_status": result.normalization_status,
        "elapsed_seconds": round(elapsed, 3),
        "records_per_second": round(EXPECTED_RECORDS / elapsed, 2) if elapsed else None,
        "postgres_relation_bytes": storage_bytes,
        "source_extraction_id": result.source_extraction_id,
        "parser_execution_id": result.parser_execution_id,
    }
    Path("1000g-full-ingest-report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
