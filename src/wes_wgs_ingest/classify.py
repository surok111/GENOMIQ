"""TIM-53 allele, INFO, FORMAT, and genotype classification.

Classification does not left-align, trim for storage, or read a FASTA file.
Case-folding is used only to compare bases. The original token is returned
unchanged.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

_SEQUENCE = re.compile(r"^[ACGTN]+$", re.IGNORECASE)
_SYMBOLIC = re.compile(r"^<[^<>\s,]+>$")
_CONTIG = r"[^:\[\]\s,]+"
_POS = r"[1-9][0-9]*"
_BASES = r"[ACGTN]*"
_BASES_ONE = r"[ACGTN]+"
_BREAKENDS = (
    re.compile(rf"^{_BASES}\[{_CONTIG}:{_POS}\[$", re.IGNORECASE),
    re.compile(rf"^{_BASES}\]{_CONTIG}:{_POS}\]$", re.IGNORECASE),
    re.compile(rf"^\]{_CONTIG}:{_POS}\]{_BASES}$", re.IGNORECASE),
    re.compile(rf"^\[{_CONTIG}:{_POS}\[{_BASES}$", re.IGNORECASE),
    re.compile(rf"^{_BASES_ONE}\.$", re.IGNORECASE),
    re.compile(rf"^\.{_BASES_ONE}$", re.IGNORECASE),
)
_VAF = re.compile(r"^[-+]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:[eE][-+]?[0-9]+)?$")
_GVCF = frozenset({"<NON_REF>", "<*>"})
_SV_FIRST = frozenset({"DEL", "INS", "INV", "DUP", "CNV"})


@dataclass(frozen=True)
class AlleleClass:
    index: int
    token: str
    primary: str
    reasons: tuple[str, ...]
    support: str


@dataclass(frozen=True)
class GenotypeParse:
    code: str | None
    mvp_shape: bool


def is_sequence(token: str) -> bool:
    return _SEQUENCE.fullmatch(token) is not None


def same_base_text(left: str, right: str) -> bool:
    return left.upper() == right.upper()


def is_symbolic(token: str) -> bool:
    return _SYMBOLIC.fullmatch(token) is not None


def is_breakend(token: str) -> bool:
    return any(pattern.fullmatch(token) for pattern in _BREAKENDS)


def _symbolic_reasons(token: str) -> tuple[str, ...]:
    inner = token[1:-1]
    reasons = ["symbolic"]
    first = inner.split(":", 1)[0]
    if first in _SV_FIRST:
        reasons.append("structural_variant")
    if first in {"DUP", "CNV"}:
        reasons.append("cnv")
    digits = inner[3:]
    if inner in {"STR", "CNV:TR"} or (inner.startswith("STR") and digits.isdigit() and digits != ""):
        reasons.append("repeat_expansion")
    return tuple(reasons)


def _residuals(ref: str, alt: str) -> tuple[str, str]:
    index = 0
    while index < len(ref) and index < len(alt) and ref[index].upper() == alt[index].upper():
        index += 1
    ref_left = ref[index:]
    alt_left = alt[index:]
    while ref_left and alt_left and ref_left[-1].upper() == alt_left[-1].upper():
        ref_left = ref_left[:-1]
        alt_left = alt_left[:-1]
    return ref_left, alt_left


def classify_token(ref: str, token: str, index: int) -> AlleleClass:
    """Primary class for one ALT token. Whole-field ``.`` never reaches here."""
    if token in _GVCF:
        return AlleleClass(index, token, "gvcf", (), "gvcf")
    if token == "*":
        return AlleleClass(index, token, "spanning_deletion", ("spanning_deletion",), "unsupported")
    if is_symbolic(token):
        return AlleleClass(index, token, "symbolic", _symbolic_reasons(token), "unsupported")
    if is_breakend(token):
        return AlleleClass(
            index, token, "breakend", ("complex", "structural_variant"), "unsupported"
        )
    if "[" in token or "]" in token or not is_sequence(token) or token == "":
        return AlleleClass(index, token, "invalid", (), "invalid")
    if is_sequence(ref) and same_base_text(ref, token):
        return AlleleClass(index, token, "invalid", (), "invalid")
    if len(ref) == 1 and len(token) == 1:
        return AlleleClass(index, token, "snv", (), "supported")
    if len(ref) == len(token) and len(ref) > 1:
        return AlleleClass(index, token, "complex", ("complex",), "unsupported")
    residual_ref, residual_alt = _residuals(ref, token)
    if residual_ref == "" and residual_alt == "":
        return AlleleClass(index, token, "invalid", (), "invalid")
    if (residual_ref == "") ^ (residual_alt == ""):
        length = len(residual_ref or residual_alt)
        if 1 <= length <= 50:
            return AlleleClass(index, token, "small_indel", (), "supported")
        return AlleleClass(index, token, "long_indel", ("long_indel",), "unsupported")
    return AlleleClass(index, token, "complex", ("complex",), "unsupported")


def split_alt(alt: str) -> list[str] | None:
    """Return ``None`` for whole-field ``.``. Otherwise keep every token."""
    if alt == ".":
        return None
    return alt.split(",")


@dataclass(frozen=True)
class InfoScan:
    duplicate_keys: bool
    svtype_usable: bool
    svtype_value: str | None
    svtype_flag: bool
    attributes: tuple[str, ...]


def scan_info(info: str) -> InfoScan:
    if info == ".":
        return InfoScan(False, False, None, False, ())
    counts: dict[str, int] = {}
    values: dict[str, tuple[str | None, bool]] = {}
    for segment in info.split(";"):
        if segment == "":
            continue
        if "=" in segment:
            key, value = segment.split("=", 1)
            flag = False
        else:
            key, value, flag = segment, None, True
        counts[key] = counts.get(key, 0) + 1
        values[key] = (value, flag)
    duplicate = any(count > 1 for count in counts.values())
    if counts.get("SVTYPE", 0) != 1:
        return InfoScan(duplicate, False, None, False, ())
    value, flag = values["SVTYPE"]
    attributes = ["structural_variant"]
    if not flag and value == "DUP":
        attributes.append("cnv")
    elif not flag and value == "CNV":
        attributes.append("cnv")
    elif not flag and value == "STR":
        attributes.append("repeat_expansion")
    return InfoScan(duplicate, True, value, flag, tuple(attributes))


def vcf_integer(token: str) -> int | None:
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]*)", token):
        return None
    if token.startswith("-0"):
        return None
    value = int(token)
    if value < -2147483640 or value > 2147483647:
        return None
    return value


def non_negative_integer(token: str) -> bool:
    value = vcf_integer(token)
    return value is not None and value >= 0


def vcf_float(token: str) -> Decimal | None:
    if not _VAF.fullmatch(token):
        return None
    try:
        return Decimal(token)
    except InvalidOperation:
        return None


def _integer_list(text: str) -> bool:
    if text == "":
        return False
    parts = text.split(",")
    return all(part != "" and non_negative_integer(part) for part in parts)


@dataclass(frozen=True)
class FieldFailure:
    field: str
    value: str


def check_format_value(
    key: str,
    text: str,
    *,
    version: str,
    alt_count: int,
    whole_dot: bool,
) -> FieldFailure | None:
    """Type check for one assigned, non-missing subfield. ``.`` is not a failure."""
    if text == ".":
        return None
    if text == "":
        return FieldFailure(key, text)
    if key in {"DP", "GQ", "PS"}:
        if not non_negative_integer(text):
            return FieldFailure(key, text)
        return None
    if key == "AD":
        expected = 1 if whole_dot else 1 + alt_count
        parts = text.split(",")
        if len(parts) != expected or not _integer_list(text):
            return FieldFailure(key, text)
        return None
    if key == "PL":
        if not _integer_list(text):
            return FieldFailure(key, text)
        return None
    if key == "VAF":
        if whole_dot:
            return FieldFailure(key, text)
        parts = text.split(",")
        if len(parts) != alt_count:
            return FieldFailure(key, text)
        for part in parts:
            value = vcf_float(part)
            if value is None or value < 0 or value > 1:
                return FieldFailure(key, text)
        return None
    if key == "CN":
        if version == "4.5":
            value = vcf_float(text)
            if value is None or value < 0:
                return FieldFailure(key, text)
            return None
        if not non_negative_integer(text):
            return FieldFailure(key, text)
        return None
    return None


def parse_genotype(
    text: str,
    *,
    version: str,
    alt_count: int,
    support_by_index: dict[int, str],
) -> GenotypeParse:
    """Apply the single genotype-code order. One code, or none."""
    tokens, separators, leading, grammar_ok = _gt_tokens(text)
    if not grammar_ok:
        return GenotypeParse("REC_GT_INVALID", False)
    if version in {"4.2", "4.3"} and (leading or len(set(separators)) > 1):
        return GenotypeParse("REC_GT_INVALID", False)
    numeric: list[int] = []
    for token in tokens:
        if token == ".":
            continue
        if not re.fullmatch(r"0|[1-9][0-9]*", token):
            return GenotypeParse("REC_GT_INVALID", False)
        numeric.append(int(token))
    if any(index < 0 or index > alt_count for index in numeric):
        return GenotypeParse("REC_GT_INVALID", False)
    if any(token == "." for token in tokens):
        return GenotypeParse("REC_GT_MISSING", False)
    ploidy = len(tokens)
    if ploidy != 2:
        return GenotypeParse("REC_GT_PLOIDY_UNSUPPORTED", False)
    if leading:
        return GenotypeParse("REC_GT_PHASE_UNSUPPORTED", False)
    mvp_shape = len(separators) == 1 and not leading
    called = [index for index in numeric if index >= 1]
    if any(support_by_index.get(index) == "invalid" for index in called):
        return GenotypeParse("REC_GT_CALLS_INVALID", mvp_shape)
    if any(support_by_index.get(index) != "supported" for index in called):
        return GenotypeParse("REC_GT_CALLS_UNSUPPORTED", mvp_shape)
    return GenotypeParse(None, mvp_shape)


def _gt_tokens(text: str) -> tuple[list[str], list[str], bool, bool]:
    if text == "":
        return [], [], False, False
    index = 0
    leading = False
    separators: list[str] = []
    if text[0] in "/|":
        leading = True
        separators.append(text[0])
        index = 1
    tokens: list[str] = []
    while index <= len(text):
        end = index
        while end < len(text) and text[end] not in "/|":
            end += 1
        tokens.append(text[index:end])
        if end >= len(text):
            break
        separators.append(text[end])
        index = end + 1
        if index > len(text):
            break
    if not tokens:
        return tokens, separators, leading, False
    return tokens, separators, leading, True


def genotype_call_key(*, sites_only: bool, gt_count: int, gt_text: str | None) -> str:
    if sites_only or gt_count == 0:
        return "no-call"
    if gt_count > 1:
        return "unusable"
    if gt_text in {".", "./.", ".|."}:
        return "no-call"
    return gt_text or ""
