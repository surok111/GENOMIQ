from datetime import datetime, timezone
from uuid import uuid4

import pytest

from genomic_domain import (
    CNVRepresentation, GenomicInterval, HaplotypeRepresentation,
    ObjectRepresentation, ReferenceContext, SequenceEdit, SNVRepresentation,
)
from ref_core_schema.identity import (
    IdentityStatus, IdentityUnresolved, MatchStatus, canonical_identity,
    canonical_json_bytes, compare_representations, match_candidates,
)

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)
DIGEST = "a" * 64


def _snv(*, digest=DIGEST, assembly_accession="GCF_000001405.40",
         assembly_name="GRCh38", schema_version="1", start0=100):
    edit = SequenceEdit("NC_000001", start0, "A", "G", "11")
    return ObjectRepresentation(
        id=uuid4(), object_id=uuid4(), representation_type="sequence_edit",
        schema_version=schema_version, payload=SNVRepresentation(edit),
        reference_context=ReferenceContext(
            assembly_accession=assembly_accession, assembly_name=assembly_name,
            sequence_accession="NC_000001", sequence_version="11",
            sequence_digest=digest,
        ),
        valid_from=NOW, created_at=NOW,
    )


def test_canonical_json_is_key_order_and_unicode_nfc_stable():
    composed = {"label": "caf\u00e9", "nested": {"z": 2, "a": 1}}
    decomposed = {"nested": {"a": 1, "z": 2}, "label": "cafe\u0301"}
    assert canonical_json_bytes(composed) == canonical_json_bytes(decomposed)


def test_canonical_json_rejects_binary_float():
    with pytest.raises(IdentityUnresolved, match="binary_float_not_allowed"):
        canonical_json_bytes({"copy_number": 2.0})


def test_canonical_identity_ignores_registry_uuids_and_display_aliases():
    left = canonical_identity(_snv(assembly_name="GRCh38"))
    right = canonical_identity(_snv(assembly_name="hg38"))
    assert left.key == right.key
    assert left.canonical_bytes == right.canonical_bytes


def test_canonical_identity_changes_with_sequence_or_assembly_release():
    baseline = canonical_identity(_snv())
    assert canonical_identity(_snv(digest="b" * 64)).key != baseline.key
    assert canonical_identity(_snv(assembly_accession="GCF_000001405.39")).key != baseline.key


def test_canonical_identity_changes_with_coordinate_or_schema_version():
    baseline = canonical_identity(_snv())
    assert canonical_identity(_snv(start0=101)).key != baseline.key
    assert canonical_identity(_snv(schema_version="2")).key != baseline.key


def test_pair_comparison_exact_and_different():
    left = _snv()
    assert compare_representations(left, _snv()).status is IdentityStatus.EXACT
    assert compare_representations(left, _snv(start0=101)).status is IdentityStatus.DIFFERENT


def test_unversioned_accession_without_digest_is_unresolved():
    rep = ObjectRepresentation(
        id=uuid4(), object_id=uuid4(), representation_type="sequence_edit",
        schema_version="1",
        payload=SNVRepresentation(SequenceEdit("NC_000001", 100, "A", "G")),
        reference_context=ReferenceContext(sequence_accession="NC_000001"),
        valid_from=NOW, created_at=NOW,
    )
    with pytest.raises(IdentityUnresolved, match="versioned_sequence_identity_required"):
        canonical_identity(rep)


def test_haplotype_requires_resolved_component_canonical_keys():
    component_a = _snv()
    component_b = _snv(start0=101)
    haplotype = ObjectRepresentation(
        id=uuid4(), object_id=uuid4(), representation_type="haplotype",
        schema_version="1",
        payload=HaplotypeRepresentation((component_a.object_id, component_b.object_id), "PHASED"),
        valid_from=NOW, created_at=NOW,
    )
    with pytest.raises(IdentityUnresolved, match="component_canonical_keys_required"):
        canonical_identity(haplotype)

    components = {component_a.object_id: component_a, component_b.object_id: component_b}
    resolver = components.__getitem__
    identity = canonical_identity(haplotype, component_resolver=resolver)
    assert identity.key.startswith("genomiq:c14n:v1:sha256:")


def test_unordered_haplotype_components_are_canonicalized_by_component_bytes():
    a, b = _snv(), _snv(start0=101)
    first = ObjectRepresentation(
        id=uuid4(), object_id=uuid4(), representation_type="haplotype", schema_version="1",
        payload=HaplotypeRepresentation((a.object_id, b.object_id), "UNPHASED"),
        valid_from=NOW, created_at=NOW,
    )
    second = ObjectRepresentation(
        id=uuid4(), object_id=uuid4(), representation_type="haplotype", schema_version="1",
        payload=HaplotypeRepresentation((b.object_id, a.object_id), "UNPHASED"),
        valid_from=NOW, created_at=NOW,
    )
    components = {a.object_id: a, b.object_id: b}
    resolver = components.__getitem__
    assert canonical_identity(first, component_resolver=resolver).key == canonical_identity(
        second, component_resolver=resolver
    ).key


def test_cnv_copy_number_and_method_are_not_locus_identity():
    context = ReferenceContext(
        sequence_accession="NC_000001", sequence_version="11", sequence_digest=DIGEST
    )

    def cnv(copy_number, method):
        return ObjectRepresentation(
            id=uuid4(), object_id=uuid4(), representation_type="cnv", schema_version="1",
            payload=CNVRepresentation(GenomicInterval("NC_000001", 10, 20), copy_number, method),
            reference_context=context, valid_from=NOW, created_at=NOW,
        )

    assert canonical_identity(cnv(2, "method-a")).key == canonical_identity(
        cnv(3, "method-b")
    ).key


def test_candidate_lookup_returns_exact_not_found_and_ambiguous():
    query = _snv()
    assert match_candidates(query, ()).status is MatchStatus.NOT_FOUND

    one = _snv()
    result = match_candidates(query, (one,))
    assert result.status is MatchStatus.EXACT
    assert result.object_ids == (one.object_id,)

    two = _snv()
    result = match_candidates(query, (one, two))
    assert result.status is MatchStatus.AMBIGUOUS
    assert set(result.object_ids) == {one.object_id, two.object_id}


def test_candidate_lookup_does_not_infer_cross_reference_equivalence():
    assert match_candidates(_snv(), (_snv(digest="b" * 64),)).status is MatchStatus.NOT_FOUND
