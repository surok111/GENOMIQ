"""Normalize one allele for one analysis.

The caller owns the transaction. ``normalize_allele`` does not commit. Its
first write is ``normalization_request``. The same request id and the same
payload hash return the stored link. A different hash writes nothing.

A successful link cites one completed execution, one eligible interpretation,
and one completed reference validation whose allele result is ``passed``.
The variant identity is the declared build, the registered contig name, and
the parsimonious left-aligned REF/ALT. The registered sequence is supplied by
the caller and checked against that contig's stored checksum. It is not
stored, and another assembly is not inferred. Source rows, parser
interpretations, and reference-validation rows are not updated.
``current_evaluation_id``, ``file_outcome``, and observations are not written.
A ``SUCCEEDED`` link commits while both clinical fields remain null.
"""

from __future__ import annotations

import hashlib
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from psycopg.pq import TransactionStatus

from wes_wgs_ingest.classify import same_base_text
from wes_wgs_schema.repository import (
    get_normalization_link,
    get_normalization_request,
    insert_normalization_link,
    insert_normalization_request,
    insert_normalized_variant,
    NormalizationLink,
    NormalizationRequest,
    NormalizedVariant,
    supersede_normalization_link,
)

METHOD_NAME = "genomiq-wes-wgs-normalize"
METHOD_VERSION = "1"
_BUILDS = frozenset({"GRCh37", "GRCh38"})
_ELIGIBLE_CLASSES = frozenset({"snv", "small_indel"})
_STATUSES = frozenset({"SUCCEEDED", "FAILED", "BLOCKED", "NOT_ASSESSED"})


class NormalizationError(RuntimeError):
    """The normalization workflow refused the request or wrote nothing."""


@dataclass(frozen=True)
class NormalizationRun:
    normalization_request_id: str
    normalization_link_id: str
    analysis_id: str
    parser_execution_id: str
    source_allele_id: str
    normalization_status: str
    normalized_variant_id: str | None
    reference_build: str | None
    reference_validation_id: str | None
    contig: str | None
    position: int | None
    ref_allele: str | None
    alt_allele: str | None
    reused: bool


@dataclass(frozen=True)
class _Outcome:
    status: str
    reference_validation_id: str | None = None
    reference_build: str | None = None
    normalized_variant_id: str | None = None
    contig: str | None = None
    position: int | None = None
    ref_allele: str | None = None
    alt_allele: str | None = None


