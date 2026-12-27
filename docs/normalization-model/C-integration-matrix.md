# C — Integrated requirements matrix

One pipeline serves all six problems. ARTICLE and IDEAS were read in full through Notion MCP. Public evidence refers to [B](B-dragen-principles.md) and [sources](00-index.md). The Linear column below is deliberately qualified because the issue records were not accessible.

## Evidence and traceability

[ARTICLE](https://app.notion.com/p/4413c57d09d180cb9857e769d87320bb) discusses Tan et al., GATK, VRS, SPDI and bcftools, reference validation and the distinction between sequence equivalence and biological origin. Its six concluding questions define P1–P6. Its proposed build/contig/POS/REF/ALT key is a starting point, not evidence that a sequence digest is already present in code. The article's report of 96.6% agreement is specific to the study it describes and is not a GENOMIQ result.

[IDEAS](https://app.notion.com/p/43c3c57d09d1808798b8f144f8f52705) explicitly proposes a TIM-53 reference manager shared by TIM-58. Its mapping is a design proposal. [TIM-53 input contract](../wes-wgs/TIM-53-vcf-input-contract.md) and [TIM-58 verification](../wes-wgs/TIM-58-post-audit-verification.md) are local evidence of project decisions and prior verification, not independently retrieved Linear records. TIM-58 and TIM-53 descriptions, comments, links and current status remain unverified. No issue was modified.

| Scientific problem | ARTICLE requirement | IDEAS principle | Linear decision or constraint | Existing capability | Gap | Proposed mechanism | Validation criterion |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P1 Ambiguity | Equivalent repeat placements converge on one reference | Parsimony, left alignment | Unverified in Linear; local TIM-53 contract assigns alignment to TIM-58 | left_align and per-allele workflow | Helper accepts mismatched REF; ambiguous bases can succeed | Verify original REF, minimize and left-shift on pinned sequence | Equivalent homopolymer and tandem edits converge; idempotent |
| P2 Algorithm | Deterministic reference-aware procedure with explicit limits | Reference validation, idempotency, conformance tests | Unverified; local audit F1–F6 identifies orchestration and trust gaps | Registered supplied bases and separate validation | No trusted pinned FASTA loading or end-to-end execution established | Explicit gates, sequence comparison, versioned outcomes and provenance | Missing, wrong, corrupted and mismatching references never produce identity |
| P3 Decomposition | Preserve genotype and allele-specific information | Multiallelic decomposition with genotype remapping | Unverified; local contract preserves source and blocks unsupported classes | Per-ALT classification and source indices | No general lossless biallelic genotype export established | Indexed views, original GT and fields retained, explicit lossy projections | 1\|2 and A/R/G vectors retain original meaning |
| P4 Format independence | VCF, SPDI and VRS encode different views | Canonical allele identity | Unverified; local key is build/contig/POS/REF/ALT | VCF-oriented normalized tuple | No verified SPDI/VRS adapters or sequence-digest key | Versioned interbase edit with separate adapters | Round trips preserve the edited sequence on the same reference |
| P5 Reference dependency | Sequence accession/version and mapping matter | Build validation, contig normalization, REF validation | Unverified; local audit assigns trusted resource ownership to TIM-53 | Manifest registration, aliases and supplied-sequence checks | Trusted resource origin and sequence identity not guaranteed by labels | Shared pinned reference manifest, explicit aliases, exact REF check | Wrong build, unknown alias, mismatched digest and absent resource cannot succeed |
| P6 Identity and equivalence | Sequence equivalence does not prove biological origin | Canonical identity, provenance, original preservation | Unverified; local audit F4/F6/F7 records integrity and replay concerns | Unique tuple, links, source records | SQL bypass, caller UUID and failed replay risks; equivalence reporting incomplete | Sequence-scoped key, atomic resolution, versioned history, separate mapped comparison | Equivalent edits share a key only in proven context; distinct observations remain distinct |

## IDEAS coverage

| IDEAS principle | Disposition | Evidence and boundary |
| --- | --- | --- |
| Reference build validation | Required gate | TIM-53 resolves a pinned resource; no build inference |
| Contig normalization | Explicit registered aliases | No blind prefix removal |
| Parsimonious representation | Adopt for supported literal edits | Public DRAGEN describes VCF padding; internal coordinates follow the proposal |
| Left alignment | Adopt with complete reference context | Public DRAGEN documents left alignment; incomplete context is unresolved |
| Multiallelic decomposition | Adapt as indexed projection | Preserve joint GT and A/R/G fields; no automatic lossless split claim |
| Reference validation | Required before transformation | Exact REF comparison plus resource integrity; independent of build labels |
| Canonical allele identity | Proposed versioned sequence-scoped key | Vendor documentation does not establish this GENOMIQ key |
| Idempotency | Required invariant | Separate semantic normalization from request replay |
| Provenance | Required on all outcomes | Record algorithm, reference and source lineage |
| Original data preservation | Required | Retain source record, ALT order, sample and header data |
| Conformance tests | Required specification | Synthetic fixtures and negative controls in [I](I-conformance.md) |

IDEAS assigns resource management, transcript and annotation resources, ALT relationships and specialized CNV indices to TIM-53. Only verified reference access and scoped mapping evidence enter this model. TIM-54 ingestion owns source capture, TIM-55 orchestration owns execution history, TIM-56 alignment and TIM-57 calling, evidence, CNV/SV/repeat and clinical downstream work remain outside normalization. DRAGEN's documented MNP atomization is not adopted by default because it can lose joint meaning.

| Problem | Existing GENOMIQ capability | Relevant public DRAGEN principle | Proposed GENOMIQ mechanism | Expected result |
| --- | --- | --- | --- | --- |
| P1 | classify_token and left_align support simple sequence alleles. normalize_allele checks reference and reserves a build-aware key. | Parsimony and left alignment, S2/S9 | Retain verified simple-allele foundation, specify interbase canonical edit and test invariants. | Equivalent supported edits on one pinned sequence share a key. |
| P2 | Validation and normalization are separate calls. The public helper lacks its own REF check. Legacy ingest failed in the previous audit. | Reference resources and normalization, S2/S3 | Require validated reference, explicit gates, complete shift search and final edit conservation. | Deterministic success or an explicit non-success outcome. |
| P3 | Parser stores ALT indices and separate interpretations. It marks complex and symbolic classes unsupported. | Multiallelic records and MNP output, S2 | Preserve source, project per ALT with index maps, prohibit silent atomization. | No genotype, phase or evidence silently changes. |
| P4 | Existing normalized tuple uses build, contig, position, REF and ALT. | VCF output convention, S2 | Define sequence identity plus zero-based interval and replacement. Provide adapters for VCF, SPDI and VRS. | Format-independent edits with explicit conversion checks. |
| P5 | register_reference records manifest hashes and aliases. validate_execution compares supplied bases. No pinned FASTA loader was found. | Reference resource support, S3 | Pin sequence digests, accessions, assembly membership and mapping evidence. | No coordinate comparison without a reference context. |
| P6 | Unique tuple and provenance links support same-key reuse. Caller supplies UUID and failed replay omits validation ID. | Limits of unique representation for complex repeats, S2 | Separate textual, normalized, local sequence, mapped and biological assertions. Record proof and uncertainty. | No unsupported global identity claim. |

## Local evidence and limits

- src/wes_wgs_ingest/classify.py classifies per ALT, including the 1–50 bp pure-indel boundary and unsupported complex classes.
- src/wes_wgs_ingest/normalize.py implements left_align, _ref_agrees, _registered_bases and _reserve_variant. Its key lacks sequence digest and its non-success request hash omits validation identity.
- src/wes_wgs_ingest/validate.py registers supplied in-memory contigs and compares against their checksums. This does not authenticate a human reference dataset.
- src/wes_wgs_ingest/execute.py records normalization as not run. The separate legacy persist.py path is incompatible with the current schema in the prior executed round trip.
- docs/wes-wgs/TIM-53-vcf-input-contract.md defines the current eligibility policy. TIM-56's design and SQL migrations establish source and execution provenance.

These are implementation observations, not proof of scientific validity. The [previous verification report](../wes-wgs/TIM-58-post-audit-verification.md) records 185 passing tests and one ingestion error. The proposed model does not authorize changing those components.
