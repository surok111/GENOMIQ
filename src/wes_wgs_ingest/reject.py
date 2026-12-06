"""Persist a file-level rejection without turning a suffix into content.

The caller owns the transaction. ``persist_file_level_rejection`` does not
commit it. ``derivation`` is the classification this module stores. The
database does not prove that classification.
"""

from __future__ import annotations

from pathlib import Path

from wes_wgs_schema.repository import record_file_level_rejection

_SUFFIX_CLASSES = ("bam", "cram", "fastq", "fq", "fasta", "fa", "sam")
_CONTENT_CODES = frozenset({"VCF_NOT_VCF", "VCF_HEADER_COLUMNS", "VCF_NO_DATA_RECORDS"})


class RejectionError(RuntimeError):
    """The file-level rejection was not stored."""


def classification_for_path(path: Path, rejection_code: str) -> tuple[str, str]:
    """Return ``(derivation, suffix_class)`` for one writer classification."""
    name = path.name.lower()
    if name.endswith(".bcf") or name.endswith(".ped"):
        raise RejectionError("file-level rejection code is not durable")
    for suffix in _SUFFIX_CLASSES:
        if name.endswith("." + suffix):
            if rejection_code != "VCF_NOT_VCF":
                raise RejectionError("a filename suffix is not a content-derived rejection")
            return "suffix", suffix
    if rejection_code not in _CONTENT_CODES:
        raise RejectionError("file-level rejection code is not durable")
    return "content", ""


def persist_file_level_rejection(
    conn,
    *,
    path: Path,
    rejection_code: str,
    file_level_rejection_id: str,
    source_artifact_id: str,
    extraction_profile_id: str,
    content_sha256: str | None = None,
    byte_size: int | None = None,
    ingestion_profile_version: str | None = None,
    vcf_version: str | None = None,
    declared_build: str | None = None,
) -> str:
    """Record the rejection using the path classification, not the filename bytes."""
    derivation, suffix_class = classification_for_path(path, rejection_code)
    return record_file_level_rejection(
        conn,
        file_level_rejection_id=file_level_rejection_id,
        source_artifact_id=source_artifact_id,
        extraction_profile_id=extraction_profile_id,
        rejection_code=rejection_code,
        derivation=derivation,
        suffix_class=suffix_class,
        content_sha256=content_sha256,
        byte_size=byte_size,
        ingestion_profile_version=ingestion_profile_version,
        vcf_version=vcf_version,
        declared_build=declared_build,
    )
