"""Capabilities and controlled values. Only GN-edit/1 creates an object identity."""
from enum import StrEnum


class Category(StrEnum):
    GENE = "gene"
    TRANSCRIPT = "transcript"
    CONSEQUENCE = "functional_consequence"
    ONTOLOGY = "sequence_ontology"
    PROTEIN = "protein_consequence"
    FREQUENCY = "population_frequency"
    POPULATION = "population_specific_frequency"
    ASSERTION = "database_assertion"
    KNOWLEDGE = "gene_knowledge"
    CONTEXT = "genomic_context"
    PREDICTION = "prediction"
    EVIDENCE = "research_evidence"
    METADATA = "source_metadata"


class Kind(StrEnum):
    OBSERVED = "observed"
    ASSERTED = "source_assertion"
    COMPUTED = "computed"
    CURATED = "curated"


class State(StrEnum):
    PRESENT = "PRESENT"
    ZERO = "ZERO"
    UNKNOWN = "UNKNOWN"
    ABSENT = "NOT_REPORTED"
    NA = "NOT_APPLICABLE"
    NOT_FOUND = "NOT_FOUND"
    NOT_ASSESSED = "NOT_ASSESSED"
    UNSUPPORTED = "UNSUPPORTED"
    AMBIGUOUS = "AMBIGUOUS"
    CONFLICT = "CONFLICTING"
    ERROR = "ERROR"


TYPES = ("SNV", "insertion", "deletion")
UNSUPPORTED = ("MNV", "complex", "SV", "CNV", "repeat", "haplotype", "gene", "region",
               "transcript", "protein")
BASE = (Category.GENE, Category.TRANSCRIPT, Category.CONSEQUENCE, Category.ONTOLOGY,
        Category.PROTEIN, Category.CONTEXT, Category.METADATA)
REMOTE = (Category.POPULATION, Category.ASSERTION, Category.EVIDENCE)


def capabilities(mode):
    if mode not in ("remote", "local"):
        raise ValueError("invalid_provider")
    return dict(provider=mode, identity="GN-edit/1", representation="GenomicEdit",
                assembly="GRCh38", species="homo_sapiens", types=TYPES, unsupported=UNSUPPORTED,
                categories=BASE + (REMOTE if mode == "remote" else ()))


def object_type(outcome):
    edit = outcome.result_edit
    if not edit:
        return None
    return "insertion" if not edit.ref else "deletion" if not edit.alt else "SNV"


def describe(output, claims, mode):
    supported = capabilities(mode)["categories"]
    states = {c.value: State.ABSENT if c in supported else State.UNSUPPORTED for c in Category}
    states[Category.CONTEXT] = states[Category.METADATA] = State.PRESENT
    for category in BASE[:4]:
        states[category] = output["transcript_state"]
    for row in output["transcripts"]:
        row.update(kind=Kind.COMPUTED, category=Category.CONSEQUENCE)
        if row.get("amino_acids"):
            states[Category.PROTEIN] = State.PRESENT
    for row in output["observations"]:
        row.update(kind=Kind.OBSERVED, category=Category.POPULATION,
                   state=State.ZERO if row["frequency"] == 0 else State.PRESENT)
    if mode == "remote" or output["observations"]:
        states[Category.POPULATION] = output["population_state"]
    flags = {}
    for item in claims:
        claim = item["claim"]
        category = Category.EVIDENCE if "publication_xref" in claim else Category.ASSERTION
        states[category] = State.PRESENT
        claim.update(category=category, kind=Kind.ASSERTED, state=State.PRESENT)
        if "source_somatic_flag" in claim:
            flags.setdefault(item["record_id"], set()).add(claim["source_somatic_flag"])
    for item in claims:
        if "source_somatic_flag" in item["claim"] and len(flags[item["record_id"]]) > 1:
            item["claim"]["state"] = states[Category.ASSERTION] = State.CONFLICT
    output["coverage"] = states
    output["missing_categories"] = [c for c in supported if states[c] not in (State.PRESENT, State.CONFLICT)]
