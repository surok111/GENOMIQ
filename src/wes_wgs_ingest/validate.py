"""Compare one completed parser execution with one registered reference.

The caller owns the transaction. ``register_reference`` and
``validate_execution`` do not commit. Reference bases stay outside
PostgreSQL. The manifest and its checksum are the stored identity.

A validation cites that execution's analysis and artifact. Source rows and
parser interpretations are not updated. ``current_evaluation_id`` and
``file_outcome`` are not written. Normalization is not started.

``passed`` on an allele is the section 2 eligibility case after a matching
in-contig REF. ``failed`` is a comparison or coordinate failure.
``unverified`` records that no successful base match was made. A build
mismatch is not a REF mismatch and is not compared. A missing base string
is not a REF mismatch. A failed validation keeps its id. A retry inserts
a new id.
"""

from __future__ import annotations

import hashlib
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from psycopg.pq import TransactionStatus

from wes_wgs_ingest.classify import is_sequence, same_base_text, vcf_integer
from wes_wgs_schema.repository import (
    ReferenceValidation,
    complete_reference_validation,
    fail_reference_validation,
    get_reference_validation,
    insert_reference_contig,
    insert_reference_contig_alias,
    insert_reference_sequence,
    insert_reference_validation,
    insert_reference_validation_allele,
    insert_reference_validation_record,
)

COMPARISON_PROFILE = "genomiq-ref-compare/1.8"
SOFTWARE_VERSION = "1"
MANIFEST_NAME = "genomiq-reference-manifest/1"
_ASSEMBLIES = frozenset({"GRCh37", "GRCh38"})
_ELIGIBLE_CLASSES = frozenset({"snv", "small_indel"})


class ValidationError(RuntimeError):
    """The reference workflow refused the registration or the validation."""


@dataclass(frozen=True)
class ReferenceContig:
    name: str
    bases: str
    mitochondrial: bool = False
    aliases: tuple[str, ...] = ()


@dataclass(frozen=True)
class ValidationRun:
    reference_validation_id: str
    parser_execution_id: str
    analysis_id: str
    reference_sequence_id: str
    execution_status: str
    reused: bool
    record_count: int
    allele_count: int


def register_reference(
    conn,
    *,
    assembly: str,
    dataset_name: str,
    dataset_version: str,
    contigs: tuple[ReferenceContig, ...] | list[ReferenceContig],
) -> str:
    """Insert the manifest or return the sequence that already has its digest."""
    _require_open_transaction(conn)
    if assembly not in _ASSEMBLIES:
        raise ValidationError("reference assembly must be GRCh37 or GRCh38")
    _identifier(dataset_name, "dataset_name")
    _identifier(dataset_version, "dataset_version")
    if not contigs:
        raise ValidationError("a reference has at least one contig")
    ordered = tuple(sorted(contigs, key=lambda item: item.name.encode("utf-8")))
    manifest = _manifest(assembly, dataset_name, dataset_version, ordered)
    digest = hashlib.sha256(manifest.encode("utf-8")).hexdigest()
    _lock_digest(conn, digest)
    existing = conn.execute(
        """
        SELECT reference_sequence_id, assembly
        FROM wes_wgs.reference_sequence
        WHERE content_sha256 = %s
        FOR SHARE
        """,
        (digest,),
    ).fetchone()
    if existing is not None:
        if existing[1] != assembly:
            raise ValidationError("reference digest is already stored for another assembly")
        return str(existing[0])
    reference_id = str(uuid.uuid4())
    insert_reference_sequence(
        conn,
        reference_id,
        assembly=assembly,
        dataset_name=dataset_name,
        dataset_version=dataset_version,
        contig_count=len(ordered),
        manifest_text=manifest,
        content_sha256=digest,
    )
    for contig in ordered:
        insert_reference_contig(
            conn,
            reference_id,
            contig_name=contig.name,
            contig_length=len(contig.bases),
            mitochondrial=contig.mitochondrial,
            sequence_sha256=hashlib.sha256(contig.bases.encode("utf-8")).hexdigest(),
            alias_count=len(contig.aliases),
        )
        for alias in sorted(contig.aliases, key=lambda item: item.encode("utf-8")):
            insert_reference_contig_alias(conn, reference_id, contig.name, alias)
    return reference_id


