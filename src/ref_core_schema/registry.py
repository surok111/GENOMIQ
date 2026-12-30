"""Transactional PostgreSQL repository for typed genomic objects."""

from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
from uuid import UUID

from psycopg.types.json import Jsonb

from genomic_domain import (
    CNVRepresentation,
    DomainValidationError,
    GeneRepresentation,
    GenomicObject,
    GenomicRegionRepresentation,
    HaplotypeRepresentation,
    MNVRepresentation,
    ObjectRepresentation,
    ObjectRelationship,
    ProteinRepresentation,
    RepeatExpansionRepresentation,
    SNVRepresentation,
    SmallIndelRepresentation,
    SVRepresentation,
    TranscriptRepresentation,
)
from genomic_domain.relationships import validate_relationship_graph


class RegistryConflict(RuntimeError):
    """A supplied GENOMIQ ID already names a different registry record."""


def register_object(conn, genomic_object: GenomicObject) -> None:
    """Insert an object and all representations atomically.

    GENOMIQ object UUID and representation UUID are caller-supplied idempotency
    keys. Repeating an identical registration is a no-op; reusing either UUID
    for different content raises RegistryConflict. Identity equivalence and
    canonical hashing remain the separate TIM-68 contract.
    """
    with conn.transaction():
        existing = conn.execute(
            "SELECT object_type, lifecycle_state, created_at "
            "FROM ref_core.genomic_object WHERE object_id = %s",
            (genomic_object.id,),
        ).fetchone()
        if existing is None:
            conn.execute(
                "INSERT INTO ref_core.genomic_object(object_id, object_type, lifecycle_state, created_at) "
                "VALUES (%s, %s, %s, %s)",
                (genomic_object.id, genomic_object.object_type.value,
                 genomic_object.lifecycle_state.value, genomic_object.created_at),
            )
        elif (
            str(existing[0]) != genomic_object.object_type.value
            or str(existing[1]) != genomic_object.lifecycle_state.value
            or existing[2] != genomic_object.created_at
        ):
            raise RegistryConflict("object_id_content_conflict")

        for rep in genomic_object.representations:
            context = Jsonb(asdict(rep.reference_context)) if rep.reference_context else None
            payload_data = asdict(rep.payload)
            payload_bytes = json.dumps(
                payload_data, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                default=str,
            ).encode("utf-8")
            payload_sha256 = hashlib.sha256(payload_bytes).hexdigest()
            values = (
                rep.id, rep.object_id, genomic_object.object_type.value,
                rep.representation_type, rep.schema_version, payload_sha256, context,
                rep.valid_from, rep.supersedes_representation_id, rep.created_at,
            )
            existing_rep = conn.execute(
                "SELECT object_id, object_type, representation_type, schema_version, payload_sha256, "
                "reference_context, valid_from, supersedes_representation_id "
                "FROM ref_core.object_representation WHERE representation_id = %s",
                (rep.id,),
            ).fetchone()
            if existing_rep is None:
                conn.execute(
                    "INSERT INTO ref_core.object_representation("
                    "representation_id, object_id, object_type, representation_type, schema_version, "
                    "payload_sha256, reference_context, valid_from, supersedes_representation_id, created_at"
                    ") VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                    values,
                )
                _insert_payload(conn, rep)
            else:
                expected = (
                    rep.object_id, genomic_object.object_type.value, rep.representation_type,
                    rep.schema_version, payload_sha256,
                    asdict(rep.reference_context) if rep.reference_context else None,
                    rep.valid_from, rep.supersedes_representation_id,
                )
                actual_context = dict(existing_rep[5]) if existing_rep[5] is not None else None
                actual = (*existing_rep[:5], actual_context, *existing_rep[6:])
                if actual != expected:
                    raise RegistryConflict("representation_id_content_conflict")


