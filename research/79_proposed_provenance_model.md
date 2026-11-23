# 79. Proposed provenance model

Accessed 23 November 2026. This is a conceptual model. It is not a schema migration, not SQL, and not a storage engine.

The path it must support in one direction is: local interpretation, to the rule or mapping, to the claim, to the evidence assessment, to the source, to the exact location and version.

The reverse path is: a source update or retraction, to the claims that cite it, to the rules that use those claims, to the interpretations that use those rules.

## Entities

### Claim

One checkable statement. Identifier stable. Attributes: text or faithful short form, gene or genes, allele or drug or outcome, claim type (identity, function, phenotype, association, recommendation, warning, pathway, laboratory limit), local locator, current intended use. A paragraph with two statements is two claims. Claims are immutable. A correction creates a new claim and a supersession link. The old claim remains.

### Source

A citable object. Attributes: title, authors or organization, source type (primary study, systematic review, guideline, regulatory label, reference database, commentary, local synthesis), publisher, DOI or PMID or URL or accession, publication date, version or release, last-updated date, access date, inspection status (full text, extract, abstract, inaccessible, secondary only), retraction or correction flag. One source supports many claims. The source row is not edited into a new identity when a new edition appears. The new edition is a new source, linked as successor.

### Evidence

The source’s own statement, not our grade. Attributes: source identifier, exact table or page or row or accession, quotation or bounded paraphrase, the source’s own rating in the source’s words (CPIC Strong, ClinPGx 1A, DPWG text, ACMG recommendation). No universal score attribute. If a cross-source note is stored, it is a separate field from the original rating, and it must name its method.

### ClaimEvidence

The link. Attributes: claim, evidence, role (supports, contradicts, context, superseded_by, secondary_pointer), applicability (direct, partial, indirect, out of scope, unknown), applicability note (population, drug, dose, transcript, build, zygosity, phase, resolution). Cardinality is many-to-many. A contradiction does not delete the supporting link.

### Applicability

Can be a set of attributes on ClaimEvidence rather than a free-text blob: allele match, transcript version, assembly, phase required, copy number required, population, age context, drug, indication, assay class. Unknown stays unknown. It is not coerced to direct.

### Conflict

Attributes: two or more claim or evidence identifiers, kind (factual, nomenclature, methodological, population, temporal, interpretive), status (unresolved, version_identified, local_only), what would resolve it. A conflict does not choose a winner. Resolved version changes still keep both evidence rows.

### GuidelineRecommendation

A subtype of evidence for class E. Attributes: organization, title, version, date, strength, evidence rating, intended population, drug, table identifier. It does not imply GenomIQ revalidated the trial.

### RegulatoryStatement

A subtype for class F. Attributes: authority, product, label revision date, section, wording, force (mandates testing, consider testing, describes association, warning only, unknown). Unknown force is the default until the label is opened. A gene mentioned in a label is not automatically “mandates.”

### ReviewEvent

Attributes: date, reviewer role, scope, outcome (confirmed, challenged, not re-opened), sources touched. This project’s access date is a review event. It is not the publication date and not an ingestion date. No personal name is required. No approval flag is set unless an approval record exists. None does.

### Version

Attributes: entity type, entity identifier, version label, effective date, superseded date or null, successor identifier or null. Historical rows stay queryable. Current is a status, not a deletion of history.

## Relationships

- Interpretation uses one or more rules.
- A rule uses one or more claims.
- A claim has one or more ClaimEvidence links.
- Each link points at one Evidence row and one Source.
- A Conflict points at two or more links or claims and does not remove them.
- A Source may have a successor Source.
- A ReviewEvent points at the claims and sources it touched.

Cardinality: interpretation to rule, many to many, because one HLA result enters more than one drug rule and one rule can use several interpretations. Claim to source, many to many. Conflict to claim, one to many.

## Immutability

Published evidence text, source identity, and claim text do not change in place. A retraction sets a flag and a date on the source and propagates along ClaimEvidence to a review queue. It does not rewrite the claim into the retracted paper’s opposite. A local correction is a new claim with `supersedes` pointing at the old claim. Both remain.

## Forward trace

From a local phenotype cell: locator, to claim identifier, to ClaimEvidence, to source version and table, to applicability. If any link is missing, the interpretation is not traceable and is not treated as guideline-backed.

## Reverse trace

From a workbook dated 26 October 2026, or from a future DPYD guideline: source identifier, to evidence rows taken from it, to claims, to rules, to interpretations. CF-01 is the test. The 0.5 evidence and the 0.75 note are both reachable. Publishing 0.75 later adds a source. It does not erase S09.

## What this model refuses

One evidence score. Silent overwrite of a historical band. A secondary summary stored as the primary guideline. An inaccessible PharmVar page stored as “no alleles.” A missing partner stored as normal. An FDA string stored as RegulatoryStatement with force “mandatory” when the label was not opened.

## Implementation note

Tables, files, or graph storage can all hold these entities. The requirement is the links and the immutability, not a vendor. No production store is created here.
