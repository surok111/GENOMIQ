"""Explicit, reference-checked VCF allele views for the P2 edit contract."""

from dataclasses import dataclass

from .edit import GenomicEdit, SequenceContext
from .sequence_normalize import BoundReference, matches_reference
from .reference_resources import ReferenceResourceError


@dataclass(frozen=True, slots=True)
class VcfEdit:
    """A biallelic display on one explicit sequence, with one-based POS."""

    reference: SequenceContext
    position: int
    ref: str
    alt: str

    def __post_init__(self):
        if not isinstance(self.reference, SequenceContext):
            raise ValueError("explicit reference required")
        if type(self.position) is not int or self.position < 1:
            raise ValueError("VCF position must be positive and one-based")
        if not isinstance(self.ref, str) or not isinstance(self.alt, str) or not self.ref or not self.alt:
            raise ValueError("VCF alleles require nonempty anchors")
        GenomicEdit(self.reference, self.position - 1, self.position - 1 + len(self.ref),
                    self.ref, self.alt)


def from_vcf(view: VcfEdit, *, reader: BoundReference) -> GenomicEdit:
    """Convert without trimming, checking REF against the supplied resource."""
    if not isinstance(view, VcfEdit):
        raise ValueError("a VcfEdit is required")
    start = view.position - 1
    edit = GenomicEdit(view.reference, start, start + len(view.ref), view.ref, view.alt)
    if not matches_reference(reader, edit):
        raise ValueError("VCF reference is unavailable, ambiguous or mismatched")
    return edit


def to_vcf(edit: GenomicEdit, *, reader: BoundReference) -> VcfEdit:
    """Add a left anchor to an empty state, or a right anchor at contig start.

    The view is derived and does not replace the original source spelling.
    A whole-contig deletion has no available anchor and is rejected.
    """
    if not matches_reference(reader, edit):
        raise ValueError("edit reference is unavailable, ambiguous or mismatched")
    start, ref, alt = edit.start, edit.ref, edit.alt
    if not ref or not alt:
        if start > 0:
            anchor_pos = start - 1
            left = True
        elif edit.end < edit.reference.length:
            anchor_pos = edit.end
            left = False
        else:
            raise ValueError("no reference base available for a VCF anchor")
        try:
            anchor = reader.read(edit.reference.contig, anchor_pos, anchor_pos + 1)
        except (ReferenceResourceError, OSError) as exc:
            raise ValueError("VCF anchor unavailable") from exc
        if anchor not in ("A", "C", "G", "T"):
            raise ValueError("VCF anchor is ambiguous or unavailable")
        if left:
            start -= 1
            ref, alt = anchor + ref, anchor + alt
        else:
            ref, alt = ref + anchor, alt + anchor
    view = VcfEdit(edit.reference, start + 1, ref, alt)
    from_vcf(view, reader=reader)
    return view
