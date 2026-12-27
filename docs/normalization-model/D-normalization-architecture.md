# D — Integrated normalization architecture

This is a logical computational contract. It specifies no physical storage, service deployment or migration. The existing VCF ingestion pipeline remains unchanged. The model accepts a source adapter result and returns a derived result with evidence.

## Flow

Source → immutable source envelope → syntax and reference gates → per-ALT projection → reference comparison → supported edit normalization → semantic validation → canonical key → scoped equivalence assessment → provenance result.

Source projection is distinct from biological decomposition. A record-level gate such as SVTYPE can block all alleles. An unsupported ALT alone does not block supported siblings. Reference comparison uses the original REF before trimming. Canonicalization uses the sequence resolved for that source. Equivalence across references is a separate, optional assessment after local normalization.

| Stage | Input and precondition | Processing and output | Validation, failure and preservation |
| --- | --- | --- | --- |
| 1 Intake | Source bytes and declared format | Decode through a versioned adapter into a source envelope | Reject unsupported encoding or format; retain original bytes or an immutable retrievable digest reference |
| 2 Preserve | Envelope | Capture source record locator, raw fields, header definitions and content digest | Verify locator and digest; never overwrite source |
| 3 Validate syntax | Parsed fields | Check coordinates, allele syntax, cardinalities and sample shape | Invalid data stays visible with field findings; no fabricated values |
| 4 Resolve reference | Explicit build and sequence declarations | Resolve one pinned sequence and registered alias | Missing, conflicting or unknown context blocks canonical success |
| 5 Recognize class | REF, ALT and record attributes | Classify each ALT and record-level gates | Preserve symbolic and unsupported forms with reasons |
| 6 Validate REF | Resolved sequence, original interval and REF | Compare exact sequence slice before transformation | Mismatch fails; missing sequence or ambiguous bases do not pass |
| 7 Project ALT | Original ordered ALT list and field definitions | Create an indexed allele view with original index and genotype map | Preserve parent record, phase and all fields; block lossy export |
| 8 Minimize | Verified literal edit | Trim shared sequence without changing the edited haplotype | Check bounds and edited sequence; reject no-op edits |
| 9 Align | Pure indel and sufficient reference context | Shift equivalent edit left using reference bases | Stop at true sequence boundary; incomplete context is unresolved |
| 10 Construct semantics | Normalized edit and sequence identity | Produce interbase interval and replacement state | Verify deleted sequence and state against reference |
| 11 Validate result | Original edit and derived edit | Compare edited local haplotypes, minimality and leftmost condition | Any failed invariant prevents success |
| 12 Identify | Valid semantic object | Serialize versioned inherent fields and derive a stable key | Compare full key on digest collision; exclude source metadata |
| 13 Compare | Valid objects and optional mapping evidence | Assess same-context equality or scoped correspondence | No implicit cross-build equality; retain unresolved comparisons |
| 14 Record history | Source, transformations, versions and result | Emit immutable provenance and separate findings | Retain original indices, reference digest and algorithm version on every outcome |
| 15 Export | Valid semantic object and target format | Render only when target can express it; verify round trip | Return explicit loss or unsupported status if target cannot represent it |

Stages 1–6, 8, 10–12 and 14 are mandatory for a successful simple-allele result. Stage 7 is mandatory for multi-ALT input. Stage 9 applies to pure indels. Stage 13 is conditional on a comparison request. Stage 15 is optional. No successful result is produced for unsupported classes or incomplete reference verification.

## Outcome contract

The result contains a state, reason codes, source locator, reference evidence and transformation history. Only NORMALIZED and NORMALIZED_WITH_WARNINGS may carry a canonical key. Warnings must describe a non-semantic limitation, such as an unprojected annotation, and cannot waive reference or equivalence gates.

| State | Meaning | Example |
| --- | --- | --- |
| NORMALIZED | All mandatory gates and invariants passed | Verified SNV |
| NORMALIZED_WITH_WARNINGS | All identity gates passed with a documented non-identity warning | Unknown annotation retained raw |
| UNSUPPORTED | Well-formed class outside the profile | Symbolic deletion |
| REFERENCE_UNAVAILABLE | Required sequence or manifest cannot be obtained | Resource not registered |
| REFERENCE_MISMATCH | Verified reference disagrees with source REF | C declared where reference contains T |
| BLOCKED | A known policy or integrity gate failed | Wrong build or corrupt resource |
| UNRESOLVED | Evidence is insufficient to establish a result | Ambiguous base or incomplete context |
| INVALID | Malformed or contradictory input | Position outside bounds or REF equals ALT |
| EQUIVALENCE_NOT_ESTABLISHED | Requested comparison lacks evidence | Multiple cross-reference mappings |
| FAILED | Internal computation or invariant failed | Edited sequence differs after transformation |

Comparison has its own outcome and does not invalidate an independently normalized local allele. Non-success outcomes have no canonical key for the failed operation. These proposed states do not change existing database statuses. A future adapter must map them explicitly without converting an unresolved result into a negative finding.

## Existing foundation

The local normalizer operates on a caller-supplied reference validation and sequence. Its source-preserving links and per-analysis provenance are useful foundations. The previous audit found unsafe direct SQL identity acceptance, incomplete non-success request hashing and a broken legacy ingestion path. This design does not repair or invoke those paths. The logical contract must be verified independently of their current behavior.

## Variant class policy

| Class | Initial support and operation | Decomposition and equivalence |
| --- | --- | --- |
| SNV | Precise single-base change after REF validation | No decomposition. Compare on the same sequence and interval. |
| MNP/MNV | Preserve as a compound replacement, UNSUPPORTED for canonical success | No automatic split. A future phased compound comparison may establish local sequence equivalence. |
| Pure insertion | Support 1–50 inserted bases with verified context, trim and left shift | No atomization. Compare edited sequence over a common interval. |
| Pure deletion | Support 1–50 deleted bases with verified context, trim and left shift | No atomization. Compare edited sequence over a common interval. |
| Complex delins | Preserve original replacement, UNSUPPORTED in the first profile | No simplification into separate events. Require a specialized contract. |
| Multiallelic | Project each original ALT with its index and apply the class policy | Preserve the joint genotype and annotations. A supported sibling can normalize. |
| Symbolic SV, CNV, breakend, spanning deletion | Preserve syntax, attributes and source context, UNSUPPORTED | No literal sequence identity is invented. Specialized interpretation is outside this model. |
| gVCF block or other non-variant record | Preserve or reject according to the source contract | No variant key. A reference block is not a negative variant observation. |
| Ambiguous or malformed | UNRESOLVED for insufficient evidence, INVALID for malformed syntax | No canonical success. Preserve source and reason. |

For literal alleles preserve CHROM, POS, REF, all ALT tokens, INFO, FORMAT and sample fields, or their equivalent source-format fields. Classify residual sequence changes using a non-mutating view of common padding. Whether padded equal-length substitutions are accepted as SNVs needs explicit compatibility review against the current parser, which classifies equal-length multi-base alleles as complex.
