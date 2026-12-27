# I — Validation and test specification

These are proposed conformance tests, not claims of executed validation. Fixtures use synthetic sequences unless stated otherwise. Coordinates in outputs are zero-based half-open intervals. Each test must assert status, semantic edit, reference identity, source preservation and absence of a success key for non-success outcomes.

| ID | Input | Expected output and correctness condition |
| --- | --- | --- |
| T01 | Reference ACGT, VCF 1 A>G | NORMALIZED [0,1) G. First base remains in bounds. |
| T02 | ACGT, 4 T>C | NORMALIZED [3,4) C. Last base remains in bounds. |
| T03 | ACGT, 2 C>N | Proposed UNRESOLVED. No canonical key; preserve N. Approval required. |
| T04 | ANGT, 2 N>A | Proposed UNRESOLVED even though literal REF matches. No wildcard matching. |
| T05 | CAAAAG, 4 AA>A and 1 CA>C | Both NORMALIZED [1,2) empty. Each edit yields CAAAG. |
| T06 | CAAAAG, 3 A>AA and 1 C>CA | Both NORMALIZED [1,1) A. Edited sequence CAAAAAG. |
| T07 | CATATATG, 4 ATA>A and 1 CAT>C | Both NORMALIZED [1,3) empty. Edited sequence CATATG. |
| T08 | ACGT, 1 AC>C | NORMALIZED [0,1) empty. Right-anchored VCF input remains valid at the start. |
| T09 | ACGT, 1 A>TA | NORMALIZED [0,0) T. Export retains a right anchor where required. |
| T10 | ACGT, 4 T>TA | NORMALIZED [4,4) A. Insertion at the end is valid. |
| T11 | ACGT, 4 TA>T | BLOCKED for REF interval beyond sequence. Do not compare a truncated slice. |
| T12 | ACGT, 2 C>G,T | Two NORMALIZED edits [1,2) G and T with original indices 1 and 2. |
| T13 | ACGT, 2 C>G,<DEL> | G normalizes, symbolic ALT is UNSUPPORTED. Both cite the same source. |
| T14 | ACGT, 1 AC>GT | UNSUPPORTED MNP. No two independent SNVs. |
| T15 | ACGT, 1 AC>G | UNSUPPORTED delins. Preserve the joint replacement. |
| T16 | Reference C followed by 51 A bases, insert 50 A after C | NORMALIZED pure insertion at [1,1). A 51-base insertion is UNSUPPORTED. |
| T17 | ACGT, symbolic <DEL>, breakend, or * | UNSUPPORTED with original token and class. No invented literal edit. |
| T18 | ACGT, 2 C>G with SVTYPE=DEL | BLOCKED by record gate even if the ALT is syntactically an SNV. |
| T19 | Registered mitochondrial contig | BLOCKED in the current MVP profile. No nuclear identity is substituted. |
| T20 | Unknown contig or unregistered alias | UNRESOLVED. Explicit registered alias resolves to its exact sequence. |
| T21 | Same coordinates in GRCh37 and GRCh38 | Distinct contexts unless sequence identity is independently established. No implicit liftover. |
| T22 | Declared GRCh38 with only GRCh37 resource | BLOCKED. No REF-based build inference. |
| T23 | Missing reference or missing required shift context | UNRESOLVED. No partially shifted canonical key. |
| T24 | ACGT, 2 T>G | BLOCKED with REF_MISMATCH. Input remains unchanged. |
| T25 | Corrupt resource digest or length | BLOCKED before normalization. Distinguish integrity failures from REF mismatch. |
| T26 | REF=ALT, invalid position or malformed allele | INVALID. No no-op variant identity. |
| T27 | A>C,G, GT 1\|2, AD 10,4,6 | Preserve original GT, phase and AD. Views 1\|. and .\|1 only as explicitly lossy displays. |
| T28 | Three alleles, diploid PL with six entries | Preserve original PL and order. No unqualified biallelic PL or GQ. Invalid length is reported. |
| T29 | Number=A and R fields with valid and invalid lengths | Select correct indices in valid views, retain original values. Invalid lengths are not silently repaired. |
| T30 | Overlapping edits with unknown phase | UNRESOLVED haplotype comparison. Do not infer cis or trans. |
| T31 | VCF 2 C>G on ACGT to SPDI and back | SPDI sequence:1:C:G represents [1,2) G. Verify reference and edited sequence. |
| T32 | VCF to VRS precise allele | Export with pinned VRS version and its normalization. Re-import yields equivalent edit; a local hash is not a VRS ID. |
| T33 | Same local edit in two formats | L3 match only after reference resolution and edited-sequence comparison. Text may differ. |
| T34 | Cross-context unique, validated alignment | L4 MATCH only with both REF checks and consistent edited haplotypes. Preserve both local keys. |
| T35 | Ambiguous alignment, gap at edit, missing transcript version | L4 UNRESOLVED. A coordinate alone does not establish equivalence. |
| T36 | Reverse-strand correspondence | Reverse-complement states and validate both sequences. Reject inconsistent mapping. |
| T37 | Normalize twice | Same semantic tuple and key. Source and provenance remain intact. |
| T38 | Retry same request; change reference or ALT under same request | Identical replay returns original result. Changed fingerprint is rejected, including failed attempts. |
| T39 | Concurrent requests for the same key | One semantic identity, distinct source links, no duplicate key or partial success. |
| T40 | Equal edit with different source lines and evidence | Same key, separate provenance. Do not merge evidence or infer biological origin. |
| T41 | Resource or profile version changes | Recompute or explicitly link versions. Never silently reuse an incompatible key. |
| T42 | Unknown annotation cardinality or unsupported symbolic record | Preserve raw values, mark projection unavailable, never fabricate a sequence edit. |