def normalize_allele(
    conn,
    *,
    analysis_id: str,
    parser_execution_id: str,
    source_allele_id: str,
    normalization_request_id: str,
    normalization_link_id: str,
    normalized_variant_id: str | None = None,
    reference_validation_id: str | None = None,
    sequences: Mapping[str, str] | None = None,
    method_name: str = METHOD_NAME,
    method_version: str = METHOD_VERSION,
    supersede: bool = False,
    after_link: Callable[[str], None] | None = None,
) -> NormalizationRun:
    """Record one normalization attempt for one source allele.

    ``normalization_request_id`` and ``normalization_link_id`` are supplied by
    the caller. ``normalized_variant_id`` is used only when the allele is
    eligible and the cited validation passed. ``supersede`` replaces this
    analysis's current success for the allele in the same transaction. Another
    analysis is left unchanged. ``sequences`` maps a canonical contig name to
    the registered bases for that validation. ``after_link`` runs after the
    link insert and before the function returns.
    """
    _require_open_transaction(conn)
    if not normalization_request_id or not method_name or not method_version:
        raise NormalizationError("normalization request, method name, and version are required")
    link_id = _uuid_text(normalization_link_id, "normalization_link_id")
    variant_id = (
        None
        if normalized_variant_id is None
        else _uuid_text(normalized_variant_id, "normalized_variant_id")
    )
    execution = _lock_execution(conn, parser_execution_id)
    if execution["analysis_id"] != _uuid_text(analysis_id, "analysis_id"):
        raise NormalizationError("normalization cites the execution's own analysis")
    if execution["execution_status"] != "completed":
        raise NormalizationError("normalization cites a completed parser execution")
    _require_analysis_source(conn, execution["analysis_id"], execution["source_artifact_id"])
    allele = _lock_allele(conn, execution, source_allele_id)
    if allele["source_extraction_id"] != execution["source_extraction_id"]:
        raise NormalizationError("the execution extraction does not contain the allele")
    outcome = _outcome(
        conn,
        execution=execution,
        allele=allele,
        reference_validation_id=reference_validation_id,
        normalized_variant_id=variant_id,
        sequences=sequences,
    )
    if outcome.status not in _STATUSES:
        raise NormalizationError("normalization status is not a stored attempt")
    digest = _payload_sha256(
        analysis_id=execution["analysis_id"],
        parser_execution_id=execution["parser_execution_id"],
        source_extraction_id=execution["source_extraction_id"],
        source_allele_id=allele["source_allele_id"],
        method_name=method_name,
        method_version=method_version,
        status=outcome.status,
        normalization_link_id=link_id,
        outcome=outcome,
    )
    current = _lock_current_success(conn, execution["analysis_id"], allele["source_allele_id"])
    stored = get_normalization_request(conn, execution["analysis_id"], normalization_request_id)
    if stored is not None:
        if stored.payload_sha256 != digest:
            raise NormalizationError("normalization payload does not match")
        return _run_from_stored(conn, stored, reused=True)
    if outcome.status == "SUCCEEDED" and current and not supersede:
        raise NormalizationError(
            "a second SUCCEEDED link requires the current link to be superseded in this transaction"
        )
    if outcome.status == "SUCCEEDED":
        _reserve_variant(conn, outcome)
    insert_normalization_request(
        conn,
        NormalizationRequest(
            execution["analysis_id"],
            normalization_request_id,
            digest,
            link_id,
        ),
    )
    if outcome.status == "SUCCEEDED" and supersede:
        for existing_id in current:
            supersede_normalization_link(conn, existing_id)
    if outcome.status == "SUCCEEDED":
        _insert_variant_if_absent(conn, outcome)
    insert_normalization_link(
        conn,
        NormalizationLink(
            link_id,
            allele["source_allele_id"],
            execution["analysis_id"],
            execution["parser_execution_id"],
            method_name,
            method_version,
            outcome.status,
            outcome.normalized_variant_id,
            outcome.reference_build,
            outcome.reference_validation_id,
        ),
    )
    if after_link is not None:
        after_link(link_id)
    return NormalizationRun(
        normalization_request_id,
        link_id,
        execution["analysis_id"],
        execution["parser_execution_id"],
        allele["source_allele_id"],
        outcome.status,
        outcome.normalized_variant_id,
        outcome.reference_build,
        outcome.reference_validation_id,
        outcome.contig,
        outcome.position,
        outcome.ref_allele,
        outcome.alt_allele,
        False,
    )


def left_align(position: int, ref: str, alt: str, contig: str) -> tuple[int, str, str]:
    """Return the parsimonious left-aligned allele on ``contig``.

    Legacy VCF adapter only. For verified interbase normalization use
    sequence_normalize.normalize. ``position`` is 1-based. Shared ending bases are removed, including a
    removal that empties one allele, and the reference base to the left is
    then copied onto both alleles. At position 1, one empty allele is restored
    by appending the reference base at the right edge of the remaining REF.
    That anchor is not trimmed away. A shared prefix is removed only while
    both alleles keep one base. The declared build is not changed.
    """
    ref_text = ref.upper()
    alt_text = alt.upper()
    if (type(position) is not int or position < 1 or not ref_text or not alt_text
            or ref_text == alt_text or position - 1 + len(ref_text) > len(contig)
            or any(base not in "ACGTN" for base in ref_text + alt_text)
            or contig[position - 1:position - 1 + len(ref_text)].upper() != ref_text):
        raise NormalizationError("the allele has no parsimonious REF and ALT on its declared build")
    guard = len(contig) + 2
    while guard:
        guard -= 1
        while ref_text and alt_text and ref_text[-1] == alt_text[-1]:
            ref_text = ref_text[:-1]
            alt_text = alt_text[:-1]
        one_empty = bool(ref_text) != bool(alt_text)
        if one_empty and position > 1:
            position -= 1
            base = contig[position - 1]
            ref_text = base + ref_text
            alt_text = base + alt_text
            continue
        if one_empty and position == 1:
            right = (position - 1) + len(ref_text)
            if 0 <= right < len(contig):
                base = contig[right]
                ref_text = ref_text + base
                alt_text = alt_text + base
            break
        break
    else:
        raise NormalizationError("the allele has no parsimonious REF and ALT on its declared build")
    while len(ref_text) > 1 and len(alt_text) > 1 and ref_text[0] == alt_text[0]:
        ref_text = ref_text[1:]
        alt_text = alt_text[1:]
        position += 1
    if (
        position < 1
        or position - 1 + len(ref_text) > len(contig)
        or not ref_text
        or not alt_text
        or ref_text == alt_text
        or any(base not in "ACGTN" for base in ref_text + alt_text)
    ):
        raise NormalizationError("the allele has no parsimonious REF and ALT on its declared build")
    return position, ref_text, alt_text


