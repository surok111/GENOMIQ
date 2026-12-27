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
from pathlib import Path

from psycopg.pq import TransactionStatus

from wes_wgs_ingest.classify import is_sequence, same_base_text, vcf_integer
from wes_wgs_ingest.reference_manifest import (
    ReferenceTrustPolicy,
    canonical_manifest,
    parse_manifest,
    verify_provenance,
    verify_resources,
)
from wes_wgs_ingest import reference_resources as rr
from wes_wgs_schema.repository import (
    ReferenceValidation,
    complete_reference_validation,
    fail_reference_validation,
    get_reference_validation,
    get_reference_release_manifest,
    insert_reference_contig,
    insert_reference_contig_alias,
    insert_reference_release_manifest,
    insert_reference_sequence,
    insert_reference_validation,
    insert_reference_validation_allele,
    insert_reference_validation_record,
)

COMPARISON_PROFILE = "genomiq-ref-compare/1.8"
SOFTWARE_VERSION = "1"
VERIFIED_SOFTWARE_VERSION = "2-verified-fasta"
MANIFEST_NAME = "genomiq-reference-manifest/1"
_ASSEMBLIES = frozenset({"GRCh37", "GRCh38"})
_ELIGIBLE_CLASSES = frozenset({"snv", "small_indel"})


class ValidationError(RuntimeError):
    """The reference workflow refused the registration or the validation."""


