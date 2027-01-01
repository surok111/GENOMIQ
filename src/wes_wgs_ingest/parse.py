"""Streaming TIM-53 structural parser.

The file is hashed in one bounded pass, then read again one line at a time.
Nothing here normalizes an allele or opens a FASTA file. Duplicate and
conflict detection keeps one compact key per parsed record, not the VCF text.
"""

from __future__ import annotations

import gzip
import hashlib
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from wes_wgs_ingest.classify import (
    check_format_value,
    classify_token,
    genotype_call_key,
    is_sequence,
    parse_genotype,
    scan_info,
    vcf_integer,
)
from wes_wgs_ingest.model import AlleleView, Finding, Inspection, RecordView, safe_text
from wes_wgs_ingest.stream import CHUNK_BYTES, BoundedLineReader, CappedRaw, LineTooLong

CONTRACT_ID = "genomiq-wes-wgs-vcf-input"
CONTRACT_VERSION = "1.9"
_VERSIONS = {
    "##fileformat=VCFv4.1": "4.1",
    "##fileformat=VCFv4.2": "4.2",
    "##fileformat=VCFv4.3": "4.3",
    "##fileformat=VCFv4.4": "4.4",
    "##fileformat=VCFv4.5": "4.5",
}
_FIXED = ("#CHROM", "POS", "ID", "REF", "ALT", "QUAL", "FILTER", "INFO")
_BUILDS = frozenset({"GRCh37", "GRCh38"})
_BUILD_TEXT = {
    "VCF_BUILD_MISSING": "No exact GRCh37 or GRCh38 declaration was found.",
    "VCF_BUILD_NOT_CONFIRMED": "A build declaration is not exact GRCh37 or GRCh38.",
    "VCF_BUILD_AMBIGUOUS": "Build declarations disagree, or a malformed contig line is present.",
}


@dataclass
class HeaderInfo:
    version: str | None = None
    sites_only: bool = False
    column_count: int = 0
    preservation_only: bool = False
    sample_count: int = 0
    format_ids: set[str] = field(default_factory=set)
    field_lines: list[str] = field(default_factory=list)
    declared_build: str | None = None
    build_code: str | None = None
    early_code: str | None = None
    early_line: int | None = None
    early_value: str | None = None
    shape_ok: bool = False


@dataclass
class _Key:
    line_number: int
    locus: tuple[str, str, str]
    alt_text: str
    call_key: str
    content_hash: str
    eligible: int
    mvp: bool


@dataclass
class _Publish:
    """Final structural state for one data line. The line text is not kept."""

    line_number: int
    record_state: str
    alleles: list[tuple[int, str]]
    parsed: bool


def classify_germline_assertion(supplied: str | None) -> tuple[str, str | None]:
    """Classify one external germline assertion by exact string match.

    ``None`` and the absence sentinel ``absent`` store ``absent``.
    Only the exact strings ``germline=true`` and ``germline=false`` store
    those results. Bare ``true`` and bare ``false`` are supplied text, not
    those strings, so they store ``malformed`` with the original text.
    The stored names ``true``, ``false``, ``absent``, and ``malformed``
    are internal classes. They are not extra accepted assertion strings.
    """
    if supplied is None or supplied == "absent":
        return "absent", None
    if supplied == "germline=true":
        return "true", supplied
    if supplied == "germline=false":
        return "false", supplied
    return "malformed", supplied


