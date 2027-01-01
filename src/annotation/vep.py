"""Opt-in human GRCh38 Ensembl VEP region connector. No user uploads."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import re
import time

import requests

ROOT = "https://rest.ensembl.org"
ADAPTER = "ensembl-vep-region/2"
MAX_RESPONSE_BYTES = 32 * 1024 * 1024
RIGHTS = {
    "terms": "https://www.ensembl.org/info/about/legal/disclaimer.html",
    "attribution": "Ensembl / EMBL-EBI; check third-party attribution separately",
    "commercial_use": "UNKNOWN", "redistribution": "UNKNOWN", "share_alike": "UNKNOWN",
    "license": "UNKNOWN", "derivative_database": "UNKNOWN", "storage": "UNKNOWN",
    "retrieval": "UNKNOWN", "review": "REVIEW_REQUIRED",
    "restrictions": "Check third-party terms before exporting any underlying data.",
}


class Mismatch(ValueError):
    """The result cannot be assigned to this edit."""


@dataclass(frozen=True)
class Artifact:
    url: str
    release: str
    software: str
    retrieved_at: datetime
    raw: bytes
    mode: str = "remote"
    metadata: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.mode not in ("remote", "local"):
            raise ValueError("invalid_provider")
        if not self.release.strip() or not self.software.strip() or not self.url:
            raise ValueError("versioned artifact metadata required")
        if self.retrieved_at.utcoffset() is None or not isinstance(self.raw, bytes):
            raise ValueError("expected timestamp with timezone and raw bytes")


def region_url(edit):
    contig = edit.reference.contig.removeprefix("chr")
    if edit.reference.assembly != "GRCh38" or not re.fullmatch(r"[1-9]|1[0-9]|2[0-2]|X|Y", contig):
        raise Mismatch("unsupported_reference")
    return (f"{ROOT}/vep/human/region/{contig}:{edit.start+1}-{edit.end}:1/"
            f"{edit.alt or '-'}?mane=1")


def remote_versions():
    return _request(None)


def fetch(edit):
    return _request(region_url(edit))


def _request(url):
    with requests.Session() as session:
        session.headers.update({"Content-Type": "application/json", "Accept": "application/json"})

        def get(endpoint):
            for attempt in range(3):
                try:
                    response = session.get(endpoint, timeout=(5, 40), allow_redirects=False, stream=True)
                except (requests.Timeout, requests.ConnectionError):
                    if attempt == 2:
                        raise
                    time.sleep(2**attempt)
                    continue
                if response.is_redirect:
                    response.close()
                    raise Mismatch("unexpected_redirect")
                if response.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                    delay = response.headers.get("Retry-After", str(2**attempt))
                    if delay.isdigit() and int(delay) <= 10:
                        response.close()
                        time.sleep(int(delay))
                        continue
                try:
                    response.raise_for_status()
                except requests.HTTPError:
                    response.close()
                    raise
                return response

        def versions():
            releases = get(ROOT + "/info/data").json()["releases"]
            software = get(ROOT + "/info/software").json()["release"]
            if len(releases) != 1 or not all(type(v) is int for v in [*releases, software]):
                raise Mismatch("ambiguous_release")
            return str(releases[0]), str(software)

        before = versions()
        if url is None:
            return dict(release=before[0], software=before[1], cache="UNKNOWN")
        response = get(url)
        length = response.headers.get("Content-Length")
        if length and length.isdigit() and int(length) > MAX_RESPONSE_BYTES:
            response.close()
            raise Mismatch("provider_response_too_large")
        try:
            if response.raw is None:
                # Lightweight response fixtures may provide only an in-memory body.
                data = response.content
                if len(data) > MAX_RESPONSE_BYTES:
                    raise Mismatch("provider_response_too_large")
            else:
                chunks = []
                size = 0
                for chunk in response.iter_content(chunk_size=64 * 1024):
                    if not chunk:
                        continue
                    size += len(chunk)
                    if size > MAX_RESPONSE_BYTES:
                        raise Mismatch("provider_response_too_large")
                    chunks.append(chunk)
                data = b"".join(chunks)
        finally:
            response.close()
        received = datetime.now(timezone.utc)
        metadata = {
            "http_status": response.status_code, "content_type": response.headers.get("Content-Type"),
            "etag": response.headers.get("ETag"), "date": response.headers.get("Date")}
        try:
            if versions() != before:
                metadata["verification_error"] = "release_changed"
        except (requests.RequestException, ValueError, KeyError, TypeError):
            metadata["verification_error"] = "release_unverified"
        if "verification_error" in metadata:
            metadata["versions_before"] = before
            before = ("UNKNOWN", "UNKNOWN")
        return Artifact(url, *before, received, data, metadata=metadata)


def _records(items):
    if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
        raise ValueError("invalid record list")
    return enumerate(items)


def project(edit, artifact):
    """Only exact forward-strand allele matches contribute evidence."""
    rows = json.loads(artifact.raw)
    single_object = artifact.mode == "local" and isinstance(rows, dict)
    if single_object:
        rows = [rows]
    if not isinstance(rows, list) or not rows or not all(isinstance(item, dict) for item in rows):
        raise ValueError("expected a non-empty VEP response list")
    if len(rows) != 1:
        raise Mismatch("ambiguous_vep_rows")
    row = rows[0]
    alt = edit.alt or "-"
    binding = dict(assembly_name="GRCh38", seq_region_name=edit.reference.contig.removeprefix("chr"),
                   strand=1, start=edit.start+1, end=edit.end, allele_string=f"{edit.ref or '-'}/{alt}")
    # Python equality is deliberately insufficient here: True == 1 and
    # 1.0 == 1. Provider coordinates and strand must be literal JSON integers,
    # while identifiers and allele spelling must be literal strings.
    integer_fields = ("start", "end", "strand")
    string_fields = ("assembly_name", "seq_region_name", "allele_string")
    if artifact.url != source_locator(edit, artifact.mode):
        raise Mismatch("vep_binding_mismatch")
    if any(type(row.get(key)) is not int for key in integer_fields):
        raise Mismatch("vep_binding_mismatch")
    if any(not isinstance(row.get(key), str) for key in string_fields):
        raise Mismatch("vep_binding_mismatch")
    if any(row.get(key) != value for key, value in binding.items()):
        raise Mismatch("vep_binding_mismatch")

    transcripts, observations, assertions, xrefs = [], [], [], []
    transcript_items = row.get("transcript_consequences")
    if transcript_items is None:
        transcript_items = []
    incomplete = []
    seen_transcripts = set()
    for i, t in _records(transcript_items):
        if not isinstance(t.get("variant_allele"), str) or t["variant_allele"] != alt:
            raise Mismatch("transcript_allele_mismatch")
        transcript_id = t.get("transcript_id")
        if isinstance(transcript_id, str) and transcript_id:
            if transcript_id in seen_transcripts:
                raise Mismatch("ambiguous_transcript_consequence")
            seen_transcripts.add(transcript_id)
        terms = t.get("consequence_terms")
        if not (isinstance(terms, list) and terms and all(isinstance(x, str) and x for x in terms)
                and all(isinstance(t.get(k), str) and t[k] for k in ("gene_id", "transcript_id"))):
            incomplete.append(i)
            continue
        transcript = {key: t[key] for key in
                      ("gene_id", "transcript_id", "consequence_terms")}
        # These VEP fields are optional. A JSON null means no supplied value,
        # not a failed annotation and not a positive biological assertion.
        for key in ("gene_symbol", "hgnc_id", "biotype", "mane_select", "amino_acids"):
            value = t.get(key)
            if value is None:
                continue
            if not isinstance(value, str):
                raise ValueError(f"invalid optional transcript field: {key}")
            transcript[key] = value
        transcript.update(locator=f"/0/transcript_consequences/{i}",
                          mane_state="PRESENT" if transcript.get("mane_select") else "UNKNOWN")
        transcripts.append(transcript)

    colocated_items = row.get("colocated_variants")
    if colocated_items is None:
        colocated_items = []
    for i, record in _records(colocated_items):
        # Do not rely on Python bool/int equality for genomic coordinates.
        if (type(record.get("start")) is not int or type(record.get("end")) is not int
                or type(record.get("strand")) is not int):
            continue
        if (record.get("seq_region_name"), record["start"], record["end"], record["strand"]) != (
                binding["seq_region_name"], binding["start"], binding["end"], binding["strand"]):
            continue
        allele_string = record.get("allele_string")
        if not isinstance(allele_string, str):
            raise Mismatch("colocated_allele_mismatch")
        alleles = allele_string.split("/")
        # VEP can report a colocated multiallelic record. Its REF must bind
        # exactly, and every ALT token must be non-empty and unique.
        if (len(alleles) < 2 or any(not token for token in alleles)
                or alleles[0] != (edit.ref or "-")
                or len(set(alleles)) != len(alleles)):
            continue
        colocated_alts = alleles[1:]
        if alt not in colocated_alts:
            continue
        record_id = record.get("id")
        if not isinstance(record_id, str) or not record_id:
            continue
        locator = f"/0/colocated_variants/{i}"
        ref = dict(record_id=record_id, locator=locator)
        xrefs.append(ref)

        # Population values are allele-specific. Never borrow frequencies
        # from another ALT in a multiallelic provider record.
        frequencies = record.get("frequencies")
        if frequencies is None:
            frequencies = {}
        if not isinstance(frequencies, dict):
            raise ValueError("invalid frequencies")
        allele_frequencies = frequencies.get(alt)
        if allele_frequencies is None:
            allele_frequencies = {}
        if not isinstance(allele_frequencies, dict):
            raise ValueError("invalid allele frequencies")
        for population, value in allele_frequencies.items():
            if population not in {"afr", "amr", "eas", "eur", "sas"} or value is None:
                continue
            if type(value) not in (int, float) or not 0 <= value <= 1:
                raise ValueError("invalid population frequency")
            observations.append(dict(**ref, population=population, frequency=value))

        # Synonyms, publications and somatic flags describe the external
        # record as a whole, not a particular ALT. Project them only when
        # the external record is unambiguously biallelic.
        if len(colocated_alts) == 1:
            synonyms = record.get("var_synonyms")
            if synonyms is None:
                synonyms = {}
            if not isinstance(synonyms, dict) or not all(isinstance(k, str) for k in synonyms):
                raise ValueError("invalid variant synonyms")
            for namespace, labels in synonyms.items():
                if not isinstance(labels, list):
                    raise ValueError("invalid synonyms")
                token = namespace.replace("~", "~0").replace("/", "~1")
                for j, label in enumerate(labels):
                    if isinstance(label, str) and label:
                        assertions.append(dict(record_id=record_id,
                                               locator=f"{locator}/var_synonyms/{token}/{j}",
                                               claim={"namespace": namespace, "external_synonym": label}))
            publications = record.get("pubmed")
            if publications is None:
                publications = []
            if not isinstance(publications, list):
                raise ValueError("invalid publication references")
            for j, pmid in enumerate(publications):
                if str(pmid).isdigit():
                    assertions.append(dict(record_id=record_id, locator=f"{locator}/pubmed/{j}",
                                           claim={"publication_xref": str(pmid)}))
            if "somatic" in record and type(record["somatic"]) is int and record["somatic"] in (0, 1):
                assertions.append(dict(record_id=record_id, locator=f"{locator}/somatic",
                                       claim={"source_somatic_flag": record["somatic"]}))
    if incomplete and not transcripts:
        raise ValueError("no valid transcript consequence")
    if single_object:
        for item in transcripts + observations + assertions + xrefs:
            item["locator"] = item["locator"].removeprefix("/0")
    transcript_state = ("UNKNOWN" if "transcript_consequences" not in row
                        or row["transcript_consequences"] is None else "NOT_FOUND")
    return dict(transcripts=transcripts, genes=sorted({t["gene_id"] for t in transcripts}),
                transcript_state="PRESENT" if transcripts else transcript_state,
                population_state="PRESENT" if observations else "UNKNOWN",
                incomplete_transcript_indexes=incomplete, observations=observations, xrefs=xrefs), assertions


def source_locator(edit, mode):
    url = region_url(edit)
    return url if mode == "remote" else url.replace(ROOT, "local://ensembl")