def _require_open_transaction(conn) -> None:
    if conn.info.transaction_status != TransactionStatus.INTRANS:
        raise NormalizationError(
            "normalization joins the caller's transaction and does not start or commit one"
        )


def _uuid_text(value: str, label: str) -> str:
    try:
        return str(uuid.UUID(str(value)))
    except (TypeError, ValueError, AttributeError) as exc:
        raise NormalizationError(f"{label} is not a UUID") from exc


def _lock_execution(conn, parser_execution_id: str) -> dict[str, str]:
    execution_id = _uuid_text(parser_execution_id, "parser_execution_id")
    row = conn.execute(
        """
        SELECT parser_execution_id, analysis_id, source_artifact_id, source_extraction_id,
               execution_status
        FROM wes_wgs.parser_execution
        WHERE parser_execution_id = %s
        FOR UPDATE
        """,
        (execution_id,),
    ).fetchone()
    if row is None:
        raise NormalizationError("parser execution does not exist")
    return {
        "parser_execution_id": str(row[0]),
        "analysis_id": str(row[1]),
        "source_artifact_id": str(row[2]),
        "source_extraction_id": str(row[3]),
        "execution_status": row[4],
    }


def _require_analysis_source(conn, analysis_id: str, source_artifact_id: str) -> None:
    row = conn.execute(
        """
        SELECT 1
        FROM wes_wgs.analysis_source
        WHERE analysis_id = %s AND source_artifact_id = %s
        """,
        (analysis_id, source_artifact_id),
    ).fetchone()
    if row is None:
        raise NormalizationError("analysis_source does not contain the execution artifact")


def _lock_allele(conn, execution: dict[str, str], source_allele_id: str) -> dict[str, object]:
    allele_id = _uuid_text(source_allele_id, "source_allele_id")
    row = conn.execute(
        """
        SELECT allele.source_allele_id, allele.alt_token, record.source_record_id,
               record.source_extraction_id, record.chrom, record.pos_text, record.ref_text,
               artifact.declared_build, interpretation.allele_state, interpretation.primary_class,
               interpretation.allele_reasons, record_interpretation.blocking_svtype
        FROM wes_wgs.source_allele AS allele
        JOIN wes_wgs.source_record AS record
          ON record.source_record_id = allele.source_record_id
        JOIN wes_wgs.source_artifact AS artifact
          ON artifact.source_artifact_id = record.source_artifact_id
        JOIN wes_wgs.parser_allele_interpretation AS interpretation
          ON interpretation.parser_execution_id = %s
         AND interpretation.source_allele_id = allele.source_allele_id
        JOIN wes_wgs.parser_record_interpretation AS record_interpretation
          ON record_interpretation.parser_execution_id = %s
         AND record_interpretation.source_record_id = record.source_record_id
        WHERE allele.source_allele_id = %s
        FOR UPDATE OF allele
        """,
        (execution["parser_execution_id"], execution["parser_execution_id"], allele_id),
    ).fetchone()
    if row is None:
        raise NormalizationError("the execution has no interpretation of that allele")
    return {
        "source_allele_id": str(row[0]),
        "alt_token": row[1],
        "source_record_id": str(row[2]),
        "source_extraction_id": str(row[3]),
        "chrom": row[4],
        "pos_text": row[5],
        "ref_text": row[6],
        "declared_build": row[7],
        "allele_state": row[8],
        "primary_class": row[9],
        "allele_reasons": tuple(row[10] or ()),
        "blocking_svtype": bool(row[11]),
    }


