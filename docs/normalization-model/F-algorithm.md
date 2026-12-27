# F — Normalization algorithm specification

## Contract

Input is a source envelope, selected ALT index, explicit reference context, pinned normalization profile and resource evidence. Output is a status, optional normalized edit, findings and transformation history. No successful output is permitted without a verified reference slice. These are design rules, not a description of a newly implemented function.

## Deterministic procedure

    normalize(source, alt_index, context, profile):
        preserve source and validate syntax, index and field cardinalities
        resolve exactly one sequence using explicit context and aliases
        if context is missing: return REFERENCE_UNAVAILABLE
        if declarations conflict: return BLOCKED with REFERENCE_CONFLICT
        classify source record and selected ALT
        if record gate blocks: return BLOCKED with RECORD_GATE
        if malformed: return INVALID
        if class outside profile: return UNSUPPORTED
        start = VCF_POS - 1 for VCF, or adapter-defined interbase start
        end = start + length(source_REF)
        verify bounds and exact REF == reference[start:end]
        if mismatch: return REFERENCE_MISMATCH
        if required bases are ambiguous: return UNRESOLVED with AMBIGUOUS_BASE
        remember original edit and source-to-ALT mapping
        remove shared suffix from REF and ALT, decreasing end
        remove shared prefix, increasing start
        if both states empty: return INVALID with NO_CHANGE
        if exactly one state empty:
            while start > 0 and previous reference base equals last edit base:
                require verified unambiguous previous base
                rotate edit sequence right by one base
                decrease start and end by one
            if required context unavailable: return REFERENCE_UNAVAILABLE
        verify reference[start:end] equals deleted state
        verify original and normalized edits yield the same local sequence
        verify minimality and leftmost condition for this profile
        construct semantic tuple and canonical key
        return NORMALIZED with full provenance

For insertion the rotating state is the inserted string. For deletion it is the deleted reference string. The other state is empty. The interval length stays constant under a shift. A substitution is not shifted. Equal-length multi-base changes and mixed replacements are preserved for specialized review in the initial profile. The implementation must not infer that a delins is a pure indel from length difference alone.

For local sequence conservation, select a common reference window covering both original and derived intervals. Apply each edit separately to the same window and compare the resulting strings. Include flanking context sufficient for both edits. Bounds, REF and exact output equality are mandatory checks. A bounded window is acceptable for computation only when its stopping condition proves the leftmost result. Otherwise return REFERENCE_UNAVAILABLE with INCOMPLETE_CONTEXT. An invariant violation returns FAILED. The result states are defined in [D](D-normalization-architecture.md).

## Idempotency and reproducibility

For a fixed sequence, profile and edit, repeated normalization returns the same semantic tuple. Normalize the resulting edit again and compare. Request replay is a separate operation whose fingerprint includes the full input, selected ALT, reference manifest or explicit absence, profile version and requested operation. Reject reuse of a request key with a different fingerprint, including failed attempts. Concurrent requests for the same semantic tuple must resolve one identity while retaining distinct source links.

Record exact resource and algorithm versions, source digest, source locator, original index, status and transformation history. Timestamps and execution IDs may differ across runs and do not enter the semantic key. Failed attempts never create a canonical identity.

## Tool comparison

S1 describes left alignment and parsimony for VCF. S8 exposes optional splitting and a bounded lookback. S7 distinguishes splitting from atomization. This proposal adds explicit reference verification, source preservation, semantic validation and scoped equivalence. No tool output is accepted as an independent truth without checking the same reference and transformation policy.