def validate_execution(
    conn,
    parser_execution_id: str,
    reference_sequence_id: str,
    *,
    sequences: Mapping[str, str] | None = None,
    rerun: bool = False,
    after_results: Callable[[str], None] | None = None,
) -> ValidationRun:
    """Validate the execution's sealed records against the registered reference.

    A running validation for this execution and reference is returned. A
    completed one is returned unless ``rerun`` is set. A failed validation
    stays. ``sequences`` maps a contig name to the uppercase base string
    named by that contig's checksum. Omitting a contig does not invent a
    mismatch. ``after_results`` runs after the result rows and before
    completion. A ``ValidationError`` from that work rolls the result rows
    back and marks this validation failed.
    """
    _require_open_transaction(conn)
    execution = _lock_execution(conn, parser_execution_id)
    if execution["execution_status"] != "completed":
        raise ValidationError("reference validation cites a completed parser execution")
    reference = _lock_reference(conn, reference_sequence_id)
    _sequences_match_registration(conn, reference_sequence_id, sequences)
    existing = _matching_validations(conn, parser_execution_id, reference_sequence_id)
    running = next((row for row in existing if row[1] == "running"), None)
    if running is not None:
        return _run_from_stored(conn, str(running[0]), reused=True)
    completed = [row for row in existing if row[1] == "completed"]
    if completed and not rerun:
        return _run_from_stored(conn, str(completed[0][0]), reused=True)
    validation_id = str(uuid.uuid4())
    insert_reference_validation(
        conn,
        ReferenceValidation(
            validation_id,
            execution["parser_execution_id"],
            execution["analysis_id"],
            execution["source_artifact_id"],
            reference_sequence_id,
            "running",
            COMPARISON_PROFILE,
            SOFTWARE_VERSION,
        ),
    )
    try:
        with conn.transaction():
            record_count, allele_count = _write_results(
                conn,
                validation_id,
                execution,
                reference,
                sequences,
            )
            if after_results is not None:
                after_results(validation_id)
            complete_reference_validation(conn, validation_id)
    except ValidationError:
        fail_reference_validation(conn, validation_id)
        return ValidationRun(
            validation_id,
            execution["parser_execution_id"],
            execution["analysis_id"],
            reference_sequence_id,
            "failed",
            False,
            0,
            0,
        )
    return ValidationRun(
        validation_id,
        execution["parser_execution_id"],
        execution["analysis_id"],
        reference_sequence_id,
        "completed",
        False,
        record_count,
        allele_count,
    )


def _require_open_transaction(conn) -> None:
    if conn.info.transaction_status != TransactionStatus.INTRANS:
        raise ValidationError(
            "the reference workflow joins the caller's transaction and does not start or commit one"
        )


def _identifier(value: str, label: str) -> None:
    if not value or any(ord(char) < 0x21 or ord(char) > 0x7E or char == "=" for char in value):
        raise ValidationError(f"reference {label} is not a manifest identifier")


def _lock_digest(conn, digest: str) -> None:
    key = int.from_bytes(bytes.fromhex(digest[:16]), "big", signed=True)
    conn.execute("SELECT pg_advisory_xact_lock(%s)", (key,))


def _manifest(
    assembly: str,
    dataset_name: str,
    dataset_version: str,
    contigs: tuple[ReferenceContig, ...],
) -> str:
    lines = [
        MANIFEST_NAME,
        f"assembly={assembly}",
        f"dataset_name={dataset_name}",
        f"dataset_version={dataset_version}",
        f"contig_count={len(contigs)}",
        "contigs:",
    ]
    seen: set[str] = set()
    for contig in contigs:
        _identifier(contig.name, "contig name")
        if contig.name in seen:
            raise ValidationError("reference contig names are unique")
        seen.add(contig.name)
        if not contig.bases or any(base not in "ACGTN" for base in contig.bases):
            raise ValidationError("reference bases are uppercase A, C, G, T, and N")
        aliases = tuple(sorted(contig.aliases, key=lambda item: item.encode("utf-8")))
        if len(set(aliases)) != len(aliases):
            raise ValidationError("reference aliases are unique")
        for alias in aliases:
            _identifier(alias, "alias")
            if alias == contig.name or alias in seen:
                raise ValidationError("a reference alias cannot repeat a contig name")
            seen.add(alias)
        digest = hashlib.sha256(contig.bases.encode("utf-8")).hexdigest()
        lines.append(
            "contig\t{0}\t{1}\t{2}\t{3}\t{4}".format(
                contig.name,
                len(contig.bases),
                "1" if contig.mitochondrial else "0",
                digest,
                len(aliases),
            )
        )
        lines.extend(f"alias\t{alias}" for alias in aliases)
    return "\n".join(lines) + "\n"


def _lock_execution(conn, parser_execution_id: str) -> dict[str, str | None]:
    row = conn.execute(
        """
        SELECT execution.parser_execution_id, execution.analysis_id, execution.source_artifact_id,
               execution.source_extraction_id, execution.execution_status, artifact.declared_build
        FROM wes_wgs.parser_execution AS execution
        JOIN wes_wgs.source_artifact AS artifact
          ON artifact.source_artifact_id = execution.source_artifact_id
        WHERE execution.parser_execution_id = %s
        FOR UPDATE OF execution
        """,
        (parser_execution_id,),
    ).fetchone()
    if row is None:
        raise ValidationError("parser execution does not exist")
    return {
        "parser_execution_id": str(row[0]),
        "analysis_id": str(row[1]),
        "source_artifact_id": str(row[2]),
        "source_extraction_id": str(row[3]),
        "execution_status": row[4],
        "declared_build": row[5],
    }