def _insert_payload(conn, rep: ObjectRepresentation) -> None:
    payload = rep.payload
    rep_id = rep.id
    if isinstance(payload, (SNVRepresentation, SmallIndelRepresentation, MNVRepresentation)):
        edit = payload.edit
        conn.execute(
            "INSERT INTO ref_core.sequence_edit_representation("
            "representation_id, object_type, sequence_accession, sequence_version, start0, "
            "deleted_sequence, inserted_sequence) VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (rep_id, rep.object_type.value, edit.sequence_accession, edit.sequence_version,
             edit.start0, edit.deleted_sequence, edit.inserted_sequence),
        )
    elif isinstance(payload, SVRepresentation):
        interval = payload.interval
        conn.execute(
            "INSERT INTO ref_core.sv_representation("
            "representation_id, event_type, interval_sequence_accession, interval_start0, interval_end0"
            ") VALUES (%s,%s,%s,%s,%s)",
            (rep_id, payload.event_type.value,
             interval.sequence_accession if interval else None,
             interval.start0 if interval else None, interval.end0 if interval else None),
        )
        for ordinal, breakend in enumerate(payload.breakends, 1):
            conn.execute(
                "INSERT INTO ref_core.sv_breakend("
                "representation_id, ordinal, sequence_accession, position0, orientation, "
                "uncertainty_start0, uncertainty_end0) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (rep_id, ordinal, breakend.sequence_accession, breakend.position0,
                 breakend.orientation.value, breakend.uncertainty_start0, breakend.uncertainty_end0),
            )
    elif isinstance(payload, CNVRepresentation):
        conn.execute(
            "INSERT INTO ref_core.cnv_representation("
            "representation_id, sequence_accession, start0, end0, copy_number, method"
            ") VALUES (%s,%s,%s,%s,%s,%s)",
            (rep_id, payload.interval.sequence_accession, payload.interval.start0,
             payload.interval.end0, payload.copy_number, payload.method),
        )
    elif isinstance(payload, RepeatExpansionRepresentation):
        conn.execute(
            "INSERT INTO ref_core.repeat_expansion_representation("
            "representation_id, sequence_accession, start0, end0, motif, count_semantics"
            ") VALUES (%s,%s,%s,%s,%s,%s)",
            (rep_id, payload.locus.sequence_accession, payload.locus.start0,
             payload.locus.end0, payload.motif, payload.count_semantics),
        )
    elif isinstance(payload, HaplotypeRepresentation):
        conn.execute(
            "INSERT INTO ref_core.haplotype_representation("
            "representation_id, phase_status, component_order_semantics, phase_set_id"
            ") VALUES (%s,%s,%s,%s)",
            (rep_id, payload.phase_status.value, payload.component_order_semantics.value,
             payload.phase_set_id),
        )
        for ordinal, component_id in enumerate(payload.component_object_ids, 1):
            component = conn.execute(
                "SELECT object_type FROM ref_core.genomic_object WHERE object_id = %s",
                (component_id,),
            ).fetchone()
            if component is None:
                raise RegistryConflict("haplotype_component_not_registered")
            conn.execute(
                "INSERT INTO ref_core.haplotype_component("
                "representation_id, ordinal, component_object_id, component_object_type"
                ") VALUES (%s,%s,%s,%s)",
                (rep_id, ordinal, component_id, component[0]),
            )
    elif isinstance(payload, GeneRepresentation):
        conn.execute(
            "INSERT INTO ref_core.gene_representation(representation_id, accession, symbol) "
            "VALUES (%s,%s,%s)", (rep_id, payload.accession, payload.symbol),
        )
    elif isinstance(payload, GenomicRegionRepresentation):
        conn.execute(
            "INSERT INTO ref_core.genomic_region_representation("
            "representation_id, sequence_accession, start0, end0, region_kind"
            ") VALUES (%s,%s,%s,%s,%s)",
            (rep_id, payload.interval.sequence_accession, payload.interval.start0,
             payload.interval.end0, payload.region_kind),
        )
    elif isinstance(payload, TranscriptRepresentation):
        conn.execute(
            "INSERT INTO ref_core.transcript_representation("
            "representation_id, accession, version, gene_object_id) VALUES (%s,%s,%s,%s)",
            (rep_id, payload.accession, payload.version, payload.gene_object_id),
        )
    elif isinstance(payload, ProteinRepresentation):
        conn.execute(
            "INSERT INTO ref_core.protein_representation("
            "representation_id, accession, version, transcript_object_id, gene_object_id"
            ") VALUES (%s,%s,%s,%s,%s)",
            (rep_id, payload.accession, payload.version,
             payload.transcript_object_id, payload.gene_object_id),
        )
    else:
        raise DomainValidationError("unsupported_representation_payload")