def _outcome(
    conn,
    *,
    execution: dict[str, str],
    allele: dict[str, object],
    reference_validation_id: str | None,
    normalized_variant_id: str | None,
    sequences: Mapping[str, str] | None,
) -> _Outcome:
    validation = _load_validation(conn, execution, reference_validation_id)
    if allele["allele_state"] == "NOT_ASSESSED":
        return _Outcome("NOT_ASSESSED", validation)
    if (
        allele["allele_state"] != "USABLE"
        or allele["primary_class"] not in _ELIGIBLE_CLASSES
        or allele["allele_reasons"]
        or allele["blocking_svtype"]
    ):
        return _Outcome("BLOCKED", validation)
    if validation is None:
        return _Outcome("NOT_ASSESSED")
    compared = _comparison(conn, validation, allele)
    if compared is None:
        return _Outcome("NOT_ASSESSED", validation)
    if compared["declared_build"] not in _BUILDS:
        return _Outcome("NOT_ASSESSED", validation)
    if compared["declared_build"] != compared["assembly"]:
        return _Outcome("BLOCKED", validation)
    if compared["mitochondrial"]:
        return _Outcome("BLOCKED", validation)
    if compared["allele_result"] == "failed":
        return _Outcome("FAILED", validation)
    if compared["allele_result"] != "passed":
        return _Outcome("NOT_ASSESSED", validation)
    if normalized_variant_id is None:
        raise NormalizationError("SUCCEEDED normalization requires a caller-supplied variant id")
    bases = _registered_bases(
        conn,
        str(compared["reference_sequence_id"]),
        compared["contig_name"],
        sequences,
    )
    if bases is None:
        return _Outcome("NOT_ASSESSED", validation)
    if not _ref_agrees(allele, bases):
        return _Outcome("FAILED", validation)
    position, ref_allele, alt_allele = _derived_allele(allele, bases)
    return _Outcome(
        "SUCCEEDED",
        validation,
        compared["declared_build"],
        normalized_variant_id,
        compared["contig_name"],
        position,
        ref_allele,
        alt_allele,
    )


def _load_validation(conn, execution: dict[str, str], reference_validation_id: str | None) -> str | None:
    if reference_validation_id is None:
        return None
    validation_id = _uuid_text(reference_validation_id, "reference_validation_id")
    row = conn.execute(
        """
        SELECT parser_execution_id, execution_status
        FROM wes_wgs.reference_validation
        WHERE reference_validation_id = %s
        """,
        (validation_id,),
    ).fetchone()
    if row is None or str(row[0]) != execution["parser_execution_id"]:
        raise NormalizationError("reference validation does not belong to the execution")
    if row[1] != "completed":
        raise NormalizationError("reference validation is not completed")
    return validation_id


def _comparison(conn, reference_validation_id: str, allele: dict[str, object]) -> dict[str, object] | None:
    row = conn.execute(
        """
        SELECT validation.reference_sequence_id, sequence.assembly,
               allele_result.result, record_result.mitochondrial
        FROM wes_wgs.reference_validation AS validation
        JOIN wes_wgs.reference_sequence AS sequence
          ON sequence.reference_sequence_id = validation.reference_sequence_id
        LEFT JOIN wes_wgs.reference_validation_allele AS allele_result
          ON allele_result.reference_validation_id = validation.reference_validation_id
         AND allele_result.source_allele_id = %s
        LEFT JOIN wes_wgs.reference_validation_record AS record_result
          ON record_result.reference_validation_id = validation.reference_validation_id
         AND record_result.source_record_id = %s
        WHERE validation.reference_validation_id = %s
        """,
        (allele["source_allele_id"], allele["source_record_id"], reference_validation_id),
    ).fetchone()
    if row is None or row[2] is None or row[3] is None:
        return None
    contig_name = _canonical_contig(conn, str(row[0]), allele["chrom"])
    return {
        "assembly": row[1],
        "allele_result": row[2],
        "mitochondrial": bool(row[3]),
        "reference_sequence_id": str(row[0]),
        "declared_build": allele["declared_build"],
        "contig_name": contig_name,
    }