def _lock_reference(conn, reference_sequence_id: str) -> dict[str, str]:
    row = conn.execute(
        """
        SELECT reference_sequence_id, assembly
        FROM wes_wgs.reference_sequence
        WHERE reference_sequence_id = %s
        FOR SHARE
        """,
        (reference_sequence_id,),
    ).fetchone()
    if row is None:
        raise ValidationError("reference sequence does not exist")
    return {"reference_sequence_id": str(row[0]), "assembly": row[1]}


def _sequences_match_registration(conn, reference_sequence_id: str, sequences: Mapping[str, str] | None) -> None:
    if not sequences:
        return
    rows = conn.execute(
        """
        SELECT contig_name, sequence_sha256
        FROM wes_wgs.reference_contig
        WHERE reference_sequence_id = %s
        """,
        (reference_sequence_id,),
    ).fetchall()
    known = {row[0]: str(row[1]).strip() for row in rows}
    for name, bases in sequences.items():
        if name not in known:
            raise ValidationError("reference bases name a contig that is not registered")
        digest = hashlib.sha256(bases.encode("utf-8")).hexdigest()
        if digest != known[name]:
            raise ValidationError("reference bases do not match the registered contig checksum")


def _matching_validations(conn, parser_execution_id: str, reference_sequence_id: str):
    return conn.execute(
        """
        SELECT reference_validation_id, execution_status
        FROM wes_wgs.reference_validation
        WHERE parser_execution_id = %s
          AND reference_sequence_id = %s
          AND comparison_profile = %s
        ORDER BY reference_validation_id
        FOR UPDATE
        """,
        (parser_execution_id, reference_sequence_id, COMPARISON_PROFILE),
    ).fetchall()


def _write_results(conn, validation_id: str, execution: dict, reference: dict, sequences: Mapping[str, str] | None):
    contigs = _contig_index(conn, reference["reference_sequence_id"])
    records = conn.execute(
        """
        SELECT source_record_id, retention, chrom, pos_text, ref_text, alt_text
        FROM wes_wgs.source_record
        WHERE source_extraction_id = %s
        ORDER BY line_number
        """,
        (execution["source_extraction_id"],),
    ).fetchall()
    alleles = conn.execute(
        """
        SELECT allele.source_allele_id, allele.source_record_id,
               interpretation.allele_state, interpretation.primary_class,
               interpretation.allele_reasons, record_interpretation.blocking_svtype
        FROM wes_wgs.source_allele AS allele
        JOIN wes_wgs.source_record AS record
          ON record.source_record_id = allele.source_record_id
        LEFT JOIN wes_wgs.parser_allele_interpretation AS interpretation
          ON interpretation.parser_execution_id = %s
         AND interpretation.source_allele_id = allele.source_allele_id
        LEFT JOIN wes_wgs.parser_record_interpretation AS record_interpretation
          ON record_interpretation.parser_execution_id = %s
         AND record_interpretation.source_record_id = allele.source_record_id
        WHERE record.source_extraction_id = %s
        ORDER BY record.line_number, allele.alt_index
        """,
        (
            execution["parser_execution_id"],
            execution["parser_execution_id"],
            execution["source_extraction_id"],
        ),
    ).fetchall()
    by_record: dict[str, list] = {}
    for row in alleles:
        by_record.setdefault(str(row[1]), []).append(row)
    identity = _identity(execution["declared_build"], reference["assembly"])
    record_count = 0
    allele_count = 0
    for row in records:
        record_id = str(row[0])
        result, mitochondrial, disposition, codes = _record_result(
            retention=row[1],
            chrom=row[2],
            pos_text=row[3],
            ref_text=row[4],
            alt_text=row[5],
            contigs=contigs,
            sequences=sequences,
            identity=identity,
        )
        insert_reference_validation_record(
            conn,
            validation_id,
            record_id,
            result=result,
            mitochondrial=mitochondrial,
            internal_disposition=disposition,
            finding_codes=codes,
        )
        record_count += 1
        for allele in by_record.get(record_id, []):
            insert_reference_validation_allele(
                conn,
                validation_id,
                str(allele[0]),
                result=_allele_result(
                    result,
                    mitochondrial,
                    allele_state=allele[2],
                    primary_class=allele[3],
                    reasons=tuple(allele[4] or ()),
                    blocking_svtype=bool(allele[5]),
                ),
            )
            allele_count += 1
    return record_count, allele_count