def register_relationships(conn, objects: tuple[GenomicObject, ...],
                           relationships: tuple[ObjectRelationship, ...]) -> None:
    """Validate a complete graph and persist its edges in one transaction."""
    validate_relationship_graph(objects, relationships)
    by_id = {item.id: item for item in objects}
    with conn.transaction():
        for relation in relationships:
            subject = by_id[relation.subject_object_id]
            target = by_id[relation.object_object_id]
            conn.execute(
                "INSERT INTO ref_core.object_relationship("
                "relationship_id, subject_object_id, subject_type, predicate, "
                "object_object_id, object_type, context, valid_from"
                ") VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                (relation.id, relation.subject_object_id, subject.object_type.value,
                 relation.predicate.value, relation.object_object_id, target.object_type.value,
                 Jsonb(dict(relation.context)) if relation.context else None, relation.valid_from),
            )


def get_object(conn, object_id: UUID) -> dict | None:
    """Read an object envelope and its representation metadata."""
    row = conn.execute(
        "SELECT object_id, object_type, lifecycle_state, created_at "
        "FROM ref_core.genomic_object WHERE object_id = %s",
        (object_id,),
    ).fetchone()
    if row is None:
        return None
    representations = conn.execute(
        "SELECT representation_id, object_type, representation_type, schema_version, "
        "reference_context, valid_from, supersedes_representation_id, created_at "
        "FROM ref_core.object_representation WHERE object_id = %s "
        "ORDER BY valid_from, created_at, representation_id",
        (object_id,),
    ).fetchall()
    return {
        "object_id": row[0],
        "object_type": row[1],
        "lifecycle_state": row[2],
        "created_at": row[3],
        "representations": [
            {
                "representation_id": item[0],
                "object_type": item[1],
                "representation_type": item[2],
                "schema_version": item[3],
                "reference_context": item[4],
                "valid_from": item[5],
                "supersedes_representation_id": item[6],
                "created_at": item[7],
                "payload": get_representation_payload(conn, item[0], item[1]),
            }
            for item in representations
        ],
    }


def get_representation_payload(conn, representation_id: UUID, object_type: str) -> dict | None:
    """Read the typed relational payload for one representation."""
    tables = {
        "SNV": "sequence_edit_representation",
        "SMALL_INDEL": "sequence_edit_representation",
        "MNV": "sequence_edit_representation",
        "SV": "sv_representation",
        "CNV": "cnv_representation",
        "REPEAT_EXPANSION": "repeat_expansion_representation",
        "HAPLOTYPE": "haplotype_representation",
        "GENE": "gene_representation",
        "GENOMIC_REGION": "genomic_region_representation",
        "TRANSCRIPT": "transcript_representation",
        "PROTEIN": "protein_representation",
    }
    table = tables.get(object_type)
    if table is None:
        raise DomainValidationError("unsupported_object_type")
    row = conn.execute(
        f"SELECT to_jsonb(payload_row) FROM ref_core.{table} AS payload_row "
        "WHERE representation_id = %s",
        (representation_id,),
    ).fetchone()
    if row is None:
        return None
    payload = dict(row[0])
    if object_type == "SV":
        payload["breakends"] = [
            dict(item[0]) for item in conn.execute(
                "SELECT to_jsonb(b) FROM ref_core.sv_breakend AS b "
                "WHERE representation_id = %s ORDER BY ordinal",
                (representation_id,),
            ).fetchall()
        ]
    elif object_type == "HAPLOTYPE":
        payload["components"] = [
            dict(item[0]) for item in conn.execute(
                "SELECT to_jsonb(c) FROM ref_core.haplotype_component AS c "
                "WHERE representation_id = %s ORDER BY ordinal",
                (representation_id,),
            ).fetchall()
        ]
    return payload