def _canonical_contig(conn, reference_sequence_id: str, chrom: str | None) -> str | None:
    if not chrom:
        return None
    named = conn.execute(
        """
        SELECT contig_name
        FROM wes_wgs.reference_contig
        WHERE reference_sequence_id = %s AND contig_name = %s
        """,
        (reference_sequence_id, chrom),
    ).fetchone()
    if named is not None:
        return named[0]
    alias = conn.execute(
        """
        SELECT contig_name
        FROM wes_wgs.reference_contig_alias
        WHERE reference_sequence_id = %s AND alias = %s
        """,
        (reference_sequence_id, chrom),
    ).fetchone()
    if alias is None:
        return None
    return alias[0]


def _registered_bases(
    conn,
    reference_sequence_id: str,
    contig_name: str | None,
    sequences: Mapping[str, str] | None,
) -> str | None:
    if not contig_name:
        raise NormalizationError("a passed allele does not name a registered contig")
    if sequences is None or contig_name not in sequences:
        return None
    row = conn.execute(
        """
        SELECT sequence_sha256, contig_length
        FROM wes_wgs.reference_contig
        WHERE reference_sequence_id = %s AND contig_name = %s
        """,
        (reference_sequence_id, contig_name),
    ).fetchone()
    if row is None:
        raise NormalizationError("a passed allele does not name a registered contig")
    bases = sequences[contig_name]
    digest = hashlib.sha256(bases.encode("utf-8")).hexdigest()
    if digest != str(row[0]).strip():
        raise NormalizationError("reference bases do not match the registered contig checksum")
    if len(bases) != int(row[1]):
        raise NormalizationError("reference bases do not match the registered contig length")
    return bases.upper()


def _ref_agrees(allele: dict[str, object], contig: str) -> bool:
    pos_text = allele["pos_text"]
    ref_text = allele["ref_text"]
    if not isinstance(pos_text, str) or not isinstance(ref_text, str):
        return False
    if not pos_text.isdigit() or pos_text.startswith("0"):
        return False
    position = int(pos_text)
    start = position - 1
    end = start + len(ref_text)
    if position < 1 or end > len(contig):
        return False
    return same_base_text(contig[start:end], ref_text)


def _derived_allele(allele: dict[str, object], contig: str) -> tuple[int, str, str]:
    pos_text = allele["pos_text"]
    ref_text = allele["ref_text"]
    alt_text = allele["alt_token"]
    if not isinstance(pos_text, str) or not isinstance(ref_text, str) or not isinstance(alt_text, str):
        raise NormalizationError("a passed allele has no source position, REF, or ALT")
    if not pos_text.isdigit() or pos_text.startswith("0"):
        raise NormalizationError("a passed allele has no in-contig position")
    return left_align(int(pos_text), ref_text, alt_text, contig)


def _payload_sha256(
    *,
    analysis_id: str,
    parser_execution_id: str,
    source_extraction_id: str,
    source_allele_id: str,
    method_name: str,
    method_version: str,
    status: str,
    normalization_link_id: str,
    outcome: _Outcome,
) -> str:
    lines = [
        f"analysis_id={analysis_id}",
        f"parser_execution_id={parser_execution_id}",
        f"source_extraction_id={source_extraction_id}",
        f"source_allele_id={source_allele_id}",
        f"method_name={method_name}",
        f"method_version={method_version}",
        f"normalization_status={status}",
        f"normalization_link_id={normalization_link_id}",
    ]
    if status == "SUCCEEDED":
        lines.extend(
            [
                f"reference_validation_id={outcome.reference_validation_id}",
                f"reference_build={outcome.reference_build}",
                f"normalized_variant_id={outcome.normalized_variant_id}",
                f"contig={outcome.contig}",
                f"position={outcome.position}",
                f"ref_allele={outcome.ref_allele}",
                f"alt_allele={outcome.alt_allele}",
            ]
        )
    text = "\n".join(lines) + "\n"
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _lock_current_success(conn, analysis_id: str, source_allele_id: str) -> list[str]:
    rows = conn.execute(
        """
        SELECT normalization_link_id
        FROM wes_wgs.normalization_link
        WHERE analysis_id = %s
          AND source_allele_id = %s
          AND normalization_status = 'SUCCEEDED'
        ORDER BY normalization_link_id
        FOR UPDATE
        """,
        (analysis_id, source_allele_id),
    ).fetchall()
    return [str(row[0]) for row in rows]


