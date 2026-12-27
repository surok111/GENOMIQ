# G — Reference context and equivalence

## Context resolution

Resolve a declared assembly and contig to an immutable sequence identity using a pinned reference manifest. The manifest records assembly release, sequence accession and version when available, sequence digest, length, alphabet, aliases, resource origin and release. A sequence digest is computed over the explicitly defined normalized sequence bytes. Verify the resource against its manifest before use. A matching assembly label is insufficient proof of identical bases.

GRCh37 and GRCh38 are separate contexts. No build is inferred from coordinates, names or REF coincidence. Other assemblies require an explicitly approved manifest. Alternate loci, patches and mitochondrial sequences retain their own sequence identities. A name such as 1 may resolve to chr1 only through an explicit alias in the same manifest. A transcript accession without a version or sequence digest is insufficient for canonical success.

Reference validation checks the original interval, bounds, alphabet and exact REF. A mismatch is a failed comparison. Missing data, conflicting declarations and ambiguous bases remain unresolved or blocked. Never replace the source REF to make it match. Retain the sequence and manifest identity with the result.

## Levels of identity

| Level | Evidence required | Permitted claim |
| --- | --- | --- |
| L1 Text | Identical source text under a specified encoding and format | Same text only |
| L2 Normalized representation | Equal profile, sequence identity and normalized edit tuple | Same normalized representation |
| L3 Local sequence equivalence | Both edits validate on the same sequence and produce identical sequence over a common covering interval | Same local sequence modification |
| L4 Validated cross-context correspondence | Versioned alignment maps the relevant interval and alleles, both references validate, and edited sequences agree under the mapping | Scoped correspondence between the named contexts |
| L5 Biological identity | Additional evidence establishes the same biological event or lineage | Only the specific evidence-supported claim |

L2 implies L3 only under the verified canonicalization contract. L3 does not prove L5. A repeated sequence can support several equally valid edit placements. Equal allele text on different sequence versions proves neither L3 nor L4. L4 is not necessarily one-to-one or transitive across mapping resources.

## Cross-context comparison

1. Normalize and validate each edit independently on its own sequence.
2. Select an approved, versioned alignment resource and record its digest and orientation. Map the entire affected interval and enough flanks to establish correspondence. For insertions map both sides of the boundary.
3. Require a unique, consistent mapping. Reverse-complement sequence states when orientation reverses. Validate target REF and compare edited haplotypes in the aligned region. Handle alignment gaps explicitly.
4. Report MATCH, DIFFERENT or UNRESOLVED with reference identities, mapping version, intervals and evidence. A coordinate-only lift is a candidate mapping, never a proof. Missing flanks, multiple mappings, gaps affecting the edit and inconsistent reference alleles remain unresolved.
5. Transcript-to-genome comparison additionally requires a versioned transcript alignment, strand, exon boundaries and transcript sequence. Splice-spanning edits and transcript-dependent consequences need specialized rules. No automatic equivalence is asserted for them.

The initial normalization profile does not perform liftover. A separate comparison operation may use approved correspondence evidence. Do not rewrite the canonical local identity when a mapping resource changes.

## Examples

On sequence CAAAAG, deleting one A at different positions within the run yields CAAAG. The edits are locally sequence-equivalent and normalize to the same interbase key. A deletion on an unrelated sequence with the same coordinate has no established correspondence. A validated mapping can establish L4, while a shared mutational origin remains unproven.
