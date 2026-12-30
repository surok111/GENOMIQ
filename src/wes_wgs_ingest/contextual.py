"""Bounded full justification of a minimal, leftmost GN-edit/1 result."""


def contextual_allele(edit, reader, limit=8192):
    ctx = edit.reference
    if reader.sequence_context(ctx.contig) != ctx:
        return {"status": "invalid_reference"}
    start, end = edit.start, edit.end
    deleted, inserted = edit.ref, edit.alt
    if max(len(deleted), len(inserted)) > limit:
        return {"status": "context_limit"}
    if reader.read(ctx.contig, start, end) != deleted:
        return {"status": "invalid_reference"}
    if not deleted or not inserted:
        motif = deleted or inserted
        if start:
            preceding = reader.read(ctx.contig, start - 1, start)
            if preceding not in ("A", "C", "G", "T"):
                return {"status": "ambiguous_reference"}
            if preceding == motif[-1]:
                return {"status": "requires_leftmost_edit"}
        extension = []
        while end < ctx.length:
            block = reader.read(ctx.contig, end, min(end + 256, ctx.length))
            if not block:
                return {"status": "invalid_reference"}
            for base in block:
                if base not in "ACGT":
                    return {"status": "ambiguous_reference"}
                if base != motif[len(extension) % len(motif)]:
                    break
                extension.append(base)
                end += 1
                if max(len(deleted), len(inserted)) + len(extension) > limit:
                    return {"status": "context_limit"}
            else:
                continue
            break
        suffix = "".join(extension)
        deleted += suffix
        inserted += suffix
    result = {"status": "completed", "method": "full-justification/1",
              "start": start, "end": end, "deleted": deleted, "inserted": inserted}
    if ctx.accession:
        result["spdi"] = f"{ctx.accession}:{start}:{deleted}:{inserted}"
    return result
