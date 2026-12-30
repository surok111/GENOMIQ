from datetime import datetime, timezone
from uuid import uuid4

from genomic_domain import (
    CNVRepresentation, GenomicInterval, HaplotypeRepresentation,
    ObjectRepresentation, ReferenceContext, SequenceEdit, SNVRepresentation,
)
from ref_core_schema.identity import (
    IdentityStatus, IdentityUnresolved, MatchStatus, canonical_identity,
    compare_representations, match_candidates,
)

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)
DIGEST = "a" * 64


def _snv(*, digest=DIGEST, assembly_name="GRCh38", schema_version="1"):
    edit = SequenceEdit("NC_000001", 100, "A", "G", "11")
    return ObjectRepresentation(
        id=uuid4(), object_id=uuid4(), representation_type="sequence_edit",
        schema_version=schema_version,
        payload=SNVRepresentation(edit),
        reference_context=ReferenceContext(
            assembly_name=assembly_name, sequence_accession="NC_000001",
            sequence_version="11", sequence_digest=digest,
        ),
        valid_from=NOW, created_at=NOW,
    )


def test_canonical_identity_ignores_registry_uuids_and_assembly_aliases():
    left = canonical_identity(_snv(assembly_name="GRCh38"))
    right = canonical_identity(_snv(assembly_name="hg38"))
    assert left.key == right.key
    assert left.canonical_bytes == right.canonical_bytes


def test_canonical_identity_is_stable_and_versioned():
    rep = _snv()
    first = canonical_identity(rep)
    second = canonical_identity(rep)
    assert first == second
    assert first.key.startswith("genomiq:object1:sha256:")
    assert canonical_identity(_snv(schema_version="2")).key != first.key


def test_reference_sequence_digest_changes_identity():
    assert canonical_identity(_snv(digest=DIGEST)).key != canonical_identity(
        _snv(digest="b" * 64)
    ).key


def test_exact_matching_returns_exact_only_for_same_canonical_tuple():
    result = compare_representations(_snv(), _snv())
    assert result.status is IdentityStatus.EXACT
    assert result.left_key == result.right_key


def test_different_edit_returns_different():
    left = _snv()
    edit = SequenceEdit("NC_000001", 101, "A", "G", "11")
    right = ObjectRepresentation(
        id=uuid4(), object_id=uuid4(), representation_type="sequence_edit",
        schema_version="1", payload=SNVRepresentation(edit),
        reference_context=left.reference_context, valid_from=NOW, created_at=NOW,
    )
    assert compare_representations(left, right).status is IdentityStatus.DIFFERENT


def test_unversioned_accession_without_digest_is_unresolved():
    rep = ObjectRepresentation(
        id=uuid4(), object_id=uuid4(), representation_type="sequence_edit",
        schema_version="1",
        payload=SNVRepresentation(SequenceEdit("NC_000001", 100, "A", "G")),
        reference_context=ReferenceContext(sequence_accession="NC_000001"),
        valid_from=NOW, created_at=NOW,
    )
    try:
        canonical_identity(rep)
    except IdentityUnresolved as exc:
        assert str(exc) == "versioned_sequence_identity_required"
    else:
        raise AssertionError("unversioned sequence identity must not be hashed")


def test_haplotype_identity_requires_component_canonical_keys():
    rep = ObjectRepresentation(
        id=uuid4(), object_id=uuid4(), representation_type="haplotype",
        schema_version="1",
        payload=HaplotypeRepresentation((uuid4(),), "UNKNOWN"),
        valid_from=NOW, created_at=NOW,
    )
    result = compare_representations(rep, rep)
    assert result.status is IdentityStatus.UNRESOLVED
    assert result.reason == "component_canonical_keys_required"
    assert match_candidates(rep, ()) .status is MatchStatus.UNSUPPORTED


def test_cnv_copy_number_and_method_do_not_change_locus_identity():
    context = ReferenceContext(
        sequence_accession="NC_000001", sequence_version="11",
        sequence_digest=DIGEST,
    )

    def cnv(copy_number, method):
        return ObjectRepresentation(
            id=uuid4(), object_id=uuid4(), representation_type="cnv",
            schema_version="1",
            payload=CNVRepresentation(
                GenomicInterval("NC_000001", 10, 20), copy_number, method
            ),
            reference_context=context, valid_from=NOW, created_at=NOW,
        )

    assert canonical_identity(cnv(2, "method-a")).key == canonical_identity(
        cnv(3, "method-b")
    ).key


def test_candidate_match_reports_not_found_exact_and_ambiguous():
    query = _snv()
    assert match_candidates(query, ()).status is MatchStatus.NOT_FOUND

    exact = _snv()
    result = match_candidates(query, (exact,))
    assert result.status is MatchStatus.EXACT
    assert result.object_ids == (exact.object_id,)

    duplicate = _snv()
    result = match_candidates(query, (exact, duplicate))
    assert result.status is MatchStatus.AMBIGUOUS
    assert set(result.object_ids) == {exact.object_id, duplicate.object_id}


def test_candidate_match_does_not_guess_equivalence_for_different_context():
    query = _snv()
    other = _snv(digest="b" * 64)
    assert match_candidates(query, (other,)).status is MatchStatus.NOT_FOUND