class ReferenceValidationError(ValidationError):
    """A trusted reference could not be resolved or used. Safe for public results."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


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
    error_code: str | None = None
    reference_mode: str = "controlled"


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


def register_reference_release(
    conn,
    *,
    manifest: Mapping[str, object],
    resources: Mapping[str, bytes],
    trust_policy: ReferenceTrustPolicy,
) -> str:
    """Verify and bind a release to the existing reference registry.

    The caller owns the transaction and supplies an independently controlled
    approval policy. No rows are written before all verification succeeds.
    """
    _require_open_transaction(conn)
    manifest_text = canonical_manifest(manifest)
    release = parse_manifest(manifest_text)
    digest = verify_provenance(release, trust_policy)
    sequences = verify_resources(release, dict(resources))
    contigs = [
        ReferenceContig(c["name"], sequences[c["name"]], c["mitochondrial"], tuple(c["aliases"]))
        for c in release["contigs"]
    ]
    # A savepoint prevents partial registry writes if the caller catches an error.
    with conn.transaction():
        lock_key = hashlib.sha256(
            ("genomiq-reference-release:" + release["release_id"]).encode("ascii")
        ).hexdigest()
        _lock_digest(conn, lock_key)
        existing = get_reference_release_manifest(conn, release["release_id"])
        if existing is not None:
            if existing[1] != manifest_text or existing[2] != digest:
                raise ValidationError("release identifier is already bound to a different manifest")
            return str(existing[0])
        reference_id = register_reference(
            conn,
            assembly=release["assembly"],
            dataset_name=release["release_id"],
            dataset_version=release["source_version"],
            contigs=contigs,
        )
        insert_reference_release_manifest(
            conn,
            release_id=release["release_id"],
            reference_sequence_id=reference_id,
            schema_version=release["schema_version"],
            manifest_text=manifest_text,
            content_sha256=digest,
            approval_policy_id=trust_policy.policy_id,
        )
    return reference_id


def validate_execution(
    conn,
    parser_execution_id: str,
    reference_sequence_id: str | None = None,
    *,
    sequences: Mapping[str, str] | None = None,
    reference_release_id: str | None = None,
    fasta_path: str | Path | None = None,
    index_path: str | Path | None = None,
    index_id: str | None = None,
    rerun: bool = False,
    after_results: Callable[[str], None] | None = None,
) -> ValidationRun:
    """Validate sealed records using an approved release or controlled input.

    Supply release ID, FASTA path, index path and index ID for trusted access.
    The registry determines the reference sequence ID. An optional supplied
    sequence ID must agree. Legacy sequences are controlled input only and
    cannot be combined with a registered release request. Legacy results are
    never reused by the verified path.
    """
    _require_open_transaction(conn)
    trusted = any(value is not None for value in (reference_release_id, fasta_path, index_path, index_id))
    if trusted:
        if not reference_release_id:
            raise ReferenceValidationError("REFERENCE_RELEASE_REQUIRED", "a reference release ID is required")
        if sequences is not None:
            raise ReferenceValidationError("REFERENCE_INPUT_CONFLICT", "controlled sequences cannot accompany a release")
        if fasta_path is None or index_path is None or not index_id:
            raise ReferenceValidationError("REFERENCE_RESOURCE_UNAVAILABLE", "FASTA, index and index ID are required")
        try:
            reader = rr.open_registered_reference(conn, reference_release_id, fasta_path=fasta_path,
                                                  index_path=index_path, index_id=index_id)
        except rr.ReferenceNotRegistered:
            # Legacy references without an approved release envelope are not trusted.
            known = conn.execute(
                "SELECT 1 FROM wes_wgs.reference_sequence WHERE dataset_name = %s LIMIT 1",
                (reference_release_id,),
            ).fetchone()
            envelope = get_reference_release_manifest(conn, reference_release_id)
            if known or envelope:
                raise ReferenceValidationError("REFERENCE_NOT_APPROVED", "release is not approved or is inconsistent") from None
            raise ReferenceValidationError("REFERENCE_NOT_FOUND", "reference release was not found") from None
        except rr.ReferenceResourceError as exc:
            raise _resource_error(exc) from None
        with reader:
            if reference_sequence_id is not None and reference_sequence_id != reader.reference_sequence_id:
                raise ReferenceValidationError("REFERENCE_INPUT_CONFLICT", "reference sequence does not match release")
            return _validate_execution(conn, parser_execution_id, reader.reference_sequence_id,
                                       sequences=None, reader=reader, rerun=rerun, after_results=after_results)
    if not reference_sequence_id:
        raise ReferenceValidationError("REFERENCE_RELEASE_REQUIRED", "a reference release or controlled sequence ID is required")
    return _validate_execution(conn, parser_execution_id, reference_sequence_id, sequences=sequences,
                               reader=None, rerun=rerun, after_results=after_results)


def _resource_error(exc: rr.ReferenceResourceError) -> ReferenceValidationError:
    """Map filesystem failures to stable messages without exposing paths."""
    for kind, code, message in (
        (rr.FastaMissing, "REFERENCE_FASTA_MISSING", "registered FASTA is unavailable"),
        (rr.IndexMissing, "REFERENCE_INDEX_MISSING", "registered FASTA index is unavailable"),
        (rr.FastaContentMismatch, "REFERENCE_FASTA_INTEGRITY", "FASTA differs from the registered release"),
        (rr.IndexContentMismatch, "REFERENCE_INDEX_INTEGRITY", "index differs from the registered release"),
        (rr.InvalidIndex, "REFERENCE_INDEX_INVALID", "registered index is invalid or does not match FASTA"),
        (rr.ResourceChanged, "REFERENCE_CHANGED", "reference resource changed during validation"),
        (rr.InvalidInterval, "REFERENCE_INTERVAL_INVALID", "reference interval is invalid or exceeds the read limit"),
    ):
        if isinstance(exc, kind):
            return ReferenceValidationError(code, message)
    return ReferenceValidationError("REFERENCE_READ_FAILED", "reference resource could not be read")


def _validate_execution(conn, parser_execution_id: str, reference_sequence_id: str, *,
                        sequences: Mapping[str, str] | None, reader: rr.VerifiedReference | None,
                        rerun: bool, after_results: Callable[[str], None] | None) -> ValidationRun:
    execution = _lock_execution(conn, parser_execution_id)
    if execution["execution_status"] != "completed":
        raise ValidationError("reference validation cites a completed parser execution")
    reference = _lock_reference(conn, reference_sequence_id)
    _sequences_match_registration(conn, reference_sequence_id, sequences)
    existing = _matching_validations(conn, parser_execution_id, reference_sequence_id, verified=reader is not None)
    running = next((row for row in existing if row[1] == "running"), None)
    if running is not None:
        _check_reused_reference(reader)
        return _run_from_stored(conn, str(running[0]), reused=True)
    completed = [row for row in existing if row[1] == "completed"]
    if completed and not rerun:
        _check_reused_reference(reader)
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
            VERIFIED_SOFTWARE_VERSION if reader is not None else SOFTWARE_VERSION,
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
                reader,
            )
            if after_results is not None:
                after_results(validation_id)
            if reader is not None:
                reader.check_unchanged()
            complete_reference_validation(conn, validation_id)
    except rr.ReferenceResourceError as exc:
        fail_reference_validation(conn, validation_id)
        return ValidationRun(validation_id, execution["parser_execution_id"], execution["analysis_id"],
                             reference_sequence_id, "failed", False, 0, 0, _resource_error(exc).code,
                             "verified" if reader is not None else "controlled")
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
            reference_mode="verified" if reader is not None else "controlled",
        )
    except Exception:
        # The result savepoint has rolled back. Do not leave a running row if
        # the caller catches an unexpected exception and commits.
        if conn.info.transaction_status == TransactionStatus.INTRANS:
            fail_reference_validation(conn, validation_id)
        raise
    return ValidationRun(
        validation_id,
        execution["parser_execution_id"],
        execution["analysis_id"],
        reference_sequence_id,
        "completed",
        False,
        record_count,
        allele_count,
        reference_mode="verified" if reader is not None else "controlled",
    )


def _check_reused_reference(reader: rr.VerifiedReference | None) -> None:
    if reader is not None:
        try:
            reader.check_unchanged()
        except rr.ReferenceResourceError as exc:
            raise _resource_error(exc) from None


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


def _matching_validations(conn, parser_execution_id: str, reference_sequence_id: str, *, verified: bool):
    return conn.execute(
        """
        SELECT reference_validation_id, execution_status
        FROM wes_wgs.reference_validation
        WHERE parser_execution_id = %s
          AND reference_sequence_id = %s
          AND comparison_profile = %s
          AND (software_version = %s) = %s
        ORDER BY reference_validation_id
        FOR UPDATE
        """,
        (parser_execution_id, reference_sequence_id, COMPARISON_PROFILE, VERIFIED_SOFTWARE_VERSION, verified),
    ).fetchall()


def _write_results(conn, validation_id: str, execution: dict, reference: dict,
                   sequences: Mapping[str, str] | None, reader: rr.VerifiedReference | None):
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
            reader=reader,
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
    reader: rr.VerifiedReference | None = None,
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
    # VCF POS is 1-based. The FASTA API uses zero-based, half-open intervals.
    start = position - 1
    if reader is not None:
        expected = reader.read(contig["name"], start, start + len(ref_text))
    else:
        bases = None if sequences is None else sequences.get(contig["name"])
        if bases is None:
            return "unverified", mitochondrial, None, tuple(codes)
        expected = bases[start:end]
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
        reference_mode="verified" if stored.software_version == VERIFIED_SOFTWARE_VERSION else "controlled",
    )
