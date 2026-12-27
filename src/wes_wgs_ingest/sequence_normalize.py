"""Pure GN-edit/1 normalization over an explicitly bound reference reader.

The caller supplies validation provenance and a reader bound to the exact
manifest. VerifiedReference implements the reader protocol. No SQL or paths
are accepted here.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Protocol

from .edit import (
    Diagnostic, GenomicEdit, NormalizationOutcome, NormalizationStatus as Status,
    ReasonCode as Reason, ReferenceSlices, SequenceContext, SourceAllele, StepKind,
    TransformationStep,
)
from .reference_resources import ReferenceResourceError, ResourceChanged, UnknownContig

PROFILE = "GN-edit/1"
ALGORITHM_VERSION = "sequence-normalize/1"
_CHUNK = 4096


class BoundReference(ReferenceSlices, Protocol):
    """Reader and identity evidence from the same verified release.

    sequence_context must return manifest-derived identity, and
    check_unchanged must fail if the resource has changed. Synthetic readers
    may implement the same contract for offline tests.
    """

    def sequence_context(self, contig: str) -> SequenceContext: ...

    def check_unchanged(self) -> None: ...


class _Incomplete(Exception):
    pass


class _Ambiguous(Exception):
    pass


def _read(reader: BoundReference, ctx: SequenceContext, start: int, end: int, *,
          allow_ambiguous: bool = False) -> str:
    if not 0 <= start <= end <= ctx.length or end - start > _CHUNK:
        raise _Incomplete
    if start == end:
        return ""
    bases = reader.read(ctx.contig, start, end)
    if not isinstance(bases, str) or len(bases) != end - start:
        raise _Incomplete
    if any(base not in "ACGTN" for base in bases):
        raise ResourceChanged("invalid reference alphabet")
    if not allow_ambiguous and "N" in bases:
        raise _Ambiguous
    return bases


def _reference_parts(reader: BoundReference, ctx: SequenceContext,
                     start: int, end: int) -> Iterator[str]:
    for pos in range(start, end, _CHUNK):
        yield _read(reader, ctx, pos, min(pos + _CHUNK, end))


def _matches(reader: BoundReference, edit: GenomicEdit) -> bool:
    offset = 0
    for part in _reference_parts(reader, edit.reference, edit.start, edit.end):
        if part != edit.ref[offset:offset + len(part)]:
            return False
        offset += len(part)
    return True


def _haplotype(reader: BoundReference, edit: GenomicEdit,
               start: int, end: int) -> Iterator[str]:
    yield from _reference_parts(reader, edit.reference, start, edit.start)
    for pos in range(0, len(edit.alt), _CHUNK):
        yield edit.alt[pos:pos + _CHUNK]
    yield from _reference_parts(reader, edit.reference, edit.end, end)


def verify_equivalence(reader: BoundReference, first: GenomicEdit, second: GenomicEdit) -> bool:
    """Compare edited haplotypes over their common interval in bounded chunks.

    Raises a reference error when evidence is unavailable or ambiguous.
    The reader must be bound to the edits' exact sequence context.
    """
    if (first.reference != second.reference
            or reader.sequence_context(first.reference.contig) != first.reference):
        return False
    reader.check_unchanged()
    if not _matches(reader, first) or not _matches(reader, second):
        return False
    start, end = min(first.start, second.start), max(first.end, second.end)
    left = iter(_haplotype(reader, first, start, end))
    right = iter(_haplotype(reader, second, start, end))
    a = b = ""
    while True:
        if not a:
            a = next(left, "")
        if not b:
            b = next(right, "")
        if not a or not b:
            if not a and not b:
                reader.check_unchanged()
                return True
            return False
        count = min(len(a), len(b))
        if a[:count] != b[:count]:
            return False
        a, b = a[count:], b[count:]


def matches_reference(reader: BoundReference, edit: GenomicEdit) -> bool:
    """Return whether an unambiguous edit agrees with the bound resource."""
    if reader is None or not isinstance(edit, GenomicEdit):
        return False
    if "N" in edit.ref or "N" in edit.alt:
        return False
    try:
        if reader.sequence_context(edit.reference.contig) != edit.reference:
            return False
        reader.check_unchanged()
        matched = _matches(reader, edit)
        reader.check_unchanged()
        return matched
    except (_Ambiguous, _Incomplete, ReferenceResourceError, OSError):
        return False


def _trim(edit: GenomicEdit) -> tuple[GenomicEdit, tuple[TransformationStep, ...]]:
    """Remove shared suffix first, then prefix. Empty interbase states are valid."""
    ctx = edit.reference
    current = edit
    steps = []
    ref, alt = current.ref, current.alt
    suffix = 0
    while suffix < min(len(ref), len(alt)) and ref[-1 - suffix] == alt[-1 - suffix]:
        suffix += 1
    if suffix:
        current = GenomicEdit(ctx, current.start, current.end - suffix,
                              ref[:-suffix], alt[:-suffix])
        steps.append(TransformationStep(StepKind.TRIM_SUFFIX, edit, current))
    ref, alt = current.ref, current.alt
    prefix = 0
    while prefix < min(len(ref), len(alt)) and ref[prefix] == alt[prefix]:
        prefix += 1
    if prefix:
        trimmed = GenomicEdit(ctx, current.start + prefix, current.end,
                              ref[prefix:], alt[prefix:])
        steps.append(TransformationStep(StepKind.TRIM_PREFIX, current, trimmed))
        current = trimmed
    return current, tuple(steps)


def _supported(original: GenomicEdit, minimal: GenomicEdit) -> bool:
    # Multi-base substitutions and mixed replacements remain joint edits.
    if len(original.ref) == len(original.alt) and len(original.ref) > 1:
        return False
    return ((len(minimal.ref) == len(minimal.alt) == 1)
            or (not minimal.ref and 1 <= len(minimal.alt) <= 50)
            or (not minimal.alt and 1 <= len(minimal.ref) <= 50))


def _shift_left(reader: BoundReference, edit: GenomicEdit) -> GenomicEdit:
    """Rotate a pure indel through matching preceding bases, with no lookback cap."""
    if edit.ref and edit.alt:
        return edit
    ctx = edit.reference
    start, end = edit.start, edit.end
    state = edit.ref or edit.alt
    # Keep a bounded, call-local backwards window. Rotate once at the end.
    window, window_start = "", start
    shifts = 0
    while start:
        if start - 1 < window_start:
            window_start = max(0, start - _CHUNK)
            try:
                window = _read(reader, ctx, window_start, start, allow_ambiguous=True)
            except ResourceChanged:
                raise
            except (ReferenceResourceError, OSError, _Incomplete):
                # A partial reader may lack the prefetched region while still
                # supplying the one base actually needed to decide the shift.
                window_start = start - 1
                window = _read(reader, ctx, window_start, start, allow_ambiguous=True)
        base = window[start - 1 - window_start]
        if base == "N":
            raise _Ambiguous
        if base != state[(-1 - shifts) % len(state)]:
            break
        start -= 1
        end -= 1
        shifts += 1
    if not shifts:
        return edit
    rotation = shifts % len(state)
    rotated = state[-rotation:] + state[:-rotation] if rotation else state
    return GenomicEdit(ctx, start, end, rotated if edit.ref else "",
                       rotated if edit.alt else "")


def normalize(edit: GenomicEdit, reference_context: SequenceContext, *,
              reader: BoundReference, validation_id: str | None,
              source: SourceAllele | None = None) -> NormalizationOutcome:
    """Normalize one precise edit, retaining the supplied validation provenance.

    A validation ID is an attestation from the caller, not a database lookup.
    Source conversion and record-level gates belong to the caller.
    """
    validation_id = validation_id or None

    def outcome(status: Status, reason: Reason | None = None, *,
                result: GenomicEdit | None = None,
                trace: tuple[TransformationStep, ...] = ()) -> NormalizationOutcome:
        return NormalizationOutcome(status, PROFILE, ALGORITHM_VERSION, edit.reference,
                                    edit, result, source, validation_id,
                                    (Diagnostic(reason),) if reason else (), trace)

    # Outcomes require source and edit to agree. Reject inconsistent API inputs.
    if source is not None and source.to_edit(edit.reference) != edit:
        raise ValueError("source does not describe the input edit")
    if edit.reference != reference_context:
        return outcome(Status.BLOCKED, Reason.REFERENCE_CONFLICT)
    if reference_context.mitochondrial:
        return outcome(Status.UNSUPPORTED, Reason.UNSUPPORTED_CLASS)
    if reader is None:
        return outcome(Status.REFERENCE_UNAVAILABLE, Reason.REFERENCE_UNAVAILABLE)
    if not validation_id:
        return outcome(Status.BLOCKED, Reason.MISSING_VALIDATION)
    if "N" in edit.ref or "N" in edit.alt:
        return outcome(Status.UNRESOLVED, Reason.AMBIGUOUS_BASE)
    minimal, trim_steps = _trim(edit)
    if not _supported(edit, minimal):
        return outcome(Status.UNSUPPORTED, Reason.UNSUPPORTED_CLASS)
    try:
        if reader.sequence_context(reference_context.contig) != reference_context:
            return outcome(Status.BLOCKED, Reason.REFERENCE_CONFLICT)
        reader.check_unchanged()
        if not _matches(reader, edit):
            return outcome(Status.REFERENCE_MISMATCH, Reason.REF_MISMATCH)
        trace = [TransformationStep(StepKind.REF_CHECK, edit, edit), *trim_steps]
        result = _shift_left(reader, minimal)
        if result != minimal:
            trace.append(TransformationStep(StepKind.SHIFT_LEFT, minimal, result))
        if not _matches(reader, result) or not verify_equivalence(reader, edit, result):
            return outcome(Status.FAILED, Reason.INVARIANT_VIOLATION)
        reader.check_unchanged()
        trace.append(TransformationStep(StepKind.VERIFY_EQUIVALENCE, result, result))
        return outcome(Status.NORMALIZED, result=result, trace=tuple(trace))
    except _Ambiguous:
        return outcome(Status.UNRESOLVED, Reason.AMBIGUOUS_BASE)
    except _Incomplete:
        return outcome(Status.REFERENCE_UNAVAILABLE, Reason.INCOMPLETE_CONTEXT)
    except ResourceChanged:
        return outcome(Status.BLOCKED, Reason.RESOURCE_INTEGRITY)
    except UnknownContig:
        return outcome(Status.UNRESOLVED, Reason.UNKNOWN_CONTIG)
    except (ReferenceResourceError, OSError):
        return outcome(Status.REFERENCE_UNAVAILABLE, Reason.REFERENCE_UNAVAILABLE)


def verify_normalized(outcome: NormalizationOutcome, reader: BoundReference) -> bool:
    """Check local conservation, leftmost stopping evidence and idempotence.

    False includes missing or changed reference evidence. This verifies a
    result against the supplied resource without changing the outcome.
    """
    if (reader is None or not isinstance(outcome, NormalizationOutcome)
            or outcome.status not in (Status.NORMALIZED, Status.NORMALIZED_WITH_WARNINGS)):
        return False
    original, result, ctx = outcome.input_edit, outcome.result_edit, outcome.reference
    if (original is None or result is None or ctx is None or not outcome.validation_id
            or outcome.profile != PROFILE or outcome.algorithm_version != ALGORITHM_VERSION):
        return False
    try:
        if reader.sequence_context(ctx.contig) != ctx or not verify_equivalence(reader, original, result):
            return False
        minimal, _ = _trim(result)
        if minimal != result or not _supported(result, result):
            return False
        if not result.ref or not result.alt:
            if result.start:
                previous = _read(reader, ctx, result.start - 1, result.start)
                if previous == (result.ref or result.alt)[-1]:
                    return False
        repeated = normalize(result, ctx, reader=reader, validation_id=outcome.validation_id)
        reader.check_unchanged()
        return repeated.status == Status.NORMALIZED and repeated.result_edit == result
    except (_Ambiguous, _Incomplete, ReferenceResourceError, OSError):
        return False
