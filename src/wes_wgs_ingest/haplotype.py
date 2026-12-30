"""Reconstruct diploid sequence pairs within one explicit sample phase set."""
from itertools import groupby
import json
import re

from .edit import NormalizationOutcome


def reconstruct(reader, members, limit=8192):
    """Members are (original edit, phased GT, one-based ALT, source allele id)."""
    edits = [m[0] for m in members]
    if not edits or any(e is None for e in edits):
        return {"status": "unsupported_combination"}
    ctx = edits[0].reference
    if any(e.reference != ctx for e in edits) or reader.sequence_context(ctx.contig) != ctx:
        return {"status": "invalid_reference"}
    start, end = min(e.start for e in edits), max(e.end for e in edits)
    if end - start > limit or sum(len(e.alt) for e in edits) > limit:
        return {"status": "context_limit"}
    bases = reader.read(ctx.contig, start, end)
    if len(bases) != end - start or any(b not in "ACGT" for b in bases):
        return {"status": "invalid_reference"}
    copies = [[], []]
    for edit, gt, index, locator in members:
        if not re.fullmatch(r"[0-9]+\|[0-9]+", gt or ""):
            return {"status": "ambiguous_phase"}
        if bases[edit.start-start:edit.end-start] != edit.ref or "N" in edit.alt:
            return {"status": "invalid_reference"}
        for copy, allele in zip(copies, gt.split("|")):
            if int(allele) == index:
                copy.append((edit, locator))
    sequences = []
    for copy in copies:
        cursor = start
        parts = []
        for edit, _ in sorted(copy, key=lambda pair: (pair[0].start, pair[0].end)):
            if edit.start < cursor:
                return {"status": "overlap"}
            parts.extend((bases[cursor-start:edit.start-start], edit.alt))
            cursor = edit.end
        sequences.append("".join(parts) + bases[cursor-start:])
    return {"status": "completed", "start": start, "end": end, "sequences": sequences,
            "release": ctx.release_id, "sequence_sha256": ctx.sequence_sha256,
            "sources": sorted(m[3] for m in members)}


def persist_phase_sets(conn, execution, request, reader):
    # The extraction contract retains a single sample. Sort on disk in PostgreSQL.
    with conn.cursor(name="phase_members") as rows:
        rows.execute("""WITH calls AS (
            SELECT r.chrom, string_to_array(r.format_text, ':') AS fmt,
                   string_to_array(r.sample_text, ':') AS sample,
                   a.alt_index, a.source_allele_id, h.outcome, h.semantic_key
            FROM wes_wgs.edit_attempt h JOIN wes_wgs.source_allele a USING(source_allele_id)
            JOIN wes_wgs.source_record r USING(source_record_id)
            WHERE h.parser_execution_id=%s AND h.request_id=%s)
            SELECT chrom, sample[array_position(fmt,'PS')] AS ps,
                   sample[array_position(fmt,'GT')], alt_index,source_allele_id,outcome,semantic_key
            FROM calls ORDER BY chrom,ps,source_allele_id""", (execution,request))
        for (chrom, ps), group in groupby(rows, key=lambda r: (r[0],r[1])):
            members = []
            size = 0
            for _, _, gt, index, aid, outcome, key in group:
                size += 1
                if size <= 128 and ps and ps != ".":
                    edit = NormalizationOutcome.from_json(json.dumps(outcome)).input_edit if key else None
                    members.append((edit, gt, index, str(aid)))
            if not ps or ps == ".":
                report = {"status": "ambiguous_phase"}
            elif size > 128:
                report = {"status": "context_limit"}
            else:
                report = reconstruct(reader, members)
            conn.execute("""INSERT INTO wes_wgs.edit_phase_set
                VALUES (%s,%s,%s,%s,%s,%s::jsonb) ON CONFLICT DO NOTHING""",
                (execution,request,chrom or "",ps or "",size,json.dumps(report)))
