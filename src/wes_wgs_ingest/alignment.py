"""Restricted liftover using independently approved, ungapped alignment blocks."""
from dataclasses import dataclass
import hashlib
import json


@dataclass(frozen=True)
class AlignmentFiles:
    path: object
    approved_sha256: str
    destination: object


def load_blocks(files, source, destination):
    with files.path.open("rb") as stream:
        raw = stream.read(1024 * 1024 + 1)
    if len(raw) > 1024 * 1024 or hashlib.sha256(raw).hexdigest() != files.approved_sha256:
        raise ValueError("unapproved or oversized alignment resource")
    doc = json.loads(raw)
    if (doc["schema"] != "genomiq-ungapped-blocks/1" or not doc["version"]
            or source.assembly == destination.assembly
            or doc["source_manifest"] != source.manifest_sha256
            or doc["destination_manifest"] != destination.manifest_sha256):
        raise ValueError("alignment release or version mismatch")
    for chrom, left, right, target, offset, strand in doc["blocks"]:
        if (type(left) != int or type(right) != int or type(offset) != int
                or not 0 <= left < right <= source.length(chrom)
                or not 0 <= offset < offset + right - left <= destination.length(target)
                or strand not in ("+", "-")
                or source.sequence_context(chrom).contig != chrom
                or destination.sequence_context(target).contig != target):
            raise ValueError("invalid alignment block")
    return doc


def map_edit(edit, source, destination, alignment):
    """Compare reference and altered sequences in an independently read flanked window."""
    ctx = edit.reference
    evidence = {"source": [ctx.release_id, ctx.contig, edit.start, edit.end],
                "alignment_version": alignment["version"], "destination_manifest": destination.manifest_sha256}
    left, right = edit.start - 1, edit.end + 1
    if left < 0 or right > ctx.length or right-left > 8192:
        return dict(evidence, status="boundary_or_context_limit")
    hits = [b for b in alignment["blocks"] if b[0] == ctx.contig and b[1] < right and left < b[2]]
    if not hits:
        return dict(evidence, status="unmapped")
    if len(hits) != 1:
        status = "ambiguous" if any(b[1] <= left and right <= b[2] for b in hits) else "split_or_partial"
        return dict(evidence, status=status)
    _, a, b, target, off, strand = hits[0]
    if left < a or b < right:
        return dict(evidence, status="partial")
    dstart = off + (left-a if strand == "+" else b-right)
    original = source.read(ctx.contig, left, right)
    mapped = destination.read(target, dstart, dstart + right-left)
    def orient(seq):
        return seq if strand == "+" else seq.translate(str.maketrans("ACGT", "TGCA"))[::-1]
    evidence.update(destination=[destination.release_id, target, dstart+1, dstart+right-left-1],
                    strand=strand, coordinate_status="mapped")
    if "N" in original + mapped or original[1:-1] != edit.ref or mapped != orient(original):
        return dict(evidence, status="reference_mismatch")
    if orient(original[0] + edit.alt + original[-1]) != mapped[0] + orient(edit.alt) + mapped[-1]:
        return dict(evidence, status="haplotype_mismatch")
    return dict(evidence, status="local_sequence_equivalent", ref=orient(edit.ref), alt=orient(edit.alt))