class ParseSession:
    """One streaming pass. Exhaust ``records`` before ``finish``."""

    def __init__(
        self,
        path: Path,
        *,
        germline: str | None,
        germline_text: str | None = None,
        identity_hook=None,
    ) -> None:
        # ``true``, ``false``, and ``absent`` here are the internal classes
        # already used by the parser. External assertion text is classified
        # before it is passed in, or classified below when it is not a class.
        if germline not in {"true", "false", "absent", "malformed"}:
            germline, germline_text = classify_germline_assertion(germline)
        elif germline is None or germline == "absent":
            germline = "absent"
            germline_text = None
        self.path = Path(path)
        self.germline = germline
        self.germline_text = germline_text
        self.content_sha256, self.byte_size = fingerprint(self.path)
        if identity_hook is not None:
            identity_hook(self.path)
        self.header = HeaderInfo()
        self.header_lines = 0
        self._header_records: list[tuple[int, str]] = []
        self._reader: BoundedLineReader | None = None
        self._capped: CappedRaw | None = None
        self._closers: list[object] = []
        self._records: list[RecordView] = []
        self._keys: list[_Key] = []
        self._publish: list[_Publish] = []
        self._findings: list[Finding] = []
        self.source_identity_matches = True
        self._retain = True
        self._started = False
        self._finished = False
        self.gvcf = False
        self.parsed_records = 0
        self.source_records_seen = 0
        self.complete_data_lines = 0
        self.column_failures = 0
        self.allele_rows = 0
        self.max_buffer = 0
        self._data_seen = 0
        self._open_reader()
        try:
            self._read_header()
        except LineTooLong as exc:
            self._line_limit(exc.limit)
        except (gzip.BadGzipFile, OSError, EOFError):
            self.header.early_code = "VCF_NOT_VCF"
            self.header.shape_ok = False
            self._findings.append(_early_finding(self.header))

    def set_retain_records(self, retain: bool) -> None:
        self._retain = retain

    def header_records(self) -> tuple[tuple[int, str], ...]:
        """Return original text header lines, including #CHROM, in file order."""
        return tuple(self._header_records)

    def records(self):
        if self._finished:
            raise RuntimeError("parse session is already finished")
        self._started = True
        if not self.header.shape_ok or self._reader is None:
            return
        try:
            while True:
                item = self._reader.next_line()
                if item is None:
                    break
                raw, terminated = item
                self._note_buffer()
                view = self._data_line(raw, terminated)
                if view is None:
                    break
                self.source_records_seen += 1
                if not self.header.preservation_only:
                    self._publish.append(
                        _Publish(
                            view.line_number,
                            view.record_state,
                            [(allele.alt_index, allele.state) for allele in view.alleles if allele.storable],
                            view.retention == "parsed",
                        )
                    )
                if self._retain:
                    self._records.append(view)
                yield view
        except LineTooLong as exc:
            self._line_limit(exc.limit)
        except (gzip.BadGzipFile, OSError, EOFError):
            self._findings.append(
                _finding(
                    "VCF_NOT_VCF",
                    "error",
                    "file",
                    "The gzip member could not be read as text VCF.",
                    rule="TIM-53 §3.1 text records",
                )
            )
            self.header.shape_ok = False

    def finish(self) -> Inspection:
        if not self._started:
            for _view in self.records():
                pass
        self._finished = True
        self._verify_source_identity()
        self._close()
        if self.header.shape_ok and self.parsed_records == 0 and self.complete_data_lines == 0:
            self._findings.append(
                _finding(
                    "VCF_NO_DATA_RECORDS",
                    "error",
                    "file",
                    "The header has no complete data record.",
                    rule="TIM-53 §3.2 record-level rule 1",
                )
            )
        if self.header.shape_ok and not self.gvcf and self.germline == "false":
            self._findings.append(
                _finding(
                    "VCF_NOT_GERMLINE",
                    "error",
                    "file",
                    "The external assertion is germline=false. Somatic analysis is not started.",
                    rule="TIM-53 §3.1 germline assertion",
                )
            )
        if self.header.shape_ok and not self.gvcf and self.germline == "absent":
            self._findings.append(
                _finding(
                    "VCF_GERMLINE_NOT_DECLARED",
                    "error",
                    "file",
                    "No external germline assertion was supplied. The file is not labeled germline.",
                    rule="TIM-53 §3.1 germline assertion",
                )
            )
        if self.header.shape_ok and not self.gvcf and self.germline == "malformed":
            self._findings.append(
                _finding(
                    "VCF_GERMLINE_MALFORMED",
                    "error",
                    "file",
                    "The supplied germline assertion is not the exact string "
                    "germline=true or germline=false.",
                    value=self.germline_text,
                    rule="TIM-53 §3.1 germline assertion",
                )
            )
        cross, conflict_lines = _cross_findings(self._keys)
        self._findings.extend(cross)
        if self.gvcf or conflict_lines:
            self._apply_blocks(conflict_lines)
        findings = list(self._findings)
        structural = decide_outcome(
            findings,
            shape_ok=self.header.shape_ok,
            germline=self.germline,
            gvcf=self.gvcf,
            parsed_records=self.parsed_records,
            complete_data_lines=self.complete_data_lines,
            column_failures=self.column_failures,
            keys=self._keys,
            conflict_lines=conflict_lines,
        )
        file_outcome, reference_status, findings = bind_file_outcome(
            structural, self.header.declared_build, findings
        )
        complete = True
        if not self.source_identity_matches:
            file_outcome = None
            complete = False
        return Inspection(
            file_outcome=file_outcome,
            structural_outcome=structural,
            reference_status=reference_status,
            normalization_status="not_run",
            analysis_ready=False,
            source_identity_matches=self.source_identity_matches,
            complete=complete,
            contract_version=CONTRACT_VERSION,
            findings=tuple(findings),
            records=tuple(self._records),
            vcf_version=self.header.version,
            declared_build=self.header.declared_build,
            sites_only=self.header.sites_only,
            germline=self.germline,
            content_sha256=self.content_sha256,
            byte_size=self.byte_size,
            parsed_records=self.parsed_records,
            source_record_count=self.source_records_seen,
            allele_count=self.allele_rows,
            max_buffer=self.max_buffer,
            reference_checked=False,
            reader_notes=self._reader_notes(),
            preservation_only=self.header.preservation_only,
            sample_count=self.header.sample_count,
        )

    def _apply_blocks(self, conflict_lines: set[int]) -> None:
        blocked = set(conflict_lines)
        for key in self._keys:
            if self.gvcf or key.line_number in blocked:
                key.eligible = 0
                key.mvp = False
        for record in self._records:
            if record.retention != "parsed":
                continue
            if self.gvcf:
                record.record_state = "NOT_ASSESSED"
                record.alleles = tuple(_retarget(allele, "NOT_ASSESSED") for allele in record.alleles)
                record.eligible_count = 0
                record.mvp_diploid = False
            elif record.line_number in blocked:
                record.record_state = "UNKNOWN"
                record.alleles = tuple(
                    _retarget(allele, "NOT_ASSESSED") if allele.state == "USABLE" else allele
                    for allele in record.alleles
                )
                record.eligible_count = 0
                record.mvp_diploid = False
        for item in self._publish:
            if not item.parsed:
                continue
            if self.gvcf:
                item.record_state = "NOT_ASSESSED"
                item.alleles = [(index, "NOT_ASSESSED") for index, _state in item.alleles]
            elif item.line_number in blocked:
                item.record_state = "UNKNOWN"
                item.alleles = [
                    (index, "NOT_ASSESSED" if state == "USABLE" else state)
                    for index, state in item.alleles
                ]

    def publication_plan(self) -> tuple[tuple[int, str, tuple[tuple[int, str], ...]], ...]:
        if not self._finished:
            raise RuntimeError("finish the parse before reading the publication plan")
        return tuple(
            (item.line_number, item.record_state, tuple(item.alleles)) for item in self._publish
        )

    def _verify_source_identity(self) -> None:
        if self._capped is not None:
            self._capped.drain()
            second_hash = self._capped.hexdigest()
            second_size = self._capped.bytes_read
        else:
            second_hash, second_size = fingerprint(self.path)
        self.source_identity_matches = (
            second_hash == self.content_sha256 and second_size == self.byte_size
        )
        if not self.source_identity_matches:
            self._findings.append(
                _finding(
                    "INGEST_SOURCE_CHANGED",
                    "error",
                    "file",
                    "The file bytes changed between the checksum read and the parse read. "
                    "No file outcome is stored.",
                    rule="TIM-56 source identity",
                )
            )

    def _line_limit(self, limit: int) -> None:
        self.header.shape_ok = False
        self._findings.append(
            _finding(
                "INGEST_LINE_LIMIT",
                "error",
                "file",
                f"A line exceeded {limit} bytes and was not buffered.",
                rule="TIM-56 streaming bound",
            )
        )

    def _note_buffer(self) -> None:
        if self._reader is not None:
            self.max_buffer = max(self.max_buffer, self._reader.max_buffer)

    def _reader_notes(self) -> dict[str, int]:
        notes = {"max_buffer": self.max_buffer, "byte_size": self.byte_size}
        if self._capped is not None:
            notes["unbounded_reads"] = self._capped.unbounded_reads
            notes["max_request"] = self._capped.max_request
        return notes

    def close(self) -> None:
        self._close()

    def _close(self) -> None:
        for closer in reversed(self._closers):
            try:
                closer.close()
            except Exception:
                pass
        self._closers.clear()

    def _open_reader(self) -> None:
        suffix_code = _suffix_code(self.path)
        if suffix_code is not None:
            self.header.early_code = suffix_code
            self.header.early_value = self.path.name
            return
        raw = self.path.open("rb")
        capped = CappedRaw(raw)
        self._capped = capped
        self._closers.append(raw)
        magic = capped.read(4)
        source: object = _Prefixed(magic, capped)
        if magic.startswith(b"\x1f\x8b") or self.path.name.lower().endswith(".gz"):
            source = gzip.GzipFile(fileobj=source)
            self._closers.append(source)
        self._reader = BoundedLineReader(source)
        self._closers.append(self._reader)

    def _read_header(self) -> None:
        if self.header.early_code or self._reader is None:
            if self.header.early_code:
                self._findings.append(_early_finding(self.header))
            return
        declarations: list[str] = []
        malformed_contig = False
        saw_column = False
        line_number = 0
        while True:
            item = self._reader.next_line()
            if item is None:
                break
            raw, terminated = item
            line_number += 1
            self._note_buffer()
            if not terminated and line_number == 1:
                self.header.early_code = "VCF_FILEFORMAT_MISSING"
                self.header.early_line = 1
                break
            decoded = _decode(raw)
            if decoded is None:
                self.header.early_code = "VCF_NOT_VCF"
                self.header.early_line = line_number
                break
            if raw.startswith(b"BCF"):
                self.header.early_code = "VCF_BCF_UNSUPPORTED"
                self.header.early_line = line_number
                break
            if raw.startswith(b"BAM") or raw.startswith(b"CRAM") or b"\x00" in raw:
                self.header.early_code = "VCF_NOT_VCF"
                self.header.early_line = line_number
                break
            self._header_records.append((line_number, decoded))
            if line_number == 1:
                code = _first_line_code(decoded, raw)
                if code is not None:
                    self.header.early_code = code
                    self.header.early_line = 1
                    self.header.early_value = safe_text(decoded)
                    break
                self.header.version = _VERSIONS[decoded]
                if self.header.version == "4.1":
                    self.header.preservation_only = True
                    self._findings.append(_finding(
                        "VCF_VERSION_UNSUPPORTED", "warning", "file",
                        "VCF 4.1 is retained as source data without applying the 4.2–4.5 parser rules.",
                        rule="TIM-56 preservation-only import",
                    ))
                continue
            if decoded.startswith("#CHROM"):
                saw_column = True
                self._column_header(decoded, line_number)
                break
            if not decoded.startswith("##"):
                self.header.early_code = "VCF_HEADER_COLUMNS"
                self.header.early_line = line_number
                self.header.early_value = safe_text(decoded)
                break
            if decoded.startswith(("##INFO=", "##FORMAT=")):
                self.header.field_lines.append(decoded)
            malformed_contig = _meta_line(decoded, declarations, self.header.format_ids) or malformed_contig
        self.header_lines = line_number
        if self.header.early_code is None and not saw_column:
            self.header.early_code = "VCF_HEADER_COLUMNS"
            self.header.early_line = line_number or None
        if self.header.early_code is None:
            build, build_code = resolve_build(declarations, malformed_contig)
            self.header.declared_build = build
            self.header.build_code = build_code
            self.header.shape_ok = True
            if build_code:
                self._findings.append(
                    _finding(
                        build_code,
                        "error",
                        "file",
                        _BUILD_TEXT[build_code],
                        rule="TIM-53 §3.1 genome build",
                    )
                )
            if self.header.sites_only:
                self._findings.append(
                    _finding(
                        "VCF_SITES_ONLY",
                        "warning",
                        "file",
                        "The column header ends at INFO. No genotype is created.",
                        rule="TIM-53 §3.7",
                    )
                )
        else:
            self._findings.append(_early_finding(self.header))
        if not self.header.preservation_only:
            self._header_records.clear()

    def _column_header(self, text: str, line_number: int) -> None:
        if text.endswith("\t"):
            self.header.early_code = "VCF_HEADER_COLUMNS"
            self.header.early_line = line_number
            return
        fields = text.split("\t")
        if tuple(fields[:8]) != _FIXED or len(fields) < 8:
            self.header.early_code = "VCF_HEADER_COLUMNS"
            self.header.early_line = line_number
            return
        if len(fields) == 8:
            self.header.sites_only = True
            self.header.sample_count = 0
            self.header.column_count = 8
            return
        if len(fields) == 10 and fields[8] == "FORMAT" and fields[9] != "":
            self.header.sample_count = 1
            self.header.column_count = 10
            return
        if len(fields) > 10 and fields[8] == "FORMAT" and all(fields[9:]):
            self.header.preservation_only = True
            self.header.sample_count = len(fields) - 9
            self.header.column_count = len(fields)
            self._findings.append(_finding(
                "VCF_MULTISAMPLE", "warning", "file",
                f"{self.header.sample_count} sample columns are preserved without selecting or merging a sample.",
                line_number=line_number,
                rule="TIM-56 preservation-only import",
            ))
            return
        self.header.early_code = "VCF_HEADER_COLUMNS"
        self.header.early_line = line_number

    def _data_line(self, raw: bytes, terminated: bool) -> RecordView | None:
        self._data_seen += 1
        line_number = self.header_lines + self._data_seen
        decoded = _decode(raw)
        if decoded is None:
            self.header.shape_ok = False
            self._findings.append(
                _finding(
                    "VCF_NOT_VCF",
                    "error",
                    "file",
                    "A data line is not UTF-8. No further record analysis runs.",
                    line_number=line_number,
                    rule="TIM-53 §3.1 text records",
                )
            )
            return None
        if not terminated:
            return _unparsed(line_number, decoded, "NOT_ASSESSED", unterminated=True)
        self.complete_data_lines += 1
        if decoded.endswith("\t") or len(decoded.split("\t")) != self.header.column_count:
            self.column_failures += 1
            view = _unparsed(line_number, decoded, "INVALID")
            view.findings = (
                _finding(
                    "REC_COLUMNS",
                    "error",
                    "line",
                    "The complete line does not match the header column count.",
                    line_number=line_number,
                    field="columns",
                    rule="TIM-53 §3.2 record-level rule 1",
                ),
            )
            self._findings.extend(view.findings)
            return view
        if self.header.preservation_only:
            fields = decoded.split("\t")
            local: list[Finding] = []
            invalid = False
            if fields[0] == "":
                invalid = True
                local.append(_field("CHROM", fields[0], line_number, "Empty CHROM stays empty."))
            pos_value = vcf_integer(fields[1])
            if pos_value is None or pos_value < 1:
                invalid = True
                local.append(_field("POS", fields[1], line_number, "POS must be a positive VCF integer."))
            if fields[3] == "":
                invalid = True
                local.append(_field("REF", fields[3], line_number, "REF must not be empty."))
            if fields[4] == "":
                invalid = True
                local.append(_field("ALT", fields[4], line_number, "ALT must not be empty."))
            view = _unparsed(line_number, decoded, "INVALID" if invalid else "NOT_ASSESSED")
            view.findings = tuple(local)
            self._findings.extend(local)
            return view
        return self._parsed(line_number, decoded)

    def _parsed(self, line_number: int, text: str) -> RecordView:
        fields = text.split("\t")
        chrom, pos, id_text, ref, alt, qual, filt, info = fields[:8]
        format_text = fields[8] if len(fields) == 10 else None
        sample_text = fields[9] if len(fields) == 10 else None
        local: list[Finding] = []
        field_invalid = False
        if chrom == "":
            field_invalid = True
            local.append(_field("CHROM", chrom, line_number, "Empty CHROM stays empty."))
        pos_value = vcf_integer(pos)
        if pos_value is None:
            field_invalid = True
            local.append(_field("POS", pos, line_number, "POS is not a VCF integer."))
        if not is_sequence(ref):
            field_invalid = True
            local.append(_field("REF", ref, line_number, "REF is not a sequence of A, C, G, T, and N."))
        info_scan = scan_info(info)
        if info_scan.duplicate_keys:
            local.append(_field("INFO", info, line_number, "A duplicated INFO key is not used."))
        structural_base = pos_value is not None and pos_value >= 1 and not field_invalid
        alleles, allele_findings, gvcf_here = _alleles(
            ref,
            alt,
            line_number,
            blocking=bool(info_scan.attributes),
            field_invalid=field_invalid or not structural_base,
            attributes=info_scan.attributes,
        )
        local.extend(allele_findings)
        if gvcf_here:
            self.gvcf = True
            local.append(
                _finding(
                    "VCF_GVCF_UNSUPPORTED",
                    "error",
                    "file",
                    "An ALT allele is <NON_REF> or <*>. Ordinary records do not continue.",
                    line_number=line_number,
                    field="ALT",
                    value=safe_text(alt),
                    rule="TIM-53 §3.3 gVCF",
                )
            )
        disposition, gt_state, gt_text, mvp, gt_findings = _genotype(
            sites_only=self.header.sites_only,
            format_text=format_text,
            sample_text=sample_text,
            version=self.header.version or "",
            alleles=alleles,
            whole_dot=alt == ".",
            declared=self.header.format_ids,
            line_number=line_number,
            blocking=bool(info_scan.attributes),
            field_invalid=field_invalid or not structural_base,
            pos_ok=structural_base,
        )
        local.extend(gt_findings)
        state = _record_state(field_invalid, alleles, structural_base)
        eligible = sum(1 for allele in alleles if allele.state == "USABLE")
        record_mvp = bool(mvp and eligible)
        call_key = _call_key(
            sites_only=self.header.sites_only,
            format_text=format_text,
            disposition=disposition,
            gt_text=gt_text,
        )
        view = RecordView(
            line_number=line_number,
            retention="parsed",
            retained_line=text,
            record_state=state,
            gt_key_disposition=disposition,
            genotype_state=gt_state,
            genotype_text=gt_text,
            alleles=tuple(alleles),
            chrom=chrom,
            pos_text=pos,
            id_text=id_text,
            ref_text=ref,
            alt_text=alt,
            qual_text=qual,
            filter_text=filt,
            info_text=info,
            format_text=format_text,
            sample_text=sample_text,
            findings=tuple(local),
            locus=(chrom, pos, ref),
            call_key=call_key,
            content_hash=hashlib.sha256(text.encode("utf-8")).hexdigest(),
            eligible_count=eligible,
            mvp_diploid=record_mvp,
            attributes=info_scan.attributes,
        )
        self.parsed_records += 1
        self.allele_rows += sum(1 for allele in alleles if allele.storable)
        self._findings.extend(local)
        self._keys.append(
            _Key(line_number, (chrom, pos, ref), alt, call_key, view.content_hash or "", eligible, record_mvp)
        )
        return view


