# E — Canonical semantic representation

## Objects

**SequenceContext** identifies an immutable sequence by alphabet, length and a digest of a defined uppercase sequence encoding. Store accession and version when available, assembly membership, canonical contig name, explicit aliases, and resource manifest digest as provenance. A transcript or protein is a different context even when its coordinates resemble genomic coordinates. Protein edits are outside the current normalization scope.

**Location** is a zero-based half-open interval [start,end) on one SequenceContext. Boundaries range from 0 to sequence length. Insertions have start = end. Deletions have an empty replacement. The deleted sequence is the reference slice and may be retained as a validation witness.

**Allele** consists of sequence identity, Location and replacement sequence. The edit replaces the reference slice with the replacement. A substitution replaces one base with another. An insertion replaces an empty interval with bases. A deletion replaces a nonempty interval with the empty string. A complex replacement may be represented as one edit without asserting that it is normalized or supported.

**RelatedAlleles** contains an ordered list of source ALT indices and derived allele references, with a parent source record. A set of alleles does not imply a genotype. **Haplotype** contains ordered, non-overlapping edits on one sequence and explicit phase evidence. Unknown phase remains unknown. Overlapping edits require a validated composition rule or an unresolved result.

**SourceEnvelope** retains format and version, raw representation or retrievable immutable bytes, record locator, ordered alleles, sample genotype, phase, header definitions and all annotations. **Transformation** records parent, child, operation, rule version, reference evidence and loss declarations. Neither source syntax nor sample evidence contributes to allele identity.

## Canonicalization profile

Proposal GN-edit/1 applies only to precise SNVs and pure insertions or deletions within the approved size limit. Verify the source REF against the sequence, trim common suffix then prefix with empty states allowed, and shift a pure indel left while rotating its inserted or deleted sequence through identical reference context. The result is a minimal, leftmost interbase edit. Check that the input and output produce the same edited sequence. An edit with no change is not a variant.

The current suggested limit is 1–50 bp for a pure indel, matching TIM-53. A larger or complex edit is retained with an explicit unsupported outcome. N handling requires approval. The proposed conservative profile blocks success when required bases are ambiguous. A missing reference interval or search window prevents a canonical claim.

## Identity

Within GN-edit/1 the inherent tuple is profile version, immutable sequence digest, start, end and replacement sequence. The reference slice is implied by the sequence and interval. The digest algorithm and byte encoding must be specified in the sequence identifier scheme. Assembly labels, aliases, sample IDs, source IDs and validation timestamps remain provenance.

Serialize the tuple using the versioned, fixed-field encoding below, then derive a namespaced digest. Compare the full tuple when resolving a digest collision. The identifier is a key for a normalized representation on a specific sequence, not a biological-event identifier. A change to the profile may change identifiers and requires explicit correspondence rules.

### Proposed byte contract

For the DNA-only first profile, uppercase the complete verified sequence using ASCII and remove file formatting before hashing. The sequence digest is the lowercase hexadecimal SHA-256 of those ASCII bases. The resource manifest retains the original file digest separately. This encoding must be fixed before any identifier is issued.

Encode the edit as UTF-8 lines in this exact order, ending each line with LF

    GN-edit/1
    sha256:<64 lowercase hexadecimal sequence digest>
    <start as unsigned decimal, no leading zeros except 0>
    <end as unsigned decimal, no leading zeros except 0>
    <uppercase replacement sequence, possibly empty>

The local key is `genomiq:edit1:sha256:` followed by lowercase hexadecimal SHA-256 of those bytes. It is not a GA4GH computed identifier. Validate the tuple before hashing. Store or return the tuple alongside the key so equality can be checked. The same sequence in different assemblies can have the same local edit key only when the complete sequence digest agrees. Assembly membership and mapping evidence remain distinct.

An application UUID may identify a stored object independently of the semantic key. The service should resolve the key atomically and return the UUID. Request identity and provenance identity remain separate. This is a proposed ownership rule pending approval.

## Exchange

VCF uses one-based positions and nonempty padded alleles. Convert to an interbase edit only after REF validation and anchor removal. SPDI uses sequence, interbase position, deletion and insertion. Verify literal deletion or deletion length against the sequence. VRS represents a location and state with version-specific normalization and computed identifiers. S4 and S5 use repeat-aware conventions that can differ from GN-edit/1 leftmost form. An export must apply the target's pinned rules and validate the resulting edit. Do not label a local digest as a GA4GH identifier. Use the specified VRS serialization, normalization and digest only for a conformant VRS object.

For synthetic sequence ACGT, VCF 2 C>G maps to [1,2) with state G and SPDI sequence:1:C:G. A VRS SequenceLocation uses the same interval on the resolved sequence and an Allele carries the replacement state G. The literal word sequence is a placeholder for a real sequence identifier. On CAAAAG, deletion of one A can have a fully justified representation spanning the A run. Its VRS or SPDI contextual form need not equal the leftmost interval text. Compare edited sequences after applying each target convention.