def _reserve_variant(conn, outcome: _Outcome) -> None:
    digest = hashlib.sha256(
        "\n".join(
            [
                outcome.reference_build or "",
                outcome.contig or "",
                str(outcome.position),
                outcome.ref_allele or "",
                outcome.alt_allele or "",
            ]
        ).encode("utf-8")
    ).hexdigest()
    key = int.from_bytes(bytes.fromhex(digest[:16]), "big", signed=True)
    conn.execute("SELECT pg_advisory_xact_lock(%s)", (key,))
    existing = conn.execute(
        """
        SELECT normalized_variant_id
        FROM wes_wgs.normalized_variant
        WHERE reference_build = %s AND contig = %s AND position = %s
          AND ref_allele = %s AND alt_allele = %s
        """,
        (
            outcome.reference_build,
            outcome.contig,
            outcome.position,
            outcome.ref_allele,
            outcome.alt_allele,
        ),
    ).fetchone()
    if existing is not None and str(existing[0]) != outcome.normalized_variant_id:
        raise NormalizationError("normalized variant identity is already stored")
    owned = conn.execute(
        """
        SELECT reference_build, contig, position, ref_allele, alt_allele
        FROM wes_wgs.normalized_variant
        WHERE normalized_variant_id = %s
        """,
        (outcome.normalized_variant_id,),
    ).fetchone()
    if owned is None:
        return
    if (
        owned[0] != outcome.reference_build
        or owned[1] != outcome.contig
        or int(owned[2]) != outcome.position
        or owned[3] != outcome.ref_allele
        or owned[4] != outcome.alt_allele
    ):
        raise NormalizationError("normalized variant id already names a different identity")


def _insert_variant_if_absent(conn, outcome: _Outcome) -> None:
    existing = conn.execute(
        """
        SELECT 1
        FROM wes_wgs.normalized_variant
        WHERE normalized_variant_id = %s
        """,
        (outcome.normalized_variant_id,),
    ).fetchone()
    if existing is not None:
        return
    insert_normalized_variant(
        conn,
        NormalizedVariant(
            outcome.normalized_variant_id,
            outcome.reference_build,
            outcome.contig,
            outcome.position,
            outcome.ref_allele,
            outcome.alt_allele,
        ),
    )


def _run_from_stored(conn, request: NormalizationRequest, *, reused: bool) -> NormalizationRun:
    link = get_normalization_link(conn, request.normalization_link_id)
    if link is None:
        raise NormalizationError("normalization request does not cite a stored link")
    contig = None
    position = None
    ref_allele = None
    alt_allele = None
    if link.normalized_variant_id is not None:
        variant = conn.execute(
            """
            SELECT contig, position, ref_allele, alt_allele
            FROM wes_wgs.normalized_variant
            WHERE normalized_variant_id = %s
            """,
            (link.normalized_variant_id,),
        ).fetchone()
        if variant is None:
            raise NormalizationError("normalization link does not cite a stored variant")
        contig = variant[0]
        position = int(variant[1])
        ref_allele = variant[2]
        alt_allele = variant[3]
    return NormalizationRun(
        request.normalization_request_id,
        link.normalization_link_id,
        link.analysis_id,
        link.parser_execution_id,
        link.source_allele_id,
        link.normalization_status,
        link.normalized_variant_id,
        link.reference_build,
        link.reference_validation_id,
        contig,
        position,
        ref_allele,
        alt_allele,
        reused,
    )