## Test methods

Use independent expected edited sequences, not only expected coordinates from the implementation under test. Generate equivalent padded and shifted representations of short synthetic sequences and check identical canonical tuples, bounds and idempotence. Include negative controls with different haplotypes. Exercise repeat boundaries, length limits and missing reference context.

Compare supported cases with pinned versions of independent tools only after matching their policies. A disagreement requires inspection of the reference, representation and decomposition settings. VRS fully justified normalization and leftmost VCF normalization need not produce identical text.

Check provenance round trips and original field cardinalities. Compare outputs across repeated runs and different execution orders. Concurrency checks must exercise actual simultaneous operations at the identity boundary. Validate approved real reference manifests independently before production use. Synthetic conformance does not establish clinical validity.

## Fixture contract

For T01–T42, the named sequence is the complete synthetic contig unless a test explicitly supplies a partial resource. Give each sequence its own SHA-256 identity using [E](E-canonical-semantics.md). On success assert the profile, sequence digest, interval and replacement against the expected tuple. On non-success assert no new canonical key. In every case retain source bytes, ALT indices, header definitions and the original sample fields. A comparison failure does not erase a separately validated local identity.

| Test | Concrete fixture | Additional expected evidence |
| --- | --- | --- |
| T23 | Reference CAAAAG exposed only as [2,6), VCF 4 AA>A | REFERENCE_UNAVAILABLE for incomplete left search; no key |
| T25 | Manifest for ACGT with length 5, or digest of ACGA; VCF 2 C>G | BLOCKED for resource integrity, before REF validation |
| T28 | A>C,G on ACGT at 1, GT 1/2, PL 0,10,20,30,40,50 | Preserve six values in order; no derived biallelic PL |
| T29 | A>C,G, INFO AF=0.1,0.2 (A), AD=10,4,6 (R); repeat with AD=10,4 | Views select 0.1/0.2 and [10,4]/[10,6]; malformed R is reported |
| T30 | ACGT, overlapping [1,3) to T and [2,3) to A, unknown phase | Haplotype comparison UNRESOLVED; preserve both edits |
| T34 | Source ACGT, target TACGT, source [1,2) G and target [2,3) G, unique alignment source [0,4) to target [1,5) | MATCH with alignment version and both sequence keys |
| T35 | Same source, target ACGTACGT with equally valid mappings to either copy | UNRESOLVED; no shared cross-context identity |
| T36 | Source ACGT, reverse-complement target ACGT, source [0,1) G and target [3,4) C, unique reverse mapping | MATCH only with verified orientation and target REF |
| T38 | Request R1 on ACGT 2 T>G fails REF validation; reuse R1 with another validation ID | Reject changed fingerprint even though both attempts fail |
| T39 | Two simultaneous requests on CAAAAG, 4 AA>A and 1 CA>C | Same [1,2) empty replacement and key, separate source links |
| T41 | Same edit with a changed profile version; then change sequence bytes | New profile key or explicit version relation; new sequence digest changes the key |

For T34 and T36, the displayed replacement is the inserted state, and the deleted state is the corresponding reference slice. Apply the source edit to its reference and compare the mapped edited interval with the target edit. The fixtures assume the stated unique mapping is supplied as verified evidence.
