#!/usr/bin/env python3
"""Validate official GIAB VCF archives and exercise GENOMIQ's structural parser."""
from __future__ import annotations

import gzip
import hashlib
import json
import sys
from pathlib import Path


def inspect(path: Path) -> dict:
    digest = hashlib.sha256()
    with path.open("rb") as raw:
        for block in iter(lambda: raw.read(1024 * 1024), b""):
            digest.update(block)

    header_lines: list[str] = []
    record_count = 0
    sample_names: list[str] = []
    column_count = None
    fileformat = None
    references: list[str] = []
    contigs: list[str] = []
    chromosome_counts: dict[str, int] = {}

    # Reading to EOF verifies the gzip stream and its CRC/trailer.
    with gzip.open(path, "rt", encoding="utf-8", errors="strict", newline="") as stream:
        for line_number, line in enumerate(stream, 1):
            line = line.rstrip("\r\n")
            if not line:
                continue
            if line.startswith("##"):
                if line.startswith("##fileformat="):
                    fileformat = line.split("=", 1)[1]
                if line.startswith("##reference="):
                    references.append(line.split("=", 1)[1])
                if line.startswith("##contig="):
                    contigs.append(line)
                header_lines.append(line)
                continue
            if line.startswith("#CHROM"):
                fields = line.split("\t")
                column_count = len(fields)
                sample_names = fields[9:]
                header_lines.append(line)
                continue
            if line.startswith("#"):
                raise ValueError(f"unexpected header line {line_number}: {line[:120]}")
            if column_count is None:
                raise ValueError(f"record before #CHROM header at line {line_number}")
            fields = line.split("\t")
            if len(fields) != column_count:
                raise ValueError(
                    f"line {line_number}: expected {column_count} columns, got {len(fields)}"
                )
            if len(fields) < 8 or not fields[0] or not fields[3] or not fields[4]:
                raise ValueError(f"line {line_number}: missing required VCF fields")
            try:
                pos = int(fields[1])
            except ValueError as exc:
                raise ValueError(f"line {line_number}: non-integer POS {fields[1]!r}") from exc
            if pos < 1:
                raise ValueError(f"line {line_number}: POS must be >= 1")
            chromosome_counts[fields[0]] = chromosome_counts.get(fields[0], 0) + 1
            record_count += 1

    if fileformat not in {"VCFv4.2", "VCFv4.3", "VCFv4.4", "VCFv4.5"}:
        raise ValueError(f"unsupported or missing VCF fileformat: {fileformat!r}")
    header_text = "\n".join(header_lines)
    if "GRCh38" not in header_text and not any("assembly=GRCh38" in c for c in contigs):
        raise ValueError("GRCh38 assembly is not explicitly identified in VCF header")
    if column_count is None:
        raise ValueError("missing #CHROM header")
    if record_count == 0:
        raise ValueError("VCF contains no variant records")

    return {
        "filename": path.name,
        "compressed_bytes": path.stat().st_size,
        "sha256": digest.hexdigest(),
        "gzip_integrity": "PASS",
        "vcf_version": fileformat,
        "column_count": column_count,
        "sample_count": len(sample_names),
        "samples": sample_names,
        "variant_records": record_count,
        "contigs_declared": len(contigs),
        "contig_record_counts": chromosome_counts,
        "reference_lines": references,
        "assembly_identified_as_GRCh38": True,
    }


def exercise_genomiq_parser(path: Path, expected_records: int) -> dict:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from wes_wgs_ingest.parse import ParseSession

    # HG002 GIAB is a germline benchmark. This is an explicit test input
    # assertion, not a biological conclusion made by the parser.
    session = ParseSession(path, germline="true")
    session.set_retain_records(False)
    for _record in session.records():
        pass
    result = session.finish()
    if not result.complete:
        raise AssertionError("GENOMIQ parser did not complete the CMRG VCF")
    if result.parsed_records != expected_records:
        raise AssertionError(
            f"GENOMIQ parsed {result.parsed_records} records; expected {expected_records}"
        )
    if result.vcf_version != "4.2":
        raise AssertionError(f"GENOMIQ reported unexpected version {result.vcf_version!r}")
    if result.declared_build != "GRCh38":
        raise AssertionError(f"GENOMIQ did not resolve GRCh38: {result.declared_build!r}")
    return {
        "contract_version": result.contract_version,
        "complete": result.complete,
        "file_outcome": result.file_outcome,
        "structural_outcome": result.structural_outcome,
        "reference_status": result.reference_status,
        "normalization_status": result.normalization_status,
        "analysis_ready": result.analysis_ready,
        "vcf_version": result.vcf_version,
        "declared_build": result.declared_build,
        "parsed_records": result.parsed_records,
        "allele_count": result.allele_count,
        "finding_codes": [finding.code for finding in result.findings],
    }


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "giab-data")
    names = (
        "HG002_GRCh38_1_22_v4.2.1_benchmark.vcf.gz",
        "HG002_GRCh38_CMRG_smallvar_v1.00.vcf.gz",
    )
    reports = []
    for name in names:
        path = root / name
        if not path.is_file() or path.stat().st_size == 0:
            raise SystemExit(f"missing or empty dataset: {path}")
        reports.append(inspect(path))

    cmrg_path = root / names[1]
    parser_report = exercise_genomiq_parser(cmrg_path, reports[1]["variant_records"])
    output = {"datasets": reports, "genomiq_parser_cmrg": parser_report}
    (root / "giab-validation-report.json").write_text(
        json.dumps(output, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
