"""VRS 2.0.1 via the pinned GA4GH reference implementation."""
import base64
import hashlib

from ga4gh.core import ga4gh_identify
from ga4gh.vrs import VRS_VERSION, models, normalize

from .reference_resources import MAX_SLICE


class _Window:
    def __init__(self, accession, length, offset, bases):
        self.alias = "ga4gh:" + accession
        self.length = length
        self.offset = offset
        self.bases = bases

    def get_metadata(self, alias):
        if alias != self.alias:
            raise ValueError("unexpected sequence identifier")
        return {"length": self.length}

    def get_sequence(self, alias, start, end):
        if alias != self.alias or not self.offset <= start <= end <= self.offset + len(self.bases):
            raise ValueError("outside validated window")
        return self.bases[start-self.offset:end-self.offset]


def vrs_allele(edit, reader, justified, accessions):
    ctx = edit.reference
    if justified["status"] != "completed":
        return {"status": justified["status"]}
    if ctx not in accessions:
        digest = hashlib.sha512()
        for offset in range(0, ctx.length, MAX_SLICE):
            digest.update(reader.read(ctx.contig, offset, min(ctx.length, offset+MAX_SLICE)).encode("ascii"))
        accessions[ctx] = "SQ." + base64.urlsafe_b64encode(digest.digest()[:24]).decode("ascii")
    accession = accessions[ctx]
    left = max(0, justified["start"]-1)
    right = min(ctx.length, justified["end"]+1)
    window = _Window(accession, ctx.length, left, reader.read(ctx.contig, left, right))
    allele = models.Allele(location=models.SequenceLocation(
        sequenceReference=models.SequenceReference(refgetAccession=accession), start=edit.start, end=edit.end),
        state=models.LiteralSequenceExpression(sequence=edit.alt))
    try:
        result = normalize(allele, window, rle_seq_limit=None)
    except ValueError:
        return {"status": "justification_disagreement"}
    if ((result.location.start, result.location.end) != (justified["start"], justified["end"])
            or result.state.sequence.root != justified["inserted"]):
        return {"status": "justification_disagreement"}
    identifier = ga4gh_identify(result)
    return {"status": "completed", "spec": VRS_VERSION, "software": "ga4gh.vrs/2.2.0",
            "id": identifier, "allele": result.model_dump(mode="json", exclude_none=True)}
