"""Streaming ingestion of the GenomIQ MVP VCF contract into the WES/WGS store."""

from wes_wgs_ingest.model import Finding, IngestError, Inspection
from wes_wgs_ingest.parse import CONTRACT_ID, CONTRACT_VERSION, inspect_vcf
from wes_wgs_ingest.persist import IngestResult, ingest_vcf

__all__ = [
    "CONTRACT_ID",
    "CONTRACT_VERSION",
    "Finding",
    "IngestError",
    "IngestResult",
    "Inspection",
    "ingest_vcf",
    "inspect_vcf",
]
