# B — DRAGEN engineering principles

The [IDEAS](https://app.notion.com/p/43c3c57d09d1808798b8f144f8f52705) page was read through Notion MCP. It proposes ten TIM-58 principles and a shared reference boundary. The table distinguishes public Illumina evidence S2, S3 and S9 from GENOMIQ proposals. IDEAS labels its ideas as DRAGEN-derived, but that label alone does not establish a specific vendor implementation.

| Principle | Documented meaning and evidence | Problem | GENOMIQ use and implementation requirement | Limit or failure mode |
| --- | --- | --- | --- | --- |
| Reference selection | DRAGEN 4.3 documents supported reference hash tables and reference autodetection, S3. | P5 | Pin an explicit sequence identity and validate declared build and REF before normalization. | A recognized build label cannot prove sequence equality. GENOMIQ does not infer a build. |
| Contig names | S3 names distinct reference resources. It does not establish a general alias equivalence rule. | P5 | Resolve only explicit aliases within one registered reference manifest. | Do not remove a chr prefix blindly or equate alternate contigs. |
| Parsimony | S2/S9 describe removing unnecessary bases while retaining a VCF anchor. | P1, P2 | Minimize the internal edit and preserve a separate anchored VCF view when needed. | Minimal textual forms may hide repeat ambiguity. |
| Left alignment | S2/S9 describe shifting to the leftmost possible VCF position. | P1, P2 | Shift only equivalent edits using verified reference bases. | Missing context, boundaries and ambiguous bases can prevent proof. |
| MNP decomposition | S2/S9 describe separate contiguous SNVs in DRAGEN VCF output. | P3 | Do not adopt automatically. Preserve an MNP as a compound source assertion; require an explicit decomposition policy. | Independent SNVs may lose cis relationships and change interpretation. |
| Multiallelic output | S2 shows one record with multiple ALTs and GT/AD/likelihood fields. | P3 | Preserve original indices and field cardinalities, then create per-ALT views. | The example does not prove a lossless remapping algorithm. |
| Reference validation | S3 documents reference resources. It does not prove the full GENOMIQ REF validation contract. | P2, P5 | Compare REF to pinned sequence and retain validation evidence. | Resource selection alone cannot detect corrupted REF. |
| Complex comparison | S2 notes that some complex repeat variants cannot be represented uniquely and discusses haplotype-aware comparison. | P6 | Compare complete local edited haplotypes only when phase and context are sufficient. | Overlapping unphased calls may have multiple possible haplotypes. |

## Additional GENOMIQ mechanisms

Canonical identity, idempotent request handling, immutable provenance, versioned transformations, explicit failures and a conformance suite are proposed GENOMIQ controls. The reviewed public DRAGEN pages do not establish their internal implementations or a universal identity contract. No claim is made that DRAGEN implements these controls in the form proposed here.

GATK S8 makes splitting optional and documents a bounded reference window. bcftools S7 separates multiallelic splitting from atomization and offers choices for overlapping alleles and AD. These options demonstrate why tool configuration matters. GENOMIQ must define its own semantics for each field and must report an incomplete search window rather than silently accepting a non-leftmost result.