def _contig_index(conn, reference_sequence_id: str) -> dict[str, dict]:
    rows = conn.execute(
        """
        SELECT contig_name, contig_length, mitochondrial
        FROM wes_wgs.reference_contig
        WHERE reference_sequence_id = %s
        ORDER BY contig_name
        """,
        (reference_sequence_id,),
    ).fetchall()
    index = {
        row[0]: {"name": row[0], "length": int(row[1]), "mitochondrial": bool(row[2])}
        for row in rows
    }
    aliases = conn.execute(
        """
        SELECT alias, contig_name
        FROM wes_wgs.reference_contig_alias
        WHERE reference_sequence_id = %s
        ORDER BY alias
        """,
        (reference_sequence_id,),
    ).fetchall()
    for alias, contig_name in aliases:
        index[alias] = index[contig_name]
    return index


def _identity(declared_build: str | None, assembly: str) -> str:
    if declared_build not in _ASSEMBLIES:
        return "build_missing"
    if declared_build != assembly:
        return "build_mismatch"
    return "matched"


def _record_result(
    *,
    retention: str,
    chrom: str | None,
    pos_text: str | None,
    ref_text: str | None,
    alt_text: str | None,
    contigs: dict[str, dict],
    sequences: Mapping[str, str] | None,
    identity: str,
) -> tuple[str, bool, str | None, tuple[str, ...]]:
    if identity == "build_mismatch":
        return "unverified", False, None, ("VCF_REFERENCE_BUILD_MISMATCH",)
    if identity == "build_missing":
        return "unverified", False, None, ("VCF_BUILD_MISSING",)
    if retention != "parsed":
        return "unverified", False, None, ()
    if not chrom or not pos_text or not ref_text:
        return "unverified", False, None, ("REC_FIELD_TYPE",)
    contig = contigs.get(chrom)
    if contig is None:
        return "unverified", False, None, ("REC_CONTIG_UNKNOWN",)
    mitochondrial = bool(contig["mitochondrial"])
    codes: list[str] = []
    if mitochondrial:
        codes.append("REC_CONTIG_MITO")
    if alt_text == ".":
        codes.append("REC_NO_ALTERNATE")
        return "unverified", mitochondrial, None, tuple(codes)
    if not is_sequence(ref_text):
        codes.append("REC_FIELD_TYPE")
        return "unverified", mitochondrial, None, tuple(codes)
    position = vcf_integer(pos_text)
    if position is None:
        codes.append("REC_FIELD_TYPE")
        return "unverified", mitochondrial, None, tuple(codes)
    length = int(contig["length"])
    if position < 0 or position > length + 1:
        codes.append("REC_POS_OUT_OF_RANGE")
        return "failed", mitochondrial, None, tuple(codes)
    if position == 0 or position == length + 1:
        return "unverified", mitochondrial, "no_reference_base", tuple(codes)
    end = position + len(ref_text) - 1
    if end > length:
        codes.append("REC_REF_INTERVAL_OUT_OF_RANGE")
        return "failed", mitochondrial, None, tuple(codes)
    bases = None if sequences is None else sequences.get(contig["name"])
    if bases is None:
        return "unverified", mitochondrial, None, tuple(codes)
    expected = bases[position - 1 : end]
    if not same_base_text(ref_text, expected):
        codes.append("REC_REF_MISMATCH")
        return "failed", mitochondrial, None, tuple(codes)
    return "passed", mitochondrial, None, tuple(codes)


def _allele_result(
    record_result: str,
    mitochondrial: bool,
    *,
    allele_state: str | None,
    primary_class: str | None,
    reasons: tuple[str, ...],
    blocking_svtype: bool,
) -> str:
    if record_result == "failed":
        return "failed"
    if record_result != "passed" or mitochondrial or blocking_svtype:
        return "unverified"
    if (
        allele_state == "USABLE"
        and primary_class in _ELIGIBLE_CLASSES
        and not reasons
    ):
        return "passed"
    return "unverified"


def _run_from_stored(conn, reference_validation_id: str, *, reused: bool) -> ValidationRun:
    stored = get_reference_validation(conn, reference_validation_id)
    if stored is None:
        raise ValidationError("reference validation was not stored")
    records = conn.execute(
        """
        SELECT count(*)
        FROM wes_wgs.reference_validation_record
        WHERE reference_validation_id = %s
        """,
        (reference_validation_id,),
    ).fetchone()[0]
    alleles = conn.execute(
        """
        SELECT count(*)
        FROM wes_wgs.reference_validation_allele
        WHERE reference_validation_id = %s
        """,
        (reference_validation_id,),
    ).fetchone()[0]
    return ValidationRun(
        stored.reference_validation_id,
        stored.parser_execution_id,
        stored.analysis_id,
        stored.reference_sequence_id,
        stored.execution_status,
        reused,
        int(records),
        int(alleles),
    )