def bind_file_outcome(
    structural: str,
    declared_build: str | None,
    findings: list[Finding],
) -> tuple[str, str, tuple[Finding, ...]]:
    """Apply the TIM-53 reference gate without reading a FASTA file.

    No reference is registered in this issue. A confirmed build therefore
    closes ``VCF_REFERENCE_NOT_CONFIGURED``. That block replaces a structural
    ``ACCEPTED`` or ``ACCEPTED_WITH_WARNINGS``. A rejection stays a rejection.
    """
    if not declared_build:
        return structural, "not_applicable", tuple(findings)
    retained = list(findings)
    retained.append(
        _finding(
            "VCF_REFERENCE_NOT_CONFIGURED",
            "error",
            "file",
            "The build is confirmed and no reference sequence is registered. "
            "Normalization and annotation do not run.",
            rule="TIM-53 §3.8",
        )
    )
    if structural == "REJECTED":
        return "REJECTED", "not_configured", tuple(retained)
    return "BLOCKED", "not_configured", tuple(retained)


def inspect_vcf(
    path: Path | str,
    *,
    germline: str = "true",
    retain_records: bool = True,
    identity_hook=None,
) -> Inspection:
    """Parse ``path`` without writing a database and without retaining the file."""
    session = ParseSession(Path(path), germline=germline, identity_hook=identity_hook)
    session.set_retain_records(retain_records)
    for _record in session.records():
        pass
    return session.finish()


def fingerprint(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as raw:
        capped = CappedRaw(raw)
        while True:
            block = capped.read(CHUNK_BYTES)
            if not block:
                break
            digest.update(block)
            size += len(block)
    return digest.hexdigest(), size


def decide_outcome(
    findings: tuple[Finding, ...] | list[Finding],
    *,
    shape_ok: bool,
    germline: str,
    gvcf: bool,
    parsed_records: int,
    complete_data_lines: int,
    column_failures: int,
    keys: list[_Key],
    conflict_lines: set[int],
) -> str:
    """TIM-53 §3.5 order, without the reference-registration gate."""
    codes = {item.code for item in findings}
    rejection = _rejected(
        codes,
        shape_ok=shape_ok,
        gvcf=gvcf,
        parsed_records=parsed_records,
        complete_data_lines=complete_data_lines,
        column_failures=column_failures,
        germline=germline,
    )
    if rejection:
        return "REJECTED"
    if codes.intersection({"VCF_VERSION_UNSUPPORTED", "VCF_MULTISAMPLE"}):
        return "BLOCKED"
    if germline == "false":
        return "REJECTED"
    if germline in {"absent", "malformed"} or codes.intersection(
        {"VCF_BUILD_MISSING", "VCF_BUILD_NOT_CONFIRMED", "VCF_BUILD_AMBIGUOUS"}
    ):
        return "BLOCKED"
    eligible = 0
    eligible_not_mvp = 0
    for key in keys:
        if key.line_number in conflict_lines:
            continue
        eligible += key.eligible
        if key.eligible and not key.mvp:
            eligible_not_mvp += 1
    record_problem = any(
        item.severity == "error" and item.scope != "file" for item in findings
    )
    warning = any(item.severity == "warning" for item in findings)
    if eligible > 0 and eligible_not_mvp == 0 and not record_problem and not warning:
        return "ACCEPTED"
    return "ACCEPTED_WITH_WARNINGS"


def resolve_build(declarations: list[str], malformed_contig: bool) -> tuple[str | None, str | None]:
    if malformed_contig and declarations:
        return None, "VCF_BUILD_AMBIGUOUS"
    if not declarations:
        return None, "VCF_BUILD_MISSING"
    recognized = [item for item in declarations if item in _BUILDS]
    if len(recognized) != len(declarations):
        if recognized:
            return None, "VCF_BUILD_AMBIGUOUS"
        return None, "VCF_BUILD_NOT_CONFIRMED"
    if len(set(recognized)) == 1:
        return recognized[0], None
    return None, "VCF_BUILD_AMBIGUOUS"


def _rejected(
    codes: set[str],
    *,
    shape_ok: bool,
    gvcf: bool,
    parsed_records: int,
    complete_data_lines: int,
    column_failures: int,
    germline: str,
) -> bool:
    if not shape_ok or gvcf:
        return True
    if "VCF_NO_DATA_RECORDS" in codes or "INGEST_LINE_LIMIT" in codes:
        return True
    if complete_data_lines > 0 and parsed_records == 0 and column_failures == complete_data_lines:
        return True
    if germline == "false":
        return True
    return False


def _cross_findings(keys: list[_Key]) -> tuple[list[Finding], set[int]]:
    groups: dict[tuple[str, str, str], list[_Key]] = defaultdict(list)
    for key in keys:
        groups[key.locus].append(key)
    findings: list[Finding] = []
    conflicts: set[int] = set()
    for group in groups.values():
        if len(group) < 2:
            continue
        by_hash: dict[str, list[_Key]] = defaultdict(list)
        for key in group:
            by_hash[key.content_hash].append(key)
        for same in by_hash.values():
            if len(same) < 2:
                continue
            for key in same:
                findings.append(
                    _finding(
                        "REC_IDENTICAL_SOURCE",
                        "info",
                        "record",
                        "Another data line has the same original fields.",
                        line_number=key.line_number,
                        rule="TIM-53 §3.6 source identity",
                    )
                )
        alts = {key.alt_text for key in group}
        calls = {key.call_key for key in group}
        if len(alts) > 1 or len(calls) > 1:
            for key in group:
                conflicts.add(key.line_number)
                findings.append(
                    _finding(
                        "REC_CONFLICT",
                        "error",
                        "locus",
                        "The same CHROM, POS, and REF disagree on ALT or the genotype-call key.",
                        line_number=key.line_number,
                        field="ALT",
                        value=safe_text(key.alt_text),
                        rule="TIM-53 §3.6 source identity",
                    )
                )
        elif len(by_hash) > 1:
            for key in group:
                findings.append(
                    _finding(
                        "REC_REPEATED_CALL",
                        "warning",
                        "record",
                        "The same locus, ALT, and genotype-call key differ in another field.",
                        line_number=key.line_number,
                        rule="TIM-53 §3.6 source identity",
                    )
                )
    return findings, conflicts


def _alleles(
    ref: str,
    alt: str,
    line_number: int,
    *,
    blocking: bool,
    field_invalid: bool,
    attributes: tuple[str, ...],
) -> tuple[list[AlleleView], list[Finding], bool]:
    if alt == ".":
        return [], [
            _finding(
                "REC_NO_ALTERNATE",
                "info",
                "record",
                "ALT is the written no-alternate value. No allele row is created.",
                line_number=line_number,
                field="ALT",
                value=".",
                rule="TIM-53 §3.1 allele classification",
            )
        ], False
    views: list[AlleleView] = []
    findings: list[Finding] = []
    gvcf = False
    for index, token in enumerate(alt.split(","), start=1):
        classified = classify_token(ref, token, index)
        if classified.primary == "gvcf":
            gvcf = True
            views.append(
                AlleleView(index, token, "gvcf", (), "NOT_ASSESSED", token not in {"", "."})
            )
            continue
        support = classified.support
        if blocking and support == "supported":
            support = "unsupported"
        if support == "invalid":
            state = "INVALID"
        elif field_invalid and support == "supported":
            state = "NOT_ASSESSED"
        elif support == "unsupported":
            state = "UNSUPPORTED"
        else:
            state = "USABLE"
        storable = token not in {"", "."}
        views.append(
            AlleleView(index, token, classified.primary, classified.reasons, state, storable)
        )
        if not storable or state == "INVALID":
            findings.append(
                _finding(
                    "REC_ALLELE_INVALID",
                    "error",
                    "allele",
                    "The ALT token is not a supported or unsupported allele class.",
                    line_number=line_number,
                    field="ALT",
                    value=safe_text(token if token != "" else "<empty>"),
                    rule="TIM-53 §3.1 primary class",
                )
            )
        elif state == "UNSUPPORTED":
            reason_text = ", ".join(classified.reasons) if classified.reasons else "blocking record attribute"
            attribute_text = ", ".join(attributes)
            message = f"Primary class {classified.primary}. Reasons: {reason_text}."
            if attribute_text:
                message += f" Record attributes: {attribute_text}."
            findings.append(
                _finding(
                    "REC_UNSUPPORTED",
                    "warning",
                    "allele",
                    message,
                    line_number=line_number,
                    field="ALT",
                    value=safe_text(token),
                    rule="TIM-53 §3.1 allele reasons",
                )
            )
    return views, findings, gvcf


def _genotype(
    *,
    sites_only: bool,
    format_text: str | None,
    sample_text: str | None,
    version: str,
    alleles: list[AlleleView],
    whole_dot: bool,
    declared: set[str],
    line_number: int,
    blocking: bool,
    field_invalid: bool,
    pos_ok: bool,
) -> tuple[str, str, str | None, bool, list[Finding]]:
    if sites_only:
        return "sites_only", "NOT_ASSESSED", None, False, []
    assert format_text is not None and sample_text is not None
    keys = format_text.split(":")
    values = sample_text.split(":")
    findings: list[Finding] = []
    counts: dict[str, int] = {}
    for key in keys:
        counts[key] = counts.get(key, 0) + 1
    if any(key == "" for key in keys) or any(
        count > 1 for key, count in counts.items() if key != "GT"
    ):
        findings.append(_field("FORMAT", format_text, line_number, "A FORMAT key is empty or duplicated."))
    if counts.get("GT", 0) > 1:
        findings.append(
            _field(
                "FORMAT",
                format_text,
                line_number,
                "GT occurs more than once. No occurrence is selected.",
            )
        )
    if len(values) > len(keys):
        findings.append(
            _field(
                "FORMAT",
                ":".join(values[len(keys) :]),
                line_number,
                "Sample values past the FORMAT keys are not assigned.",
            )
        )
    assigned: dict[str, str] = {}
    warned: set[str] = set()
    for index, key in enumerate(keys):
        if key and key not in declared and key not in warned:
            warned.add(key)
            findings.append(
                _finding(
                    "REC_FORMAT_UNDECLARED",
                    "warning",
                    "record",
                    "The FORMAT key is not declared by a header FORMAT line.",
                    line_number=line_number,
                    field="FORMAT",
                    value=safe_text(key),
                    rule="TIM-53 §3.1 FORMAT",
                )
            )
        if key == "" or counts[key] != 1 or index >= len(values):
            continue
        assigned[key] = values[index]
    alt_count = 0 if whole_dot else len(alleles)
    for key, text in assigned.items():
        if key == "GT":
            continue
        failure = check_format_value(
            key, text, version=version, alt_count=alt_count, whole_dot=whole_dot
        )
        if failure is not None:
            findings.append(_field(failure.field, failure.value, line_number, "The FORMAT value failed its type check."))
    gt_count = counts.get("GT", 0)
    if gt_count == 0:
        findings.append(
            _finding(
                "REC_GT_MISSING",
                "warning",
                "record",
                "The sample column has no GT key. This is not a reference genotype.",
                line_number=line_number,
                field="GT",
                rule="TIM-53 §3.2 genotype",
            )
        )
        return "absent", "MISSING", None, False, findings
    if gt_count > 1:
        return "duplicated", "INVALID", None, False, findings
    if keys[0] != "GT":
        findings.append(_field("FORMAT", format_text, line_number, "The single GT key is not first."))
    if "GT" not in assigned:
        findings.append(
            _finding(
                "REC_GT_MISSING",
                "warning",
                "record",
                "GT is a trailing omitted key. No genotype text is invented.",
                line_number=line_number,
                field="GT",
                rule="TIM-53 §3.2 genotype",
            )
        )
        return "single", "MISSING", None, False, findings
    text = assigned["GT"]
    support = {allele.alt_index: _support_name(allele) for allele in alleles}
    parsed = parse_genotype(text, version=version, alt_count=alt_count, support_by_index=support)
    if parsed.code:
        severity = "error" if parsed.code == "REC_GT_INVALID" else "warning"
        findings.append(
            _finding(
                parsed.code,
                severity,
                "record",
                "The one assigned GT subfield is preserved and is not rewritten.",
                line_number=line_number,
                field="GT",
                value=safe_text(text),
                rule="TIM-53 §3.2 genotype order",
            )
        )
    if parsed.code == "REC_GT_MISSING":
        state = "MISSING"
    elif parsed.code == "REC_GT_INVALID":
        state = "INVALID"
    else:
        state = "PRESENT"
    mvp = (
        parsed.code is None
        and parsed.mvp_shape
        and keys[0] == "GT"
        and not blocking
        and not field_invalid
        and pos_ok
    )
    return "single", state, text, mvp, findings


def _support_name(allele: AlleleView) -> str:
    if allele.primary_class == "invalid" or not allele.storable:
        return "invalid"
    if allele.primary_class in {"snv", "small_indel"} and allele.state != "UNSUPPORTED":
        return "supported"
    return "unsupported"


def _call_key(*, sites_only: bool, format_text: str | None, disposition: str, gt_text: str | None) -> str:
    if disposition == "duplicated":
        return "unusable"
    if disposition == "single" and gt_text is None:
        return "no-call"
    gt_count = 0 if format_text is None else format_text.split(":").count("GT")
    if disposition != "single":
        gt_count = 0
    return genotype_call_key(sites_only=sites_only, gt_count=gt_count, gt_text=gt_text)


def _record_state(field_invalid: bool, alleles: list[AlleleView], structural_base: bool) -> str:
    if field_invalid:
        return "INVALID"
    if any(allele.state == "USABLE" for allele in alleles):
        return "USABLE"
    if any(allele.state == "INVALID" or not allele.storable for allele in alleles):
        return "INVALID"
    if any(allele.state == "UNSUPPORTED" for allele in alleles):
        return "UNSUPPORTED"
    if not structural_base:
        return "NOT_ASSESSED"
    return "NOT_ASSESSED"


def _unparsed(line_number: int, text: str, state: str, *, unterminated: bool = False) -> RecordView:
    disposition = "absent"
    genotype_state = "MISSING" if state != "NOT_ASSESSED" else "MISSING"
    if state == "NOT_ASSESSED":
        # Unterminated tail is not a sites-only genotype. The schema allows
        # absent + MISSING, which does not claim a genotype was read.
        genotype_state = "MISSING"
        state = "NOT_ASSESSED"
    return RecordView(
        line_number=line_number,
        retention="unparsed",
        retained_line=text,
        record_state=state,
        gt_key_disposition=disposition,
        genotype_state=genotype_state,
        genotype_text=None,
        alleles=(),
        unterminated=unterminated,
    )


def _retarget(allele: AlleleView, state: str) -> AlleleView:
    return AlleleView(
        allele.alt_index,
        allele.token,
        allele.primary_class,
        allele.reasons,
        state,
        allele.storable,
    )


def _suffix_code(path: Path) -> str | None:
    name = path.name.lower()
    if name.endswith(".bcf"):
        return "VCF_BCF_UNSUPPORTED"
    if name.endswith(".ped"):
        return "VCF_PEDIGREE_UNSUPPORTED"
    for suffix in (".bam", ".cram", ".fastq", ".fq", ".fasta", ".fa", ".sam"):
        if name.endswith(suffix):
            return "VCF_NOT_VCF"
    return None


def _first_line_code(text: str, raw: bytes) -> str | None:
    if raw.startswith(b"\xef\xbb\xbf") or text.startswith("\ufeff"):
        return "VCF_FILEFORMAT_MISSING"
    if text in _VERSIONS:
        return None
    if text.startswith("##fileformat=VCF"):
        return "VCF_VERSION_UNSUPPORTED"
    if _pedigree_line(text):
        return "VCF_PEDIGREE_UNSUPPORTED"
    return "VCF_FILEFORMAT_MISSING"


def _pedigree_line(text: str) -> bool:
    token = text.split("\t", 1)[0].lstrip("#").lower()
    return token in {"fam", "familyid", "family"}


def _decode(raw: bytes) -> str | None:
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return None


def _meta_line(line: str, declarations: list[str], format_ids: set[str]) -> bool:
    """Return true when a contig line is not a structured build site."""
    if line.startswith("##reference="):
        value = line.split("=", 1)[1].strip()
        if value and not _locator(value):
            declarations.append(value)
        return False
    if line.startswith("##contig"):
        parsed = _structured(line)
        if parsed is None or parsed[0] != "contig":
            return True
        for key, value in parsed[1]:
            if key != "assembly":
                continue
            if value.strip() == "":
                declarations.append("")
            elif not _locator(value):
                declarations.append(value)
        return False
    if line.startswith("##FORMAT"):
        parsed = _structured(line)
        if parsed is not None and parsed[0] == "FORMAT":
            for key, value in parsed[1]:
                if key == "ID" and value != "":
                    format_ids.add(value)
    return False


def _locator(value: str) -> bool:
    return "://" in value or "/" in value or "\\" in value


def _structured(line: str) -> tuple[str, list[tuple[str, str]]] | None:
    if not line.startswith("##") or not line.endswith(">"):
        return None
    head, sep, rest = line[2:].partition("=<")
    if not sep or not rest.endswith(">"):
        return None
    body = rest[:-1]
    parts = _split_commas(body)
    if parts is None:
        return None
    attributes: list[tuple[str, str]] = []
    for part in parts:
        if _count_unquoted(part, "=") != 1:
            return None
        raw_key, raw_value = _split_once(part)
        value = _decode_value(raw_value)
        if value is None:
            return None
        attributes.append((raw_key.strip(), value))
    return head, attributes


def _split_commas(body: str) -> list[str] | None:
    return _split_outside(body, ",")


def _split_outside(text: str, separator: str) -> list[str] | None:
    parts: list[str] = []
    buf: list[str] = []
    quoted = False
    index = 0
    while index < len(text):
        char = text[index]
        if quoted and char == "\\" and index + 1 < len(text):
            buf.append(char)
            buf.append(text[index + 1])
            index += 2
            continue
        if char == '"':
            quoted = not quoted
            buf.append(char)
            index += 1
            continue
        if not quoted and char in "<>":
            return None
        if not quoted and char == separator:
            parts.append("".join(buf))
            buf = []
            index += 1
            continue
        buf.append(char)
        index += 1
    if quoted:
        return None
    parts.append("".join(buf))
    return parts


def _count_unquoted(text: str, char: str) -> int:
    count = 0
    quoted = False
    index = 0
    while index < len(text):
        current = text[index]
        if quoted and current == "\\" and index + 1 < len(text):
            index += 2
            continue
        if current == '"':
            quoted = not quoted
        elif not quoted and current == char:
            count += 1
        index += 1
    return count


def _split_once(text: str) -> tuple[str, str]:
    quoted = False
    index = 0
    while index < len(text):
        current = text[index]
        if quoted and current == "\\" and index + 1 < len(text):
            index += 2
            continue
        if current == '"':
            quoted = not quoted
        elif not quoted and current == "=":
            return text[:index], text[index + 1 :]
        index += 1
    return text, ""


def _decode_value(raw: str) -> str | None:
    text = raw.strip()
    if not text.startswith('"'):
        return text
    if len(text) < 2 or not text.endswith('"'):
        return None
    inner = text[1:-1]
    out: list[str] = []
    index = 0
    while index < len(inner):
        if inner[index] == "\\" and index + 1 < len(inner) and inner[index + 1] in {'"', "\\"}:
            out.append(inner[index + 1])
            index += 2
            continue
        out.append(inner[index])
        index += 1
    return "".join(out)


def _finding(
    code: str,
    severity: str,
    scope: str,
    message: str,
    *,
    line_number: int | None = None,
    field_name: str | None = None,
    field: str | None = None,
    value: str | None = None,
    rule: str = "",
) -> Finding:
    return Finding(
        code=code,
        severity=severity,
        scope=scope,
        message=message,
        line_number=line_number,
        field=field if field is not None else field_name,
        value=value,
        rule=rule,
    )


def _field(name: str, value: str, line_number: int, message: str) -> Finding:
    return _finding(
        "REC_FIELD_TYPE",
        "error",
        "field",
        message,
        line_number=line_number,
        field=name,
        value=safe_text(value),
        rule="TIM-53 §3.1 fields",
    )


def _early_finding(header: HeaderInfo) -> Finding:
    code = header.early_code or "VCF_NOT_VCF"
    messages = {
        "VCF_BCF_UNSUPPORTED": "BCF is not a text VCF. It is not reinterpreted as one.",
        "VCF_PEDIGREE_UNSUPPORTED": "Pedigree input is rejected. No inheritance result is produced.",
        "VCF_NOT_VCF": "The file is not UTF-8 text VCF 4.2–4.5.",
        "VCF_FILEFORMAT_MISSING": "Line 1 is not an accepted ##fileformat line. A BOM is not stripped.",
        "VCF_VERSION_UNSUPPORTED": "The fileformat line is VCF but not version 4.2, 4.3, 4.4, or 4.5.",
        "VCF_HEADER_COLUMNS": "The column header is missing or does not contain the fixed columns.",
        "VCF_MULTISAMPLE": "More than one sample column is present. No sample is selected.",
    }
    return _finding(
        code,
        "error",
        "file",
        messages.get(code, code),
        line_number=header.early_line,
        value=header.early_value,
        rule="TIM-53 §3.2 file-level",
    )


class _Prefixed:
    def __init__(self, prefix: bytes, raw: CappedRaw) -> None:
        self._prefix = bytearray(prefix)
        self._raw = raw

    def read(self, size: int = -1) -> bytes:
        if size is None or size < 0:
            self._raw.unbounded_reads += 1
            raise RuntimeError("unbounded read refused")
        if self._prefix:
            take = bytes(self._prefix[:size])
            del self._prefix[:size]
            if len(take) < size:
                take += self._raw.read(size - len(take))
            return take
        return self._raw.read(size)

    def close(self) -> None:
        return None
