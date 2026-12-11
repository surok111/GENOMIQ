# TIM-53 — VCF input contract

| | |
| --- | --- |
| Contract | `genomiq-wes-wgs-vcf-input` |
| Version | 1.9 |
| Status | Binding specification. No parser, ingestion, annotation, or database behavior is implemented by this document. |
| Bounds | `docs/wes-wgs/TIM-51-mvp-input-matrix.md` |
| Corpus | `tests/fixtures/wes_wgs/` and `docs/wes-wgs/TIM-52-vcf-corpus.md` |

This contract is the agreement between upload, validation, preservation, and later analysis. A later stage may not invent a default for a case this document already classifies.

Binding requirements are stated as rules. Items under Deferred decisions are not binding and must not be filled in by an implementation. Known test gaps are listed in section 3.9. Storage shape belongs to TIM-54.

## Revision history

| Version | Change |
| --- | --- |
| 1.0 | First binding contract: outcomes, error catalog, missing-data states, and corpus expectations. |
| 1.1 | Small-indel length is `abs(length(ALT) - length(REF))`, evaluated per ALT allele, so the VCF anchor base is not counted as event length. Multiallelic ALT alleles are classified independently and a supported ALT is not blocked by an unsupported sibling. Diploid GT is the only genotype form used for genotype-dependent analysis; haploid, polyploid, and partially missing GT stay preserved and do not block allele normalization. gVCF rejection is `<NON_REF>` or `<*>` on any ALT, with or without GT; a generic symbolic allele with `END` stays an unsupported structural variant. A build is confirmed only by an exact `GRCh37` or `GRCh38` value, and any other build declaration in the same file makes the build ambiguous. Exact source duplicates, conflicting source records, and normalization-equivalent alleles are different events. Sites-only input has no sample genotype. An unsupported-only file remains `ACCEPTED_WITH_WARNINGS` and is not a completed negative analysis. |
| 1.2 | `ALT` `.` is a present no-alternate value, not an invalid allele and not a missing field. The spanning-deletion allele `*` is unsupported and is not the gVCF allele `<*>`. A sequence allele is a small indel only when prefix and suffix removal leaves a pure insertion or deletion of 1–50 bp; a delins stays complex. Repeated calls with the same allele and genotype but different evidence are not identical source records, and `REC_DUPLICATE` is withdrawn. |
| 1.3 | Allele class, unsupported reasons, and gVCF rejection are separate layers and can apply together. GT syntax is a complete grammar. Source provenance, full-line identity, repeated calls, and conflicts use different keys. A single-sample VCF is not treated as germline unless an external assertion says so. |
| 1.4 | A whole-field `ALT` `.` still receives record-level marks, including mitochondrial. `SVTYPE` is an exact INFO key, including flags. A breakend is a recognized bracket form; other bracket text is invalid. FORMAT checks are limited to the fields this contract names. A REF interval that runs past the contig is not a base mismatch. |
| 1.5 | Allele-level `REC_UNSUPPORTED` reasons are separate from record attributes. A whole-field `ALT` `.` keeps `REC_NO_ALTERNATE` and does not gain `REC_UNSUPPORTED` from `SVTYPE` or a mitochondrial contig. Short sample fields, empty FORMAT values, VAF tokens, and `##contig` assembly parsing are defined. |
| 1.6 | Text records use TAB, UTF-8 without a BOM, and LF or CRLF. Valid VCF genotypes, including partial phasing in 4.4 and 4.5, are not called invalid merely because diploid MVP operations do not use them. Single breakends are unsupported. Omitted trailing FORMAT values are not malformed. `##assembly` is a breakpoint-assembly locator, not a build. A URL is not a build. Mitochondrial status comes from the registered reference. `VAF` is a fraction from 0 through 1. Duplicate INFO or FORMAT keys are not read as one declaration. |
| 1.7 | Sites-only input uses `VCF_SITES_ONLY` and does not use `REC_GT_MISSING`. The germline gate applies to sites-only and single-sample files. A called invalid ALT is `REC_GT_CALLS_INVALID`. REF mismatch is one record check. A header with no parsed data record is `VCF_NO_DATA_RECORDS`. A malformed contig line blocks confirmation when another build declaration is present. |
| 1.8 | An otherwise-eligible allele is defined once. `REC_REF_MISMATCH` blocks the file only when that set is non-empty and every member belongs to a mismatched record. A duplicated `GT` key assigns no occurrence. Empty required fields stay empty and are not `.`. The text rules are the GenomIQ VCF ingestion profile. |
| 1.9 | A supplied germline assertion other than the exact strings `germline=true` and `germline=false` is `BLOCKED` with `VCF_GERMLINE_MALFORMED`. It is not absent and it is not `germline=false`. A retained `REC_COLUMNS` line beside a parsed record is `ACCEPTED_WITH_WARNINGS` when no rejection or blocking gate applies. Fixture 19 stays `REJECTED`. Every other 1.8 rule is unchanged. |

### What version 1.9 changes

Version 1.8 remains the history of this contract. The row above is that version. The normative sentences below replace only the two gaps 1.8 left open. No other 1.8 rule is withdrawn.

Version 1.8 defined three germline results. Absent was `BLOCKED` with `VCF_GERMLINE_NOT_DECLARED`. `germline=false` was `REJECTED` with `VCF_NOT_GERMLINE`. `germline=true` left the gate open. It did not classify a supplied value other than those two exact strings, and it did not choose `ACCEPTED` or `ACCEPTED_WITH_WARNINGS` when one `REC_COLUMNS` line sat beside a parsed record. Version 1.9 classifies both. Fixture 19, the file whose every complete data line is `REC_COLUMNS`, stays `REJECTED`.

## 3.1 Supported input

### Versions and file kinds

Accepted analysis input is one finished single-sample VCF whose first line is exactly one of:

- `##fileformat=VCFv4.2`
- `##fileformat=VCFv4.3`
- `##fileformat=VCFv4.4`
- `##fileformat=VCFv4.5`

Text VCF (`.vcf`) and gzip-compressed text VCF (`.vcf.gz`) are the same contract after a streaming decompress. The object that is stored is the uploaded byte string, not a rewritten VCF.

The column header contains `FORMAT` and exactly one sample column, or it ends at `INFO` (a sites-only VCF). More than one sample column rejects the file. The implementation must not choose a sample.

FASTQ, FASTA reads, BAM, CRAM, BCF, and any VCF version outside 4.2–4.5 are not analysis inputs.

### Text records

This subsection is the GenomIQ VCF ingestion profile. It separates VCF text rules from stricter GenomIQ rules and from malformed input that is retained. It is not an allele-classification rule, and it is not a complete VCF conformance validator. A file can be retained and partly parsed without being fully VCF-conformant.

VCF requires the following. This profile rejects the file when the named failure occurs, and it does not repair the bytes:

- The character encoding is UTF-8. A byte sequence that is not UTF-8 is `VCF_NOT_VCF`. The original bytes are retained. No record analysis runs.
- A leading UTF-8 byte order mark is forbidden. It is not stripped. The first line then does not match `##fileformat`, so the file is `VCF_FILEFORMAT_MISSING`.
- The only column delimiter is TAB. A space does not separate columns and is not rewritten into a TAB.
- A line separator is LF or CRLF. The separator is not part of the last column. A bare CR does not end a line.
- A missing value is the token `.`. A zero-length field is not VCF-conformant and is not a valid VCF missing value.

The profile adds these stricter rules:

- Every meta line, the column-header line, and every data line must end with LF or CRLF, including the last data line. A missing final separator does not prove that the upload was truncated.
- The header line and every data line have no trailing TAB.
- Exact build tokens, diploid-only genotype operations, and the named `VAF` and `CN` checks are GenomIQ conventions. They are labeled at the rule that uses them.

Malformed input that is retained:

- The unterminated tail is retained as original bytes and is not a parsed record. It is not repaired, and it is not given `REC_COLUMNS` merely because the separator is absent.
- A parsed data record is a complete line whose TAB-separated field count equals the header count and whose line does not end with a TAB. A line that fails that count is retained, is not a parsed record, and is `REC_COLUMNS`. Missing fields are not filled in. Retaining text is not a successful parse.
- A zero-length field inside a parsed record does not undo the parse and is not rewritten as `.`. An empty `CHROM`, `POS`, or `REF` is `REC_FIELD_TYPE` for that field. Its state is `INVALID`. Reference checking, normalization, annotation, and genotype-dependent operations do not run for that record. Section 3.2 is the field table.
- An empty ALT token is `REC_ALLELE_INVALID`. It is not `REC_NO_ALTERNATE`. A whole-field `ALT` `.` remains the no-alternate value. A comma-separated ALT list keeps every token, including an empty token. Sibling tokens are still classified.
- An empty `QUAL`, `FILTER`, `INFO`, or `ID` is preserved, is not `MISSING`, and does not by itself block other fields. Empty FORMAT subfields follow the FORMAT rules in this section.

Nothing in this profile rewrites original bytes, source fields, or line identity. `.` stays `.`. An empty field stays empty.

Contiguous contig blocks and increasing `POS` are VCF requirements. This MVP does not enforce either one. It does not reorder records, and it does not use their order as a build signal. A scan for every disallowed non-printable character, beyond invalid UTF-8, a BOM, and the line-separator rules above, is also outside this MVP boundary. Neither omission claims that the omitted check would pass.

In examples below, `→` means exactly one TAB. A space in an example is a space, not a hidden delimiter.

### Germline assertion

Neither a single-sample VCF nor a sites-only VCF is germline because of its columns. Germline status is an assertion supplied with the upload, outside the VCF body. It is not inferred from contigs, `GT`, `INFO`, sample count, the sample name, the filename, or metadata. This contract does not name a database column for that assertion. TIM-54 decides storage. The same four results apply to both accepted input shapes.

- The assertion `germline=true` is required before normalization, annotation, or genotype-dependent interpretation.
- If the assertion is absent, the outcome is `BLOCKED` with `VCF_GERMLINE_NOT_DECLARED`. The file may be parsed and preserved. It is not labeled germline, and those analysis steps do not run.
- If the assertion is `germline=false`, the outcome is `REJECTED` with `VCF_NOT_GERMLINE`. The bytes are retained. Somatic analysis is not started.
- A supplied assertion other than the exact strings `germline=true` and `germline=false` is a fourth result. It is not absent and it is not `germline=false`. The outcome is `BLOCKED` with `VCF_GERMLINE_MALFORMED`. The supplied text is retained on the finding. The file is not labeled germline and is not labeled not-germline. Normalization, annotation, and genotype-dependent interpretation do not run.
- This gate applies after the file is a single-sample or sites-only text VCF 4.2–4.5. A file-level rejection such as BCF, gVCF, or multisample stays that rejection and is not relabeled as a germline result.
- A missing germline assertion and a missing build are both recorded. The outcome stays `BLOCKED`. One closed gate does not hide the other.
- The fixture outcomes in section 3.9 assume `germline=true`. Without that assumption every fixture is `BLOCKED` or `REJECTED` as above.

### Allele classification

If the whole `ALT` field is exactly `.`, allele classification stops. The field is present and means no alternate allele was written. It is `REC_NO_ALTERNATE`. It is not split into alleles, it is not `REC_ALLELE_INVALID`, and it is not a missing `ALT` column. No supported variant and no derived normalized allele are created. It is not a clinical negative result. Genotype handling for this field is in section 3.2.

That stop covers alleles only. It does not skip file-level checks or record-level attributes.

- File-level gVCF rejection does not apply. A whole-field `.` is not `<NON_REF>` and it is not `<*>`.
- A registered mitochondrial contig still adds `REC_CONTIG_MITO` and the record attribute `mitochondrial`. Those marks do not create an allele, and they do not remove `REC_NO_ALTERNATE`. The contig name is not that test.
- One usable `SVTYPE` key adds record attributes only. It does not create an allele and does not emit `REC_UNSUPPORTED`. A duplicated `SVTYPE` key adds none.
- `REC_UNSUPPORTED` is not emitted, because no ALT allele exists.
- No derived allele is created.
- Genotype rules in section 3.2 still apply to the written `GT`.

Concrete no-alternate records:

| Record | Codes | Record attributes | Allele result |
| --- | --- | --- | --- |
| `ALT=.` and `SVTYPE=DUP` | `REC_NO_ALTERNATE` | `structural_variant`, `cnv` | No `REC_UNSUPPORTED`. No derived allele. |
| `ALT=.` and `SVTYPE=STR` | `REC_NO_ALTERNATE` | `structural_variant`, `repeat_expansion` | No `REC_UNSUPPORTED`. No derived allele. |
| `ALT=.` on a mitochondrial contig | `REC_NO_ALTERNATE`, `REC_CONTIG_MITO` | `mitochondrial` | No `REC_UNSUPPORTED`. No derived allele. |
| `ALT=.` on a mitochondrial contig and `SVTYPE=DUP` | `REC_NO_ALTERNATE`, `REC_CONTIG_MITO` | `mitochondrial`, `structural_variant`, `cnv` | No `REC_UNSUPPORTED`. No derived allele. |

Otherwise `ALT` is split on commas. Each allele is classified on its own against the shared `REF`. The original `ALT` string is never replaced. An unsupported allele does not change the class of a supported allele in the same record. A `.` token inside a comma-separated list is not the no-alternate field; that token is `REC_ALLELE_INVALID`, and the other tokens are still classified.

The spanning-deletion allele is the single character `*`. The gVCF allele is `<*>`. Those two strings are different. `*` is not a gVCF marker.

Classification has four layers. A later layer does not erase an earlier one. There is no first-match rule that drops a second valid reason.

1. File-level rejection. If any ALT allele is exactly `<NON_REF>` or exactly `<*>`, the file is `REJECTED` with `VCF_GVCF_UNSUPPORTED`. Those two strings are gVCF markers. The allele `*` is not one of them. File rejection stops analysis. It is not an unsupported-but-continue classification.
2. Primary allele class. Each allele has exactly one.
3. Allele-level unsupported reasons. They are attached only to an existing ALT allele. They do not replace the primary class.
4. Record attributes. They belong to the source record whether or not an ALT allele exists. They are not allele classes. A registered mitochondrial contig adds `REC_CONTIG_MITO` and the record attribute `mitochondrial`. One usable `SVTYPE` key adds the record attributes defined under INFO and `SVTYPE`.

A sequence allele matches `^[ACGTN]+$` after ASCII case-folding. `A` and `a` are the same base for classification and for the reference-base comparison. The original spelling is preserved. Case-folding is not written back over the source allele. This is VCF base matching, not a build inference.

A symbolic allele is `<` + ID + `>`. The ID is non-empty, case-sensitive, and contains no whitespace, comma, or angle bracket. `<>`, `<DEL >`, and `<DEL,INS>` are not symbolic alleles. `<DUP:TANDEM>` and `<CNV:TR>` are symbolic alleles. The ID is not looked up in a header in order to invent a meaning. An ID that this contract does not list below stays `symbolic` only.

Primary class, exactly one. The rows are tested in order and the first matching row is the primary class. That stop applies only to the primary class. It does not drop a reason from the next layer.

| Condition | Primary class |
| --- | --- |
| Allele text is exactly `*` | `spanning_deletion` |
| Symbolic allele, and not `<NON_REF>` or `<*>` | `symbolic` |
| Allele is a recognizable breakend, defined below | `breakend` |
| Allele contains `[` or `]` and is not a recognizable breakend | `invalid` (`REC_ALLELE_INVALID`) |
| Allele is not a sequence allele | `invalid` (`REC_ALLELE_INVALID`) |
| `REF` equals that ALT allele | `invalid` (`REC_ALLELE_INVALID`). Not a reference genotype. |
| Both lengths are 1 and the bases differ | `snv` |
| Lengths are equal and greater than 1 | `complex` |
| Residual comparison leaves one residual empty and the other 1–50 bases | `small_indel` |
| That comparison leaves one residual empty and the other longer than 50 bases | `long_indel` |
| That comparison leaves both residuals non-empty | `complex` |

`REC_ALLELE_INVALID` and `REC_UNSUPPORTED` name different situations. They are not both emitted for the same allele.

- `REC_ALLELE_INVALID` is the primary class `invalid`: the token is not a sequence allele, not `*`, not a symbolic allele, and not a recognizable breakend, or the sequence allele is equal to `REF`. No allele reason is attached. The token is not described as an unsupported biological type.
- `REC_UNSUPPORTED` is emitted for an existing allele whose primary class is `spanning_deletion`, `symbolic`, `breakend`, `complex`, or `long_indel`. It is also emitted for an existing allele whose primary class is `snv` or `small_indel` when a blocking record attribute applies. Its reason list contains allele-level reasons only and may be empty in that second case. The blocking record attribute is named beside the code and is not rewritten as the allele class.
- A blocking record attribute does not change the primary class and does not turn an invalid token into an unsupported allele.
- When the whole `ALT` field is `.`, there is no allele. `REC_NO_ALTERNATE` is emitted. `REC_UNSUPPORTED` is not emitted. `REC_ALLELE_INVALID` is not emitted.

Allele class is only one input to operation eligibility. Section 3.5 is the authoritative rule for parsing, reference validation, normalization, annotation, and genotype-dependent operations, and it defines the term otherwise-eligible allele once. A class of `snv` or `small_indel` can belong to that set only when it also has no allele-level unsupported reason, no blocking record attribute, and an in-contig base. Blocking record attributes are `mitochondrial` and any attribute that comes from one usable `SVTYPE` key. A blocking record attribute does not change the primary class.

Allele-level reasons, all that apply to that allele:

| Condition on the allele | Allele reason |
| --- | --- |
| Primary class is `spanning_deletion` | `spanning_deletion` |
| Primary class is `symbolic` | `symbolic` |
| Primary class is `breakend` or `complex` | `complex` |
| Primary class is `long_indel` | `long_indel` |
| The first-level symbolic type is `DEL`, `INS`, `INV`, `DUP`, or `CNV`, or the primary class is `breakend` | `structural_variant` |
| The first-level symbolic type is `DUP` or `CNV` | `cnv` |
| Symbolic ID is `STR` or `STR` plus digits, or the ID is exactly `CNV:TR` | `repeat_expansion` |

Record attributes, all that apply to the source record:

| Condition on the record | Record attribute |
| --- | --- |
| An exact `SVTYPE` key is present | `structural_variant` |
| An exact `SVTYPE` value is `DUP` or `CNV` | `cnv` |
| An exact `SVTYPE` value is `STR` | `repeat_expansion` |
| Contig is mitochondrial | `mitochondrial`, and code `REC_CONTIG_MITO` |

The symbolic ID is the text inside the angle brackets. The first-level type is the ID when it contains no colon, and the text before the first colon when it does. `<DUP:TANDEM>` has first-level type `DUP`. `<CNV:TR>` has first-level type `CNV` and also matches the exact tandem-repeat ID. `<del>` does not match `DEL`. `<STR12>` matches `STR` plus digits. An unknown ID such as `<FOO>`, with no usable `SVTYPE`, adds `symbolic` and no other reason. The ID is not an inferred `SVTYPE` value. A known ID adds its reason even when `SVTYPE` is absent. A subtype does not invent a copy number.

Worked cases:

| Case | Primary class | Allele reasons | Record attributes |
| --- | --- | --- | --- |
| `<DEL>` and `SVTYPE=DEL` | `symbolic` | `symbolic`, `structural_variant` from ID `DEL` | `structural_variant` from `SVTYPE` |
| `<DUP>` and `SVTYPE=DUP` | `symbolic` | `symbolic`, `structural_variant`, `cnv` from ID `DUP` | `structural_variant`, `cnv` from `SVTYPE` |
| `<CNV>` and `SVTYPE=CNV` | `symbolic` | `symbolic`, `structural_variant`, `cnv` from ID `CNV` | `structural_variant`, `cnv` from `SVTYPE` |
| `<STR>` and `SVTYPE=STR` | `symbolic` | `symbolic`, `repeat_expansion` from ID `STR` | `structural_variant`, `repeat_expansion` from `SVTYPE` |
| Sequence ALT and `SVTYPE` present | The sequence class | `complex` or `long_indel` only when that is the sequence class | `structural_variant`, plus `cnv` for exact `DUP` or `CNV`, plus `repeat_expansion` for exact `STR` |
| `<DUP:TANDEM>` and no `SVTYPE` | `symbolic` | `symbolic`, `structural_variant`, `cnv` | None |
| `<CNV:TR>` and no `SVTYPE` | `symbolic` | `symbolic`, `structural_variant`, `cnv`, `repeat_expansion` | None |
| `<FOO>` and no `SVTYPE` | `symbolic` | `symbolic` | None |
| `<>` or `<DEL >` | `invalid` | None. `REC_ALLELE_INVALID`. Not `REC_UNSUPPORTED`. | None unless the record adds one |
| `*` | `spanning_deletion` | `spanning_deletion` | `structural_variant` only when one usable `SVTYPE` key is present |
| `<*>` or `<NON_REF>` | gVCF marker | None. The file is `REJECTED`. | Not used |
| `G]chr2:100]` | `breakend` | `complex`, `structural_variant` | None unless `SVTYPE` or the contig adds one |
| `G.` or `.A` | `breakend` | `complex`, `structural_variant` | None unless `SVTYPE` or the contig adds one |
| `G[chr2:100` | `invalid` | None. `REC_ALLELE_INVALID`. Not `REC_UNSUPPORTED`. | None unless the record adds one |
| `ALT=.` and `SVTYPE=DUP` | No allele | No `REC_UNSUPPORTED` | `structural_variant`, `cnv` |
| `ALT=.` and `SVTYPE=STR` | No allele | No `REC_UNSUPPORTED` | `structural_variant`, `repeat_expansion` |
| `ALT=.` on a registered mitochondrial contig | No allele | No `REC_UNSUPPORTED` | `mitochondrial`, plus `REC_CONTIG_MITO` |
| `ALT=.` on a registered mitochondrial contig and `SVTYPE=DUP` | No allele | No `REC_UNSUPPORTED` | `mitochondrial`, `structural_variant`, `cnv` |

A sequence allele with an exact `SVTYPE` key keeps its sequence class, is not normalized, and still has `REC_UNSUPPORTED` because the record attribute blocks it. The four `ALT=.` rows keep `REC_NO_ALTERNATE` and create no derived allele. `CN` in `FORMAT` does not add `cnv`. It stays uninterpreted text. A bracket that does not match the breakend forms below is not given `complex` or `structural_variant`.

### Recognizable breakend

A breakend is recognized only to be marked unsupported. Recognition does not pair mates, does not read `MATEID` or `PARID` as a relationship, and does not interpret the mate position. No mate record is created.

Paired breakend, exactly one of these four forms:

- `<bases>[<contig>:<pos>[`
- `<bases>]<contig>:<pos>]`
- `]<contig>:<pos>]<bases>`
- `[<contig>:<pos>[<bases>`

Single breakend, exactly one of these two forms:

- `<bases>.`
- `.<bases>`

`<bases>` in a paired form is empty or one or more of `A`, `C`, `G`, `T`, and `N`, matched case-insensitively. In a single-breakend form it is one or more of those bases. The whole ALT field `.` is not a single breakend. `<contig>` is one or more characters other than `:`, `[`, `]`, `,`, and whitespace. `<pos>` is a positive integer with no sign and no leading zero. The two brackets of a paired form are the same character. Bracket matching is case-sensitive. The mate position is not checked against a contig.

`G]chr2:100]` and `]chr2:100]AGT` are paired breakends. `G.` and `.A` are single breakends. `G[chr2:100`, `G[chr2:01[`, and `G|chr2:100|` are not breakends. They fall through to `REC_ALLELE_INVALID` when they are not some earlier primary class.

### Pure insertion, pure deletion, and delins

This comparison is used only when the sequence allele has not already matched the SNV row or the equal-length row. A one-base substitution stays an SNV. An equal-length replacement longer than one base stays `complex` and is not given an indel length. The comparison does not left-align, does not change `POS`, and does not write a normalized `REF` or `ALT`. That derived representation belongs to TIM-58. The original record stays unchanged.

Start from the original `REF` and this ALT allele. Remove the shared prefix while both strings still start with the same base. Then remove the shared suffix while both remaining strings still end with the same base. Stop as soon as either remaining string is empty. Call what remains the residual `REF` and the residual ALT.

- Residual `REF` empty and residual ALT not empty: pure insertion. Its length is the residual ALT length.
- Residual ALT empty and residual `REF` not empty: pure deletion. Its length is the residual `REF` length.
- Both residuals non-empty: complex replacement or delins, whether or not those residuals have the same length. It is preserved as unsupported. It is not a small indel.
- For a pure insertion or deletion, the residual length equals `abs(length(ALT) - length(REF))`. That equality is not a test for purity. A net difference of 1–50 does not make an allele a small indel when both residuals are non-empty.

`REF=G` and `ALT=GAC` is a pure insertion of `AC`, length 2. The shared `G` is a prefix, not inserted sequence. `REF=GAC` and `ALT=G` is a pure deletion of `AC`, length 2. `REF=AC` and `ALT=GTG` has net length difference 1 and both residuals non-empty, so it is a complex allele, not a one-base insertion.

A pure insertion or deletion of 1–50 residual bases is the only small indel this MVP supports. A pure event longer than 50 is `long_indel`. The 50 bp boundary is unchanged. This rule does not add complex-allele analysis.

A registered mitochondrial contig keeps `REC_CONTIG_MITO` and the record attribute `mitochondrial` together with every allele reason. Those marks are not dropped because an allele reason also applies. They are also kept when the whole `ALT` field is `.` and there is no allele. They are not allele reasons and they do not emit `REC_UNSUPPORTED` by themselves. The name `chrM` does not by itself make a contig mitochondrial. Section 3.8 defines the registered test.

### Sample and genotype scope

Allele normalization does not require a sample or a `GT`.

Genotype-dependent analysis requires one sample column and a supported diploid `GT`, defined in section 3.2. A sites-only file has no sample genotype. Section 3.7 states which operations that forbids. Sex and ploidy are not inferred from the chromosome name or from the shape of `GT`.

### Genome build

A build token is recognized only when it is exactly `GRCh37` or exactly `GRCh38`. No alias is added. A URL, a file path, and the standard `##assembly` line do not name a build.

Build-declaration sites are only:

- The unstructured line `##reference=`, and only when its value is a build token or an unrecognized non-locator token. An exact `GRCh37` or `GRCh38` on this line is a GenomIQ convention. In VCF, `##reference` is a locator for the reference sequence, not an assembly name. This contract accepts the exact token on that line and labels it as the convention.
- The `assembly` attribute of a structured `##contig` line. This is the VCF place for an assembly name.

The unstructured line `##assembly=` is the VCF breakpoint-assembly locator. It is never a build-declaration site. `##assembly=https://example.test/bnd.fa` and `##assembly=GRCh38` do not confirm a build and do not conflict with one.

A locator is a value that contains `://`, `/`, or `\`. A locator is not a build token and not an unrecognized build declaration. `##reference=file:///refs/GRCh38.fa` does not confirm GRCh38 and does not make a contig `assembly=GRCh38` ambiguous.

Extraction for the supported metadata subset:

- `##reference=` uses the trimmed text after the first `=`. A line with that key and no `=` is not a declaration. An empty value is not a declaration.
- A supported structured line is exactly `##` + key + `=<` + body + `>`, and the body contains neither an unquoted `<` nor an unquoted `>`. The body is split on commas that are outside double quotes. Inside quotes, `\"` is a quote and `\\` is a backslash. A comma inside quotes does not start a new attribute. Each segment must contain exactly one unquoted `=`. The attribute key is the trimmed text before that `=`. A quoted value loses one surrounding quote pair after escapes are read. An unquoted value is the trimmed remainder.
- Every exact attribute key `assembly` is one declaration. Two `assembly` keys are two declarations. A missing key contributes none. An empty value on a build-declaration site is an unrecognized declaration. A locator-shaped value contributes none.
- A `##contig` line that is not structured contributes no build token. No build is read out of its raw text. It does not by itself reject the file. If the file also has any recognized or unrecognized build declaration, the malformed line makes the build `VCF_BUILD_AMBIGUOUS` and the file is `BLOCKED`. A recognized token is not used. If the malformed line is the only contig evidence and the file has no build declaration, the result remains `VCF_BUILD_MISSING`, not a confirmed build. Full well-formedness of meta lines that are not build-declaration sites is outside this MVP boundary. Within the subset above, quotes are honored so that a description cannot invent an extra `assembly` attribute.

Confirmation:

- Every build declaration is read.
- The build is confirmed only when at least one declaration is recognized and every declaration is the same recognized value.
- A file with no build declaration is not confirmed. A file whose only assembly evidence is `##assembly` or a reference locator is `VCF_BUILD_MISSING`.
- A non-locator value other than exact `GRCh37` or `GRCh38`, including `hg19`, `hs37d5`, `hg38`, and `GRCh38.p14`, is unrecognized. It does not confirm a build.
- One recognized declaration plus any unrecognized declaration is ambiguous. The recognized value is not used.
- `GRCh37` and `GRCh38` in the same file are ambiguous.
- Contig names, contig lengths, header URLs, and `REF` bases never confirm a build. A correct guess is still forbidden.

### Reference sequence

The registered reference sequence is checked only after the build is confirmed, and it is a separate gate. The VCF does not need to embed the FASTA.

The registered sequence must be labeled with the same build as the confirmed VCF build. A GRCh37 sequence cannot validate a GRCh38 file, and the reverse is also forbidden. That mismatch is not repaired by liftover.

Until a matching sequence is registered, a structurally valid file may be preserved and normalization and annotation stay blocked. Mitochondrial identity is also unavailable until that sequence is registered. It is not guessed from `chrM`, `MT`, `M`, or `chrMT`.

### Fields

| Field | Required to parse | Type | Missing token | Optionality |
| --- | --- | --- | --- | --- |
| `CHROM` | Yes | String, original spelling retained | None. Empty is invalid. | Required on every data record. |
| `POS` | Yes | VCF integer | None | Required. In-contig bases are 1 through N. `0` and `N+1` are telomeric when N is known. |
| `ID` | Column must exist | List of strings | `.` | Optional. Empty is not the missing token. |
| `REF` | Yes | Sequence of `A/C/G/T/N`, case-insensitive | None | Required. Original case is preserved. |
| `ALT` | Yes | Comma-separated alleles, or exactly `.` | The column cannot be omitted. The value `.` is present and means no alternate allele. | Required column. `.` is `REC_NO_ALTERNATE`, not a missing field, not a supported variant, and not a clinical negative. |
| `QUAL` | Column must exist | Preserved text. Not type-checked. | `.` | Optional. Missing is not 0. |
| `FILTER` | Column must exist | List of tokens | `.` | Optional. Missing is not `PASS`. `PASS` is only a caller filter token. |
| `INFO` | Column must exist | Preserved text. Keys are scanned only as defined below. | `.` | Optional. Preserved verbatim. |
| `FORMAT` | No | Colon-separated keys | Column absent | Optional. Required only when a sample column exists. |
| Sample column | No | Values aligned with `FORMAT` | Column absent | Optional. One column is the MVP maximum. Absent means sites-only. |
| `GT` | No | String, Number=1 | `.`, `./.`, `.\|.`, or no `GT` key | Optional. See section 3.2. |
| `DP` | No | One integer in 0 through 2147483647, or missing | `.` or key absent | Optional. Negative depth is rejected. The value is not interpreted. |
| `AD` | No | Integers in 0 through 2147483647, or missing | `.` or key absent | Optional. Count is checked. A negative item is rejected. |
| `GQ` | No | One integer in 0 through 2147483647, or missing | `.` or key absent | Optional. Type-checked. Not interpreted. |
| `VAF` | No | Float tokens in the closed range 0 through 1, or missing | `.` or key absent | Optional. Count is checked. Values are not interpreted. |
| `PL` | No | Integers in 0 through 2147483647, or missing | `.` or key absent | Optional. Token type is checked. `Number=G` is not checked. |
| `PS` | No | One integer in 0 through 2147483647, or missing | `.` or key absent | Optional. A phased `GT` does not create a `PS`. |
| `CN` | No | Integer in 4.2–4.4; Float in 4.5. Missing token as shown. | `.` or key absent | Optional. A present `CN` does not make a CNV supported. |

### INFO and `SVTYPE`

The original `INFO` text is stored unchanged. The scan below does not rewrite it, and it does not decode escapes. A key is recognized only as an exact segment key. Text inside another value is not a key. `END=100;NOTE=SVTYPE=DEL` does not contain an `SVTYPE` key. The `NOTE` value is not inspected.

- `INFO` `.` is missing. It has no keys.
- Any other value is split on `;`. An empty segment is not a key. The original text is still kept.
- A segment with no `=` is a flag. Its key is the whole segment.
- A segment with `=` is a key-value entry. The key is the text before the first `=`. The value is the remainder, and it may be empty.
- Keys and values are case-sensitive. Spaces are not removed. `SVTYPE` does not match `svtype`, `SVTYPE2`, or `SVTYPE `.

A key that occurs once can be used. A key that occurs more than once is not a usable declaration. VCF does not permit duplicate INFO keys. The original text is still preserved. Neither occurrence is chosen, and the values are not unioned into one attribute. `REC_FIELD_TYPE` is emitted for `INFO`. Other keys that occur once are still read. `SVTYPE=DEL;SVTYPE=DUP` and `SVTYPE=DEL;SVTYPE=DEL` therefore add no record attribute from `SVTYPE`.

The exact key `SVTYPE` is usable when it occurs once. The flag `SVTYPE`, the empty value `SVTYPE=`, and `SVTYPE=DEL` are all present. `SVTYPEDEL` is not.

A usable `SVTYPE` key adds the record attribute `structural_variant` once. The value adds a further record attribute only when it is exactly one of these:

| Exact value | Additional record attribute |
| --- | --- |
| `DUP` | `cnv` |
| `CNV` | `cnv` |
| `STR` | `repeat_expansion` |

`del`, `FOO`, `DUP,DEL`, a flag, and an empty value add no further record attribute. No type is inferred from them. Other INFO keys, including `END`, are not type-checked. An exact `END` key is still not gVCF evidence. Duplicate keys are the `REC_FIELD_TYPE` case above, not a second biological type. `REC_FIELD_TYPE` on `INFO` blocks interpretation of each unusable key and does not by itself block normalization of an otherwise eligible allele. The original INFO text stays in place. `CN` is never read from INFO or FORMAT as evidence of a CNV.

A symbolic allele ID and an `SVTYPE` value stay independent. `<DUP>` adds `cnv` from the ID even when `SVTYPE` is absent. `SVTYPE=DUP` adds `cnv` even when the ALT allele is a sequence. Neither direction is inferred from the other.

### FORMAT and sample values

This contract does not validate every VCF INFO or FORMAT field. The checks below are the whole boundary.

`QUAL`, `FILTER`, and `ID` are preserved. `.` is missing for `QUAL` and `FILTER`. Their other text is not type-checked. An empty `QUAL`, `FILTER`, `INFO`, or `ID` is not rewritten as `.` and is not the missing state.

`FORMAT` keys are split on `:`. The sample value is split on `:`. The original sample text is kept. No absent subfield is invented.

- An empty FORMAT key is `REC_FIELD_TYPE` for that position. Keys that occur once are still read.
- A FORMAT key that occurs more than once is not assigned a value. `REC_FIELD_TYPE` is emitted for `FORMAT`. No occurrence is selected, including the first and the last. The duplicate is not collapsed. A key that occurs once keeps the subfield aligned with its position. A duplicated `DP` does not make a unique `GT` unusable.
- The key `GT` is usable only when it occurs exactly once. `FORMAT` `GT:GT` with sample `0/1:1/1`, `FORMAT` `GT:DP:GT` with sample `0/1:10:1/1`, and `FORMAT` `DP:GT:GT` with sample `10:0/1:1/1` assign no GT value. The same is true when one of those GT subfields is empty or `.`. Neither subfield is parsed. The condition does not emit `REC_GT_MISSING` and does not emit a genotype-syntax code. The genotype state is `INVALID`. Genotype-dependent operations are `NOT_ASSESSED`. Allele normalization and allele-level annotation may continue when section 3.5 allows them. In the third example `DP` occurs once, so `DP` is still read. The original `FORMAT` text and the original sample text stay recoverable.
- When `GT` occurs exactly once it must be the first FORMAT key. Any other position is `REC_FIELD_TYPE` for `FORMAT`. That single `GT` subfield is still parsed by section 3.2. Genotype-dependent operations stay blocked because the FORMAT record does not conform. Allele normalization may continue. This position rule is not applied by picking one copy of a duplicated `GT` key.
- Fewer sample values than keys is legal when the absent keys are a trailing suffix and `GT`, if present, has its own subfield. Those omitted keys stay absent. They are not written as `.`. This is not `REC_FIELD_TYPE`. `FORMAT` `GT:DP` and sample `.` is an explicit missing `GT` plus an omitted trailing `DP`: `REC_GT_MISSING` only.
- A trailing colon, or an empty item between colons, is an empty subfield. It is present. It is not an omitted trailing field and it is not `.`.
- More sample values than keys: the extra values are not assigned. `REC_FIELD_TYPE` records the extra values. Assigned unique keys are still checked.
- A failure on one key does not clear another key and does not invent a value.

A FORMAT key whose exact ID is not declared by a header `##FORMAT` line produces `REC_FORMAT_UNDECLARED`. The value is still checked when a check is defined for that key. Header matching is case-sensitive. Duplicate `##FORMAT` IDs are not merged; a second structured line with the same ID does not create a second meaning.

A VCF integer token is `0` or a non-zero digit followed by digits, with an optional leading `-` and no leading zero. Its value must be in the closed range `-2147483640` through `2147483647`. The eight values from `-2147483648` through `-2147483641` are not VCF integers. A sign on zero, a leading `+`, a leading zero, a decimal, and a comma are not integer tokens. No token is rewritten or rounded.

When a listed value is present and is not `.`:

- `GT` uses the grammar in section 3.2. Its own failure uses a genotype code, not `REC_FIELD_TYPE`.
- `DP` and `GQ` must be one integer token in the closed range 0 through 2147483647. A negative token is `REC_FIELD_TYPE` for that field. The number is not interpreted.
- `PS` must be one integer token in the closed range 0 through 2147483647. A negative phase-set id is `REC_FIELD_TYPE`. A phased or partially phased `GT` does not create a `PS`.
- `AD` must be comma-separated integer tokens in that same non-negative range, with no empty item. The count is 1 when the whole `ALT` field is `.`. Otherwise the count is `1 + number of ALT alleles`, counting unsupported and invalid alleles. A wrong count or a negative item is `REC_FIELD_TYPE` for `AD` only. The integers are not read as depths, and allele class does not change.
- `PL`, when present and not `.`, must be comma-separated integer tokens in that same non-negative range, with no empty item. A bad token is `REC_FIELD_TYPE` for `PL` only. The count is not checked against VCF `Number=G`. This MVP does not validate that genotype-count formula.
- `CN` handling below is a GenomIQ convention. It is not a claim that every VCF version defines the same `CN` type, and a header `Type` does not relax it or give the value a clinical meaning. In file versions 4.2, 4.3, and 4.4 the value must be one integer token in the closed range 0 through 2147483647. A fractional token is `REC_FIELD_TYPE` on those versions. In file version 4.5 the value must match the VCF float lexicon below, must not be `NaN` or infinity, and its exact decimal value must be greater than or equal to 0. `3.5` and `0.9666` are accepted on 4.5 and are not rounded. A negative value is `REC_FIELD_TYPE` on every version. The original text is preserved. `CN` does not add `cnv`, and it does not make copy-number analysis part of this MVP.
- `VAF` lexical and range checks are a GenomIQ convention. They are not a universal VCF requirement, and a header `Type` or `Number` does not replace them. The value is not interpreted clinically. `VAF` must be comma-separated float tokens, with no empty item. Each token matches `^[-+]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:[eE][-+]?[0-9]+)?$` and its exact decimal value is in the closed range 0 through 1. `NaN`, `Inf`, `Infinity`, a trailing dot, and any value outside that range fail. The count is one per ALT allele. Whole-field `ALT` `.` has no ALT allele, so a present non-missing `VAF` is `REC_FIELD_TYPE`. The original token is preserved. It is not replaced by a calculated fraction.

| VAF token | Result |
| --- | --- |
| `0.5` | Accepted. Exact value 0.5. |
| `.5` | Accepted. Exact value 0.5. |
| `1e-3` | Accepted. Exact value 0.001. |
| `0` and `1` | Accepted. The ends of the closed range. |
| `-0.5` | Rejected. The lexicon matches and the value is below 0. `REC_FIELD_TYPE` for `VAF`. |
| `1.5` | Rejected. The value is above 1. `REC_FIELD_TYPE` for `VAF`. |
| `1.` | Rejected. The lexicon does not match. `REC_FIELD_TYPE` for `VAF`. |
| `NaN` | Rejected. `REC_FIELD_TYPE` for `VAF`. |
| `Inf` | Rejected. `REC_FIELD_TYPE` for `VAF`. |

The integer token `-0` remains invalid for every integer field. A float whose exact value is 0, including `-0.0`, is inside the `VAF` range and inside the 4.5 `CN` range.

For `GT`, `DP`, `GQ`, `PS`, `CN`, `AD`, `VAF`, and `PL`:

- A subfield that is assigned and whose text is `.` is missing. It is not `REC_FIELD_TYPE`. For the one usable `GT` key it is `REC_GT_MISSING`. A duplicated key is not assigned, so a `.` or an empty copy of that key is not selected and is not given this missing-value result.
- A subfield with no characters is present and empty. It is not `.` and it is not invented. `GT` is `REC_GT_INVALID`. Each other listed field is `REC_FIELD_TYPE` for that field.
- A key with no subfield because it was an omitted trailing key stays absent. It is not written as `.`, and the shorter sample is not `REC_FIELD_TYPE`.

Any other FORMAT key is preserved and is not type-checked. An undeclared key still produces `REC_FORMAT_UNDECLARED`.

`CN` never adds `cnv`. `AD` and `PL` are not evidence of a copy-number variant or of a genotype beyond the `GT` rules.

## 3.2 Validation rules

File outcome follows the single rule in section 3.5. A file-level rejection stops analysis of every record. A file-level block preserves parsed records and runs none of the analysis operations. A record-level or allele-level code stops only the operation named with that code. Other records continue. gVCF and multisample are file-level rejections even though the evidence is on a record. `VCF_SITES_ONLY` is a file-level warning, not a rejection and not a block.

### File-level

1. The first line, after its line separator is removed and with no BOM accepted, is exactly `##fileformat=VCFv4.2`, `4.3`, `4.4`, or `4.5`. A first line that starts with `##fileformat=VCF` and names another version is `VCF_VERSION_UNSUPPORTED`. A BOM or any other first line is `VCF_FILEFORMAT_MISSING`. Invalid UTF-8 is `VCF_NOT_VCF`.
2. Meta lines after that start with `##` and sit before the column header.
3. The column header starts with `#CHROM` and contains, in order, `POS`, `ID`, `REF`, `ALT`, `QUAL`, `FILTER`, `INFO`. A failure is `VCF_HEADER_COLUMNS`.
4. If `FORMAT` is present, exactly one sample name follows it. Two or more is `VCF_MULTISAMPLE`. `FORMAT` with no sample name is `VCF_HEADER_COLUMNS`. No `FORMAT` and no sample column is sites-only. That shape emits the file warning `VCF_SITES_ONLY`. It does not emit `REC_GT_MISSING`, and it does not create a genotype.
5. Build declarations follow section 3.1. Missing, unrecognized, and ambiguous results use `VCF_BUILD_MISSING`, `VCF_BUILD_NOT_CONFIRMED`, or `VCF_BUILD_AMBIGUOUS`.
6. Any gVCF allele in section 3.3 is `VCF_GVCF_UNSUPPORTED`.
7. The payload is text VCF, or gzip of text VCF. BCF is `VCF_BCF_UNSUPPORTED`. Pedigree, FASTQ, BAM, and CRAM are file-level rejections.
8. After the file is a single-sample or sites-only text VCF 4.2–4.5, the external germline assertion is applied to either shape. Absent is `VCF_GERMLINE_NOT_DECLARED` and `BLOCKED`. `germline=false` is `VCF_NOT_GERMLINE` and `REJECTED`. `germline=true` leaves this gate open. A supplied value other than the exact strings `germline=true` and `germline=false` is `VCF_GERMLINE_MALFORMED` and `BLOCKED`. It is not absent and it is not `germline=false`. A file-level rejection in the steps above is not relabeled by this step.

### Record-level

1. A complete data line whose TAB count differs from the header, or that ends with a TAB, is `REC_COLUMNS`. The original line is retained. It is not a parsed record, and missing fields are not filled in. A valid header with no data line, and a file whose only data text is an unterminated tail, are `VCF_NO_DATA_RECORDS`. They are not `REC_COLUMNS`. Fixture 19 has a complete data line that does not parse, so it remains `REJECTED` with `REC_COLUMNS`. One unparsed line does not reject a file that also has a parsed record. When the file also has at least one parsed record, and no file-level rejection or blocking gate applies, the file is `ACCEPTED_WITH_WARNINGS`. The retained line is the reason that file is not `ACCEPTED`. The finding remains `REC_COLUMNS`. An unterminated tail beside a parsed record is retained, is not parsed, and does not reject the file.
2. A non-integer `POS` is `REC_FIELD_TYPE`. When the registered reference gives the contig length `N`, `POS` below 0 or above `N+1` is `REC_POS_OUT_OF_RANGE`. `POS` `0` and `POS` `N+1` are the VCF telomeric positions. They are not `REC_POS_OUT_OF_RANGE`, they have no reference base, and they produce no derived allele. Genotype-dependent operations do not run. A telomeric site is not a nuclear reference genotype. The header `length` attribute is not used as `N`. An unknown contig does not also receive a position code.
3. `REF` that is not one or more of `A`, `C`, `G`, `T`, and `N`, in either case, is `REC_FIELD_TYPE` on `REF`. An empty `REF` is that case. The interval and base checks are not run for that record. The empty-field table below gives the same result for an empty `CHROM` or an empty `POS`.
4. When the reference is registered, the contig is known, `POS` is an in-contig base from 1 through `N`, and `REF` passed the check above, the interval is `POS` through `POS + length(REF) - 1`, using the original `REF` length. If that end is past the contig, the code is `REC_REF_INTERVAL_OUT_OF_RANGE`. The overhang is not compared, and this is not `REC_REF_MISMATCH` or `REC_POS_OUT_OF_RANGE`. The record is not normalized. Other records continue. This code does not by itself make the file `BLOCKED`.
5. `REF` is one sequence shared by every ALT allele of that source record. The comparison runs once when the record is parsed, the reference gate is open, `CHROM` and `REF` are non-empty, the contig is known, `POS` is an in-contig base from 1 through `N`, `REF` passed the base check, and the interval lies on the contig. ALT class does not turn the comparison on or off. The comparison does not run for whole-field `ALT` `.`, for an empty `CHROM`, `POS`, or `REF`, or when the interval is past the contig. The original spelling is preserved. The original contig spelling is used when that name exists. Another name is the same contig only when the registered sequence lists both names. A difference emits one `REC_REF_MISMATCH` for the record and blocks normalization and annotation of every allele derived from that record. ALT alleles do not have separate REF sequences. Other records continue. The file is `BLOCKED` for this code only when the otherwise-eligible set in section 3.5 is non-empty and every allele in that set belongs to a mismatched record. An empty set does not satisfy that condition. Unsupported-only, invalid-only, and no-alternate files are not `BLOCKED` by this code. The mismatch does not retarget the file to the other build and does not authorize liftover.
6. Each ALT allele is classified by section 3.1. A whole-field `ALT` `.` is `REC_NO_ALTERNATE` and is not an allele class. A zero-length ALT token, including a completely empty `ALT` field and an empty item in a comma-separated list, is `REC_ALLELE_INVALID`, not `REC_NO_ALTERNATE`, and is not rewritten as `.`. Record attributes in section 3.1 still apply. `REC_ALLELE_INVALID` and `REC_UNSUPPORTED` do not share an allele.

Empty required fields on a parsed record. The original line is retained in every row. No row invents a value or writes `.` over an empty field.

| Field | Code | Reference check | Normalize | Annotate | Genotype operations | State |
| --- | --- | --- | --- | --- | --- | --- |
| Empty `CHROM` | `REC_FIELD_TYPE` | No | No | No | No | `INVALID` |
| Empty `POS` | `REC_FIELD_TYPE`. Not `REC_POS_OUT_OF_RANGE`. | No | No | No | No | `INVALID` |
| Empty `REF` | `REC_FIELD_TYPE` | No | No | No | No | `INVALID` |
| Empty `ALT` field | `REC_ALLELE_INVALID` for that one empty token. Not `REC_NO_ALTERNATE`. | No variant comparison | No | No | No. Not a reference genotype. A `GT` index of 1 calls that token and is `REC_GT_CALLS_INVALID`. | Allele `INVALID` |
| Empty token inside an ALT list, such as `G,` | `REC_ALLELE_INVALID` for the empty token. Other tokens are classified. | For an otherwise-eligible sibling | That sibling only | That sibling only | Yes only when the called genotype is the MVP diploid form and does not call the empty token. | Empty token `INVALID` |
| Whole-field `ALT` `.` | `REC_NO_ALTERNATE` | Not a variant comparison | No derived allele | No | Only a non-mitochondrial, in-contig MVP `0/0` or `0\|0` is a site-level reference genotype. | Not `INVALID` and not `MISSING` |
7. `GT` is interpreted by the genotype rules below.
8. Identical-source, repeated-call, and conflict keys are the source-record keys in section 3.6. They are not normalized-allele keys.
9. An unrecognized contig is `REC_CONTIG_UNKNOWN`. `REC_CONTIG_MITO` applies only when the registered reference marks that contig as mitochondrial, including when the whole `ALT` field is `.`. `chrM`, `MT`, `M`, and `chrMT` are not treated as the same contig unless the registration lists those names together.
10. FORMAT and sample values follow the boundary in section 3.1. One bad field does not invent values for the others.

`QUAL`, `FILTER`, `INFO`, and `ID` may be missing as values. Their absence does not fail the record.

### Genotype syntax and support

A `GT` value is parsed with this grammar only when the key `GT` occurs exactly once and a subfield is aligned with it. A duplicated `GT` key does not enter this grammar, and neither of its subfields is read. The original text is kept either way.

An allele token is `.` or an unsigned decimal index. The index is `0`, or a non-zero digit followed by zero or more digits. A leading zero, a sign, and an empty token are not indexes. `00` and `-1` are invalid tokens.

A genotype is an optional leading `/` or `|`, then one allele token, then zero or more pairs of a separator and an allele token. Ploidy is the number of allele tokens. A leading separator does not add an allele and is not written in when it was omitted. Sex and ploidy are not inferred from the chromosome name.

In file versions 4.2 and 4.3 every separator, including a leading one, must be the same character. A mixture, and any leading separator, is `REC_GT_INVALID` on those versions. In file versions 4.4 and 4.5 a mixture is syntactically valid. Each separator qualifies only the allele it precedes. This contract does not infer a phase relationship across `/`, does not build a phase set from a partial genotype, and does not create `PS`.

`/` means that allele is unphased. `|` means that allele is phased only as written. The original separators are preserved. A missing `PS` stays `MISSING`.

An index is in range when it is `0` or it is between 1 and the number of ALT alleles, inclusive. `0` means `REF`. Index `k` for `k >= 1` means ALT allele `k`. When the whole `ALT` field is `.`, the ALT count is 0, so any index of 1 or more is out of range.

In the table below, “Blocked” means the genotype operation does not run and its state is `NOT_ASSESSED`.

| Example | Syntax | Code | Genotype-dependent MVP analysis |
| --- | --- | --- | --- |
| `0/1` | Valid diploid | None by itself | Supported when both indexes are in range and every called ALT index is a supported allele. |
| `1\|0` | Valid phased diploid | None by itself | Same rule as `0/1`. The phase separator is kept. |
| `./.` | Valid, fully missing | `REC_GT_MISSING` | Blocked. State `MISSING`. |
| `.\|.` | Valid, fully missing | `REC_GT_MISSING` | Blocked. State `MISSING`. Not the same original text as `./.`. |
| `.` | Valid, fully missing | `REC_GT_MISSING` | Blocked. A lone `.` does not establish haploid ploidy. |
| `0/.` | Valid, partially missing | `REC_GT_MISSING` | Blocked. Not hemizygous. Distinct from fully missing. |
| `0//1` | Invalid. Empty token. | `REC_GT_INVALID` | Blocked. |
| `0\|1/2` in 4.2 or 4.3 | Mixed separators are not valid in these versions. | `REC_GT_INVALID` | Blocked. |
| `0\|1/2` in 4.4 or 4.5 | Valid partial phasing. Ploidy 3. | `REC_GT_PLOIDY_UNSUPPORTED` | Blocked. Original text kept. No phase set is created. |
| `\|0/1/2` in 4.4 or 4.5 | Valid. Leading phase indicator, ploidy 3. | `REC_GT_PLOIDY_UNSUPPORTED` | Blocked. The leading indicator is not given a mate. |
| `/0/1` in 4.4 or 4.5 | Valid diploid text with a leading indicator. | `REC_GT_PHASE_UNSUPPORTED` | Blocked. Not rewritten as `0/1`. |
| `0/` | Invalid. Empty token. | `REC_GT_INVALID` | Blocked. |
| `/1` | Invalid. Empty token. | `REC_GT_INVALID` | Blocked. |
| `-1/0` | Invalid token. | `REC_GT_INVALID` | Blocked. |
| `00/1` | Invalid token. Leading zero. | `REC_GT_INVALID` | Blocked. |
| `0/3` when one ALT allele exists | Tokens are well formed and the index is out of range | `REC_GT_INVALID` | Blocked. |
| `0` or `1` when the index is in range | Valid haploid | `REC_GT_PLOIDY_UNSUPPORTED` | Blocked. Syntactically valid. Not used for genotype-dependent analysis. |
| `0/1/1` or `0\|1\|1` when every index is in range | Valid polyploid | `REC_GT_PLOIDY_UNSUPPORTED` | Blocked. Syntactically valid. Not used for genotype-dependent analysis. |

The codes are chosen in this order, and only one genotype code is emitted:

1. The text fails the grammar for that file version, or any numeric index is out of range: `REC_GT_INVALID`. A `.` token is not this failure.
2. Any token is `.`: `REC_GT_MISSING`. This includes ploidy other than 2. A lone `.` is not `REC_GT_PLOIDY_UNSUPPORTED`. Fully missing and partially missing stay different states.
3. Every token is an in-range index and the ploidy is not 2: `REC_GT_PLOIDY_UNSUPPORTED`. Partial phasing does not change this code.
4. Ploidy is 2 and a leading separator is present: `REC_GT_PHASE_UNSUPPORTED`.
5. The genotype is the MVP diploid form and any called ALT index has primary class `invalid`: `REC_GT_CALLS_INVALID`. The index is in range because the token exists. The allele remains `REC_ALLELE_INVALID` and is not reclassified as unsupported. This code wins over `REC_GT_CALLS_UNSUPPORTED` when the same genotype also calls an unsupported allele. Both alleles keep their own codes.
6. The genotype is the MVP diploid form and calls an unsupported ALT index: `REC_GT_CALLS_UNSUPPORTED`.
7. Otherwise the diploid genotype is eligible for genotype-dependent analysis.

The MVP diploid form is ploidy 2, no leading separator, one separator, no `.` token, every index in range, and every called ALT index supported. `GT` must also be the first FORMAT key when `FORMAT` is present. The record must not be mitochondrial or telomeric. On any other in-contig record, `0/0` and `0|0` are an explicit reference genotype at that site only. They are not a negative result for any gene, and they are not inferred from a missing genotype. On a mitochondrial or telomeric record they are not a reference genotype.

Haploid and polyploid values are preserved. They are not rewritten as diploid. Chromosome `X`, `Y`, or `M` does not select a ploidy. A haploid `GT` does not establish sex.

Allele normalization and allele-level annotation may proceed when `GT` is missing, partially missing, haploid, polyploid, partially phased, `REC_GT_PHASE_UNSUPPORTED`, `REC_GT_INVALID`, or duplicated, provided the ALT allele is otherwise eligible as defined in section 3.5, the shared `REF` comparison succeeds, and the file-level gates are open. Genotype filtering, zygosity, inheritance, and sample-level prioritization stay blocked for that record. A mitochondrial record and a telomeric position block those genotype operations even when the written `GT` is `0/0` or `0|0`.

When a diploid `GT` calls an unsupported ALT index, that genotype cannot be interpreted. Genotype-dependent operations for the record are blocked. A supported ALT allele that is not required for that blocked genotype may still be normalized. Example: `ALT=G,<DEL>` and `GT=0/1` normalizes allele 1 and does not interpret `<DEL>` as part of the genotype. Allele 2 carries `symbolic` and `structural_variant`. `ALT=G,<DEL>` and `GT=1/2` normalizes allele 1, preserves allele 2 with both reasons, and blocks genotype-dependent operations because index 2 is unsupported. The code is `REC_GT_CALLS_UNSUPPORTED`.

A called invalid ALT is a third case. `REF=A`, `ALT=<>`, `GT=0/1` has one existing ALT token, so index 1 is not out of range and is not `REC_GT_INVALID`. The token is `REC_ALLELE_INVALID`, not `REC_UNSUPPORTED`. The genotype code is `REC_GT_CALLS_INVALID`. The original GT and ALT are preserved. Genotype-dependent operations are blocked. No derived allele is created from `<>`. In `ALT=G,<>` with `GT=0/1`, allele 1 may be normalized and allele 2 stays invalid. With `GT=1/2`, allele 1 may still be normalized and the genotype code is `REC_GT_CALLS_INVALID` because index 2 is invalid.

The same rule applies when the unsupported allele is `*`. `ALT=G,*` and `GT=0/1` normalizes the SNV. `ALT=G,*` and `GT=1/2` or `GT=0/2` blocks genotype-dependent operations because the called index is `*`. Allele-level processing of `G` continues when the other gates are open. Calling `*` does not reject the file.

When the whole `ALT` field is `.`, there is no ALT index 1. No normalized allele is created.

On a non-mitochondrial contig, `GT` `0/0` or `0|0` is syntactically valid. The original text is kept. It may be reported as a reference genotype at that site only. It is not a clinical negative, and it does not establish sex or ploidy. Any genotype index of 1 or more is `REC_GT_INVALID`. Missing and partially missing `GT` stay `REC_GT_MISSING`.

On a mitochondrial contig the same `GT` `0/0` is still syntactically valid, and the original text is kept. It may be shown as the written genotype. It is not a reference genotype, not a nuclear reference result, and not a clinical negative. No genotype-dependent operation is allowed. `REC_CONTIG_MITO` and the record attribute `mitochondrial` still apply, together with `REC_NO_ALTERNATE`. Sex and ploidy are not inferred.

### FORMAT and sample cardinality

These sample shapes stay distinct. The original sample text is kept in every row.

| Sample shape | Example | Result |
| --- | --- | --- |
| Explicit missing `GT` | `FORMAT` `GT:DP`, sample `.` | `REC_GT_MISSING`. State `MISSING`. `DP` is an omitted trailing field and stays absent. Not `REC_FIELD_TYPE`. |
| Omitted trailing field | `FORMAT` `GT:DP:GQ`, sample `0/1` | `GT` is read. `DP` and `GQ` stay absent. Not `REC_FIELD_TYPE`. Allele normalization may continue. |
| Empty subfield | `FORMAT` `GT:DP`, sample `:10` | `REC_GT_INVALID`. The empty subfield is not `.`. `DP` is `10` and is still read. |
| Empty subfield after a value | `FORMAT` `GT:DP`, sample `0/1:` | `GT` is read. `DP` is empty, so `REC_FIELD_TYPE` for `DP`. This is not an omitted trailing field. |
| Missing `GT` key | `FORMAT` `DP`, sample `10` | `REC_GT_MISSING`. This does not by itself raise `REC_FIELD_TYPE`. |
| `GT` not first | `FORMAT` `DP:GT`, sample `10:0/1` | `REC_FIELD_TYPE` for `FORMAT`. The `GT` text is still parsed. Genotype-dependent operations are blocked. |
| Duplicate FORMAT key | `FORMAT` `GT:DP:DP`, sample `0/1:10:20` | `REC_FIELD_TYPE` for `FORMAT`. `GT` occurs once and is read. `DP` is not assigned either value. |
| Duplicated `GT` | `FORMAT` `GT:GT`, sample `0/1:1/1` | No GT value is usable. Neither `0/1` nor `1/1` is selected. `REC_FIELD_TYPE`. Not `REC_GT_MISSING`. Genotype state `INVALID`. Genotype operations `NOT_ASSESSED`. An eligible allele may still be normalized. Original text kept. |
| Duplicated `GT` with another key | `FORMAT` `GT:DP:GT`, sample `0/1:10:1/1` | No GT value is usable. `DP` occurs once and is read as `10`. `REC_FIELD_TYPE`. Genotype state `INVALID`. |
| Duplicated `GT` not first | `FORMAT` `DP:GT:GT`, sample `10:0/1:1/1` | No GT value is usable. The position rule does not select `0/1` or `1/1`. `DP` is read. `REC_FIELD_TYPE`. Genotype state `INVALID`. |
| Duplicated `GT` with an empty or missing copy | `FORMAT` `GT:GT`, sample `0/1:.` or `0/1:` | Still no usable GT. The empty copy is not `REC_GT_INVALID` and the `.` copy is not `REC_GT_MISSING`, because neither copy is selected. Genotype state `INVALID`. Original text kept. |
| Extra sample value | `FORMAT` `GT:DP`, sample `0/1:10:99` | `REC_FIELD_TYPE`. `99` is not assigned. `GT` and `DP` are still read. |

Genotype-dependent operations are blocked when the genotype code or the `GT` position says so. Allele normalization may continue when the allele is eligible and the file gates are open. None of these rows invents a subfield.

`1/2` maps index 1 to the first ALT allele and index 2 to the second. Annotations and filters that are allele-specific use that same index. They are not attached to the whole original `ALT` string and they are not attached to a different allele.

### Multiallelic records

One source record remains one source record. Decomposition is a derived view.

| ALT | GT | Result |
| --- | --- | --- |
| `REF=A`, `ALT=G,T` | `1/2` | Both alleles are SNVs. Both may be normalized. The genotype calls both. Neither allele replaces `ALT`. |
| `REF=A`, `ALT=AG,AC` | `1/2` | Each insertion has event length 1. Both may be normalized. A sibling whose event length is above 50 stays unsupported. |
| `REF=A`, `ALT=G,AG` | `0/1` | Allele 1 is an SNV and allele 2 is an insertion of length 1. `GT` `0/1` calls only the SNV. The insertion is still preserved. |
| `REF=A`, `ALT=G,<DEL>` | `0/1` | Allele 1 may be normalized. Allele 2 is `REC_UNSUPPORTED` with `symbolic` and `structural_variant`. The original `ALT` remains `G,<DEL>`. |
| `REF=A`, `ALT=<>` | `0/1` | Index 1 exists. `REC_ALLELE_INVALID` and `REC_GT_CALLS_INVALID`. Not `REC_UNSUPPORTED` and not an out-of-range index. |
| `REF=A`, `ALT=G,<>` | `0/1` | Allele 1 may be normalized. Allele 2 is `REC_ALLELE_INVALID`. Genotype operations yes. |
| `REF=A`, `ALT=G,<>` | `1/2` | Allele 1 may be normalized. `REC_GT_CALLS_INVALID`. Genotype operations no. |
| `REF=A`, `ALT=G,*` | `0/1` | `*` is the spanning-deletion allele, not `<*>`. Allele 1 may be normalized. Allele 2 is `REC_UNSUPPORTED` with reason `spanning_deletion`. The file is not a gVCF. |
| `REF=A`, `ALT=G,*` | `1/2` | Allele 1 may be normalized. `REC_GT_CALLS_UNSUPPORTED`. Genotype-dependent operations are blocked. |
| `REF=AC`, `ALT=GTG` | `0/1` | Both residuals are non-empty. `REC_UNSUPPORTED` `complex`. Not a one-base insertion. The source alleles stay `AC` and `GTG`. |
| `REF=A`, `ALT=.` | `0/0` | This row is the whole-field form, so it is not split. `REC_NO_ALTERNATE`. No derived allele. On a non-mitochondrial contig, site-level `0/0` only. On a mitochondrial contig it is not a reference genotype. |
| `REF=A`, `ALT=G,T` | absent, `.`, or `./.` | Both alleles may be normalized. `REC_GT_MISSING`. No zygosity is created. |

Derived alleles cite the upload digest, the 1-based source line, and the 1-based ALT index. That citation is the trace from a normalized allele back to the source record. TIM-54 decides how those citations are stored. This contract requires that the source line still be recoverable unchanged.

`REC_ALLELE_DECOMPOSED` is informational. It is emitted only when a parsed record has two or more ALT alleles and at least one derived allele is produced from that record. It is not emitted for a single allele, for whole-field `ALT` `.`, or when every allele is unsupported or invalid. It does not change the outcome by itself.

## 3.3 Unsupported input

Unsupported records and unsupported ALT alleles are stored and returned in the validation result. They are not dropped, rewritten as SNVs, or reported as “no variant”.

### gVCF

A record is a gVCF block when any ALT allele is exactly `<NON_REF>` or exactly `<*>`. `END` and `GT` are not required. A missing `GT` does not hide the block. The allele `*` is not `<NON_REF>` and it is not `<*>`. A record whose ALT contains `*` and does not contain those two gVCF alleles is not a gVCF block.

If any record is a gVCF block, the file is `REJECTED` with `VCF_GVCF_UNSUPPORTED`. Ordinary variant records in that file do not continue. The original bytes are retained. `GT` `0/0` on a gVCF block is not a negative clinical result.

A symbolic structural allele with an exact `INFO` key `END`, including `<DEL>`, `<DUP>`, `<INS>`, and `<CNV>`, is not a gVCF block. It is `REC_UNSUPPORTED` and does not reject the file. `END` alone is not gVCF evidence.

### Full-file rejection

These inputs do not enter partial analysis. The original bytes are still retained with a rejected status.

| Input | Code |
| --- | --- |
| BCF, including `.bcf` and a gzip member whose payload is BCF | `VCF_BCF_UNSUPPORTED` |
| gVCF, as defined above | `VCF_GVCF_UNSUPPORTED` |
| Two or more sample columns | `VCF_MULTISAMPLE` |
| External assertion `germline=false` | `VCF_NOT_GERMLINE` |
| Pedigree (`.ped` or a pedigree payload) | `VCF_PEDIGREE_UNSUPPORTED` |
| FASTQ, FASTA reads, BAM, CRAM | `VCF_NOT_VCF` |
| Missing or unsupported `##fileformat` | `VCF_FILEFORMAT_MISSING` or `VCF_VERSION_UNSUPPORTED` |
| Column header missing the fixed columns | `VCF_HEADER_COLUMNS` |

### Preserve and mark unsupported

These alleles can sit inside a single-sample VCF that is not rejected. Supported alleles in that file, including a supported allele on the same record, continue when the germline, build, and reference gates are open.

The allele reasons and the record attributes in section 3.1 are two lists. A name can appear in both when both conditions are true. A record attribute is not an allele class.

| Allele reason | When it is added to that allele |
| --- | --- |
| `spanning_deletion` | Allele text is exactly `*`. This is not `<*>`. |
| `symbolic` | Primary class is `symbolic`. |
| `structural_variant` | First-level symbolic type is `DEL`, `INS`, `INV`, `DUP`, or `CNV`, or the primary class is `breakend`, including a single breakend. |
| `cnv` | First-level symbolic type is `DUP` or `CNV`. `<DUP:TANDEM>` and `<CNV:TR>` qualify. `CN` does not add this reason. |
| `repeat_expansion` | Symbolic ID is `STR` or `STR` plus digits, or exactly `CNV:TR`. |
| `complex` | Primary class is `complex` or `breakend`. |
| `long_indel` | Primary class is `long_indel`. |

| Record attribute | When it is added to the record |
| --- | --- |
| `structural_variant` | One usable `SVTYPE` key is present. A duplicated key does not add it. |
| `cnv` | That key's value is exactly `DUP` or `CNV`. |
| `repeat_expansion` | That key's value is exactly `STR`. |
| `mitochondrial` | The registered reference marks the contig as mitochondrial, including whole-field `ALT` `.`. Also `REC_CONTIG_MITO`. |

`CN` on an unsupported record is kept as original text. It is not interpreted.

### Mixed files and unsupported-only files

Supported alleles continue through normalization and annotation when the file is not a file-level rejection and the germline, build, and reference gates are open.

A syntactically valid file whose data records contain no supported SNV or small indel is `ACCEPTED_WITH_WARNINGS`. Acceptance means the file was readable and preserved. It does not mean analysis of supported variants completed successfully, and it does not mean the sample is negative. The supported-candidate set is empty. Every unsupported record remains in the validation result. The result must not say “no variants”, “negative”, or “normal”.

## 3.4 Missing-data semantics

These states are distinct. A missing field must not be stored so that a later reader treats it as a reference genotype.

| State | Meaning |
| --- | --- |
| `MISSING` | The field is absent, or its subfield is the missing token `.`. The file did not supply a value. An empty checked FORMAT subfield is not this state. Partially missing `GT` (`0/.`) is `MISSING` for the genotype. `ALT` `.` is not this state: the ALT field is present. |
| `UNKNOWN` | More than one preserved source record disagrees, so no single value is chosen. |
| `NOT_ASSESSED` | An operation did not run because a prerequisite is missing or out of scope. |
| `UNSUPPORTED` | The allele or record was recognized and is outside MVP analysis. It remains available. |
| `INVALID` | The field or record breaks this contract. No value is invented to repair it. A duplicated `GT` key is this state. It is not `MISSING`. |

Forbidden readings, for every state above:

- Reference genotype, including `0/0`.
- Normal genotype.
- Absence of a variant.
- Benign classification.
- Negative clinical evidence.

The only reference genotype is an explicit MVP diploid `0/0` or `0|0` on a non-mitochondrial, in-contig record, read from one usable `GT` key. That statement applies to that site only. A mitochondrial `0/0` is not a reference genotype. A missing `GT`, an invalid `GT`, and a duplicated `GT` key are not rewritten as `0/0`.

| State | What may still happen | What must not happen |
| --- | --- | --- |
| `MISSING` `GT` on a sample column, including partial `GT` | Preserve the site. Normalize and annotate an eligible allele when section 3.5 allows it. | Zygosity, inheritance, genotype filters, sample-level prioritization, and any patient genotype. Sites-only input is not this row. |
| `MISSING` `QUAL`, `FILTER`, `INFO`, `ID`, `DP`, `AD`, `GQ`, `VAF`, `PL`, `PS`, or `CN` | Continue operations that do not need that field. | Treat the field as 0, `PASS`, reference, or “not a finding”. |
| `UNKNOWN` | Preserve every conflicting source record. | Normalize that locus or pick a winning allele or genotype. |
| `NOT_ASSESSED` | Report that the operation did not run, with the reason. | Fill the report with a negative or normal result. |
| `UNSUPPORTED` | Preserve the allele and show it in the validation result. | Normalize, annotate, filter, or list it as a supported candidate. |
| `INVALID` | Preserve the original line and the error. Continue other valid records unless the error is file-level. | Synthesize `REF`, `ALT`, or `GT`. |

`ALT` `.` is a written “no alternate allele”, not `MISSING` and not `REC_ALLELE_INVALID`. The site is preserved with `REC_NO_ALTERNATE`. It creates no supported variant and no derived allele. It is not a negative clinical result. Record attributes still apply and do not emit `REC_UNSUPPORTED`. A registered mitochondrial contig keeps `REC_CONTIG_MITO` and `mitochondrial`. On that contig, a syntactically valid `GT` `0/0` may be shown as the written genotype and must not be called a reference genotype or a nuclear result. No genotype-dependent operation runs for that record. A file that also contains supported alleles follows the normal outcome rules. A file whose records include no supported SNV or small indel, including a file of only `ALT` `.` records, is `ACCEPTED_WITH_WARNINGS` with an empty supported-candidate set. An explicit diploid `0/0` or `0|0` on a non-mitochondrial record may be reported as a site-level reference genotype only. A `GT` that indexes an alternate allele is `REC_GT_INVALID`, and genotype-dependent operations for that record are blocked.

## 3.5 Validation outcomes

`REJECTED` means the input is not an MVP analysis file. `BLOCKED` means the file is a structurally valid single-sample or sites-only VCF and a named gate forbids normalization and annotation. A blocked file is not described as rejected. A rejected file is not described as a valid VCF waiting for a build.

An allele is otherwise eligible when normalization would be allowed if the shared `REF` comparison succeeded. All of the following hold: the primary class is `snv` or `small_indel`; there is no allele-level unsupported reason; the source record has no blocking record attribute; `CHROM` is non-empty and the contig is known; `POS` is an in-contig base from 1 through `N`; `REF` is non-empty, passed the base check, and its interval ends on the contig; the allele is not `REC_ALLELE_INVALID`. Whole-field `ALT` `.` creates no allele. Unsupported alleles, invalid alleles, and no-alternate records contribute none. This is the only definition of that term. The `REF` comparison is not part of the test.

Outcome resolution has one order:

1. Any file-level rejection wins. The file is `REJECTED`. Blocking and record results are retained with the bytes and are not analyzed.
2. Otherwise any blocking gate wins. The file is `BLOCKED`. Every closed gate is recorded. Record and allele codes do not promote the file to `REJECTED`. `REC_REF_MISMATCH` is a blocking gate only when the otherwise-eligible set is non-empty and every allele in it belongs to a mismatched source record. An empty set is not a closed gate.
3. Otherwise the file is `ACCEPTED` only when at least one allele is normalized, no warning and no invalid record or field remains, and every normalized record has the MVP diploid `GT`. Sites-only input fails this test because `VCF_SITES_ONLY` is a warning. A `REC_COLUMNS` line is not a parsed source record. When the file also has at least one parsed record, and no file-level rejection or blocking gate applies, the file is `ACCEPTED_WITH_WARNINGS`. The retained line is the reason step 3 fails. The finding remains `REC_COLUMNS`. It is not `ACCEPTED` and it is not `REJECTED`.
4. Every other non-rejected, non-blocked file is `ACCEPTED_WITH_WARNINGS`. A file whose otherwise-eligible set is empty stays in this outcome unless another rejection or blocking gate applies. That empty set is not a negative result. `REC_NO_ALTERNATE`, `REC_IDENTICAL_SOURCE`, `REC_ALLELE_DECOMPOSED`, and `REC_NORMALIZED_EQUIVALENT` do not by themselves select it. A recorded `REC_REF_MISMATCH` on a record that contains no otherwise-eligible allele does not select `BLOCKED`.

Severity is not the file outcome. An error at record, allele, or field scope can sit beside successful processing of an unrelated record. The operation table below is authoritative for what each condition permits.

| | `ACCEPTED` | `ACCEPTED_WITH_WARNINGS` | `REJECTED` | `BLOCKED` |
| --- | --- | --- | --- | --- |
| Trigger | VCF 4.2–4.5, single-sample, external `germline=true`, one confirmed build, matching reference registered, at least one normalized allele, no warnings and no invalid records, and every such record has the MVP diploid `GT`. A retained `REC_COLUMNS` line fails this column. | The rejection and blocking gates are open, and any warning, invalid record, invalid field, sites-only input, empty otherwise-eligible set, or retained `REC_COLUMNS` line beside a parsed record remains. Info codes alone do not select this column. | BCF, pedigree, FASTQ/BAM/CRAM, invalid UTF-8, BOM, bad or missing version, gVCF, multisample, missing `#CHROM`, `VCF_NO_DATA_RECORDS`, every complete data line failing `REC_COLUMNS`, or external `germline=false` on either accepted input shape | Single-sample or sites-only VCF 4.2–4.5, and the germline assertion is absent or is a supplied value other than `germline=true` and `germline=false`; the build is missing, unrecognized, ambiguous, or paired with a malformed contig line; the matching reference is not registered; the registered sequence is for the other build; or the otherwise-eligible set is non-empty and every allele in it belongs to a `REC_REF_MISMATCH` record. An empty set is not this column. |
| Original file retained | Yes | Yes | Yes, status rejected | Yes |
| Supported alleles processed | Yes | Yes, except alleles in an `UNKNOWN` locus and alleles that failed the REF check | No | Parsed and preserved. Not analyzed. |
| Normalization | Yes | Yes, for supported alleles outside an `UNKNOWN` locus whose REF matched | No | No |
| Annotation | Yes, allele-level | Yes, for the same alleles that may be normalized. This contract does not implement annotation. | No | No |
| Genotype-dependent operations | Yes | Only for an in-contig, non-mitochondrial record with the MVP diploid `GT` | No | No |
| Filtering and reporting | Allele-level and genotype-level reports are allowed | Allele-level results are allowed for normalized alleles. Genotype results are allowed only where the genotype is supported. Unsupported and invalid records appear in the validation section. An empty supported-candidate set is not a negative result. | No analysis report. A rejection result is allowed. | No analysis report. The result states `BLOCKED` and the gate. It must not say that no variants were found. |

### Operation eligibility

This table is authoritative. A later sentence that names an operation defers to this table.

| Situation | Parsed | Reference check | Normalize | Annotate | Genotype operations |
| --- | --- | --- | --- | --- | --- |
| File `REJECTED` | No analysis | No | No | No | No |
| File `BLOCKED` | Preserved | No | No | No | No |
| Sites-only, gates open | Yes | Yes | Eligible alleles | The same alleles | `NOT_ASSESSED`. Genotype data is absent by input design. |
| Sample column, `GT` key absent, `.`, `./.`, or `.\|.` | Yes | Yes | Eligible alleles | The same alleles | `NOT_ASSESSED`. `REC_GT_MISSING`. |
| Partially missing `GT`, such as `0/.` | Yes | Yes | Eligible alleles | The same alleles | Blocked. `REC_GT_MISSING`. |
| Malformed `GT` or an out-of-range index | Yes | Yes | Eligible alleles | The same alleles | Blocked. `REC_GT_INVALID`. |
| Haploid or polyploid `GT` | Yes | Yes | Eligible alleles | The same alleles | Blocked. `REC_GT_PLOIDY_UNSUPPORTED`. |
| Diploid `GT` with a leading phase indicator | Yes | Yes | Eligible alleles | The same alleles | Blocked. `REC_GT_PHASE_UNSUPPORTED`. |
| Unsupported ALT | Yes | The shared `REF` comparison may be recorded for the record. It does not make this allele eligible. | No | No | Blocked only when the genotype calls it. |
| Invalid ALT | Yes | The shared `REF` comparison may be recorded for the record. It does not make this allele eligible. | No | No | Blocked when the genotype calls it. `REC_GT_CALLS_INVALID`. |
| Supported ALT beside an uncalled unsupported or invalid sibling | Yes | Yes for the supported ALT | That ALT | That ALT | Yes when the called genotype is the MVP diploid form. |
| Called unsupported sibling | Yes | Yes for an uncalled eligible sibling | That sibling only | That sibling only | No. `REC_GT_CALLS_UNSUPPORTED`. |
| Usable record attribute `structural_variant`, `cnv`, `repeat_expansion`, or `mitochondrial` | Yes | No nuclear path | No | No | No |
| Unknown contig | Yes | No | No | No | No |
| `REC_REF_MISMATCH` | Yes. One shared `REF`. | Fail for the record | No allele from that record | No allele from that record | No for that record. Other records continue. The file is `BLOCKED` only when the otherwise-eligible set is non-empty and every member is in a mismatched record. |
| Empty otherwise-eligible set | Records kept | Only where section 3.2 runs the comparison | No | No | Follows each record. The empty set creates no candidate and no negative result, and it does not make the file `BLOCKED`. |
| Duplicated `GT` key | Yes | Yes for an otherwise-eligible allele | Those alleles | Those alleles | `NOT_ASSESSED`. Genotype state `INVALID`. No GT subfield is selected. |
| Empty `CHROM`, `POS`, or `REF` | Yes | No | No | No | No. Field state `INVALID`. |
| Empty ALT token | Yes | Not for that token | No for that token | No for that token | No when that token is called. Not rewritten as `.`. |
| `REC_REF_INTERVAL_OUT_OF_RANGE` | Yes | No base comparison | No | No | No |
| `REC_POS_OUT_OF_RANGE` | Yes | No | No | No | No |
| Telomeric `POS` `0` or `N+1` | Yes | No reference base | No | No | No. Not a reference genotype. |
| Conflict group | Lines kept | No for the group | No for the group | No for the group | No for the group. Other loci continue. |
| Repeated call | Every line kept | Yes | Eligible alleles. Evidence is not merged. | Those alleles | Follows each line’s own `GT`. |
| Identical source lines | Every line kept | Yes | One derived allele may cite every identical line. | Yes | Follows the shared `GT`. |
| Normalization-equivalent lines | Separate sources | Yes | Both may normalize. They are not merged. | Per source | Each line follows its own `GT`. |
| Whole-field `ALT` `.` | Yes | Not a variant comparison | No derived allele | No | Only a non-mitochondrial, in-contig MVP `0/0` or `0\|0` is a site-level reference genotype. |

Silent liftover is forbidden in every outcome. A REF mismatch never selects the other build. `REC_POS_OUT_OF_RANGE` and `REC_REF_INTERVAL_OUT_OF_RANGE` do not use the REF-mismatch file block. That block requires a non-empty otherwise-eligible set. A file whose records fail only in those ways, or whose otherwise-eligible set is empty, stays `ACCEPTED_WITH_WARNINGS` when the file gates are open. Its normalized set is empty, and that is not a negative result.

Normalization, when permitted, writes a derived allele. It does not change the preserved record. Left-alignment is a derived operation and belongs to TIM-58. The source `POS`, `REF`, and `ALT` stay as uploaded. Purity and event length are decided by the residual comparison in section 3.1 before any left-alignment. A delins is not given a small-indel length. `ALT` `.` and the allele `*` do not produce a derived allele.

## 3.6 Error catalog

Codes are stable. Implementations may add fields around them and must not reuse a code for a different rule. Severity is `error`, `warning`, or `info`.

| Code | Severity | Scope | Analysis consequence | Corrective action |
| --- | --- | --- | --- | --- |
| `VCF_NOT_VCF` | error | File | `REJECTED`. No record analysis. | Submit UTF-8 text VCF 4.2–4.5. Invalid UTF-8 uses this code. |
| `VCF_BCF_UNSUPPORTED` | error | File | `REJECTED`. | Submit text VCF or `.vcf.gz`. |
| `VCF_PEDIGREE_UNSUPPORTED` | error | File | `REJECTED`. No inheritance result. | Do not submit a pedigree. |
| `VCF_FILEFORMAT_MISSING` | error | File | `REJECTED`. | Put `##fileformat=VCFv4.x` on line 1, with no byte order mark. |
| `VCF_VERSION_UNSUPPORTED` | error | File | `REJECTED`. | Export VCF 4.2, 4.3, 4.4, or 4.5. |
| `VCF_GVCF_UNSUPPORTED` | error | File | `REJECTED`. No partial analysis of other records. | Submit a variant VCF. `<NON_REF>` and `<*>` are not called variants. |
| `VCF_MULTISAMPLE` | error | File | `REJECTED`. No sample is selected. | Split to one sample outside GenomIQ. |
| `VCF_NOT_GERMLINE` | error | File | `REJECTED`. No somatic analysis is started. | Submit a germline request, or do not send this file for MVP analysis. |
| `VCF_GERMLINE_NOT_DECLARED` | error | File | `BLOCKED` for single-sample and sites-only input. No normalization, annotation, or genotype-dependent interpretation. The file is not labeled germline. | Supply the external germline assertion. |
| `VCF_GERMLINE_MALFORMED` | error | File | `BLOCKED` for single-sample and sites-only input. The supplied assertion is neither the exact string `germline=true` nor the exact string `germline=false`. No normalization, annotation, or genotype-dependent interpretation. The file is not labeled germline and is not labeled not-germline. | Supply exactly one of those two strings. |
| `VCF_SITES_ONLY` | warning | File | Not `REJECTED` and not `BLOCKED`. Genotype operations are `NOT_ASSESSED` because no genotype column was supplied. Allele operations follow section 3.5. The file cannot be `ACCEPTED`. | Do not invent a genotype. This is not `REC_GT_MISSING`. |
| `VCF_NO_DATA_RECORDS` | error | File | `REJECTED`. No analysis. The header and any unterminated tail are retained. | Submit at least one complete data record. This is not `REC_COLUMNS`. |
| `VCF_HEADER_COLUMNS` | error | File | `REJECTED`. | Restore the eight fixed columns through `INFO`. |
| `VCF_BUILD_MISSING` | error | File | `BLOCKED`. No normalization, annotation, frequency lookup, or reported build. Preservation allowed. | Declare exact `GRCh37` or `GRCh38` on `##reference` or on a contig `assembly` attribute. A URL or `##assembly` line does not do this. |
| `VCF_BUILD_AMBIGUOUS` | error | File | `BLOCKED`. Same operations prohibited as `VCF_BUILD_MISSING`. A recognized token is not used. | Remove the conflicting, unrecognized, or malformed contig declaration so one exact build remains. |
| `VCF_BUILD_NOT_CONFIRMED` | error | File | `BLOCKED`. Same operations prohibited. | Replace a non-locator token such as `hg19`, `hg38`, or a patch name with exact `GRCh37` or `GRCh38`. A locator is not this code. |
| `VCF_REFERENCE_NOT_CONFIGURED` | error | File | `BLOCKED`. No REF check, normalization, or annotation. | Register the reference for the confirmed build. |
| `VCF_REFERENCE_BUILD_MISMATCH` | error | File | `BLOCKED`. No REF check, normalization, annotation, or liftover. | Register a sequence labeled with the same build as the VCF. |
| `VCF_LIFTOVER_FORBIDDEN` | error | File | The liftover operation is refused. | Keep the declared build. |
| `REC_COLUMNS` | error | Line | The complete line is retained and is not a parsed record. It does not reject a file that has another parsed record. When a parsed record exists and no rejection or blocking gate applies, the file is `ACCEPTED_WITH_WARNINGS`. The file is `REJECTED` when every complete data line fails this code. Fixture 19 is that case. An absent data line uses `VCF_NO_DATA_RECORDS` instead. | Restore TAB-separated columns. Do not invent `REF` or `ALT`. |
| `REC_NO_ALTERNATE` | info | Record | No derived allele. The record stays in the validation result. Record-level marks, including `REC_CONTIG_MITO`, still apply. It does not by itself change `ACCEPTED` to `ACCEPTED_WITH_WARNINGS`. A file with no supported allele is still `ACCEPTED_WITH_WARNINGS`. | Do not treat `ALT` `.` as a missing field, an invalid base, a supported variant, or a clinical negative. |
| `REC_ALLELE_INVALID` | error | Allele | That allele is not normalized and is not also `REC_UNSUPPORTED`. | Correct the allele text. Whole-field `ALT` `.`, `*`, a symbolic allele, and a recognizable breakend, including `G.` and `.A`, do not use this code. |
| `REC_GT_INVALID` | error | Record | Genotype operations blocked. Allele normalization may continue when the allele is supported. `GT` state is `INVALID`. | Correct the allele indexes or the text. |
| `REC_GT_MISSING` | warning | Record | Applies only when a sample column exists. Genotype operations are `NOT_ASSESSED`. Allele normalization may continue. A sites-only file does not use this code. | Supply a diploid `GT`, or accept genotype operations as `NOT_ASSESSED`. |
| `REC_GT_PLOIDY_UNSUPPORTED` | warning | Record | Genotype operations blocked. Allele normalization may continue. The genotype text is preserved. | Do not infer sex or ploidy. The MVP diploid form is required for genotype analysis. |
| `REC_GT_PHASE_UNSUPPORTED` | warning | Record | Genotype operations blocked. Allele normalization may continue. No phase set is created. | The text is valid diploid VCF with a leading phase indicator. The MVP form has no leading indicator. |
| `REC_GT_CALLS_INVALID` | warning | Record | Genotype operations blocked. The called token stays `REC_ALLELE_INVALID`. An eligible ALT that the genotype does not call may still be normalized. File outcome is not `REJECTED` or `BLOCKED` for this code alone. | The called index points at an invalid ALT token. It is not an out-of-range index and not an unsupported allele. |
| `REC_GT_CALLS_UNSUPPORTED` | warning | Record | Genotype operations blocked. An eligible ALT allele that the genotype does not need may still be normalized. File outcome is not `REJECTED` or `BLOCKED` for this code alone. | The called genotype includes an unsupported allele. |
| `REC_REF_MISMATCH` | error | Record | One shared `REF` comparison. No allele from that record is normalized or annotated. Other records continue. The file is `BLOCKED` only when the otherwise-eligible set in section 3.5 is non-empty and every allele in it belongs to a mismatched record. An empty set, including unsupported-only, invalid-only, and no-alternate files, does not block the file. The mismatch is still recorded when section 3.2 runs the comparison. | Check the declared build and the registered reference. Do not liftover. |
| `REC_POS_OUT_OF_RANGE` | error | Record | That record is not normalized. The file is not `BLOCKED` for this code alone. Telomeric `0` and `N+1` do not use this code. | Check `POS` against the registered contig. |
| `REC_REF_INTERVAL_OUT_OF_RANGE` | error | Record | That record is not normalized. Bases past the contig are not compared. The file is not `BLOCKED` for this code alone. | Shorten `REF` or correct `POS` so the interval ends on the contig. Do not liftover and do not report a base mismatch. |
| `REC_CONTIG_UNKNOWN` | error | Record | That record is not normalized. | Use a contig on the declared build. |
| `REC_IDENTICAL_SOURCE` | info | Record | No block. Every identical line is kept. | The full data-line fields match. One derived allele may cite those lines because their evidence text is the same. |
| `REC_REPEATED_CALL` | warning | Record | No normalization block. Evidence is not merged and no field is chosen as best. | Same locus key, full `ALT`, and genotype-call key, while some original field differs. Keep every line independently recoverable. |
| `REC_CONFLICT` | error | Locus | Normalization blocked for every source record in the conflicting group. State `UNKNOWN`. Other loci continue. | Same locus key, with a different full `ALT` or a different genotype-call key. Do not pick a winner. |
| `REC_UNSUPPORTED` | warning | Allele | That existing allele is not normalized, annotated, filtered, or listed as a candidate. The source record remains. Not emitted for an invalid allele or for whole-field `ALT` `.`. | Leave it in the validation result. Record attributes stay on the record and are not allele classes. |
| `REC_CONTIG_MITO` | warning | Record | Nuclear normalization, annotation, and genotype-dependent operations are blocked, including when `ALT` is `.` and when `GT` is `0/0`. The written genotype may be shown and is not a nuclear reference result. | Mitochondrial calls are outside the nuclear path. Do not infer the contig from its name. |
| `REC_FORMAT_UNDECLARED` | warning | Record | No block when the value matches section 3.1. | Declare the `FORMAT` key. |
| `REC_FIELD_TYPE` | error | Field | That field is `INVALID`. Other fields remain usable. No value is invented. A duplicate INFO or FORMAT key makes every occurrence of that key unusable. A duplicated `GT` does not emit `REC_GT_MISSING`. A unique `GT` beside a duplicated other key remains readable. | Match the checks in section 3.1. An omitted trailing FORMAT value is not this code. `PL` is not checked against `Number=G`. An empty field is not rewritten as `.`. |
| `REC_ALLELE_DECOMPOSED` | info | Record | No block. Emitted only when at least one derived allele comes from a record with two or more ALT alleles. | Derived alleles exist beside the original record. |
| `REC_NORMALIZED_EQUIVALENT` | info | Derived allele | No block. Source records are not merged. | Two source records produced the same normalized allele. Keep both sources. |

### Source identity and normalized identity

Four different facts are kept apart. None of them replaces the original line, and none of them merges two lines into one.

Provenance identity is the upload digest plus the original 1-based line number. Two physical lines have two provenance identities even when their text matches.

Original content is every field of that line as supplied: `CHROM`, `POS`, `ID`, `REF`, `ALT`, `QUAL`, `FILTER`, `INFO`, and, when present, `FORMAT` and the entire sample column. The original text is always recoverable. Comparison tokens below are not written back over it.

`REC_IDENTICAL_SOURCE` compares original content, field for field, as text. It does not parse `GT` out and ignore the rest of the sample field. Matching lines are still separate provenance identities. One derived allele may cite all of them. This is the only case in which one derived allele cites more than one source line.

The locus key is original `CHROM` plus `POS` plus `REF`. The other contig prefix is the same key only when the registered reference lists both names as one contig. Without that registration, `chr1` and `1` are different keys. A different original `CHROM` string is still an original-content difference when the keys match, so those lines are not `REC_IDENTICAL_SOURCE`.

The genotype-call key is a comparison token, not the stored genotype:

- `no-call` when the `GT` key is absent, or the single `GT` value is exactly `.`, `./.`, or `.|.`.
- `unusable` when the `GT` key occurs more than once. Neither subfield is read, including an empty subfield or `.`. This token is a comparison token only. It is not a genotype state, it is not `no-call`, and it is not written over the sample text.
- Otherwise the exact original `GT` string from the one usable key. `0/.` stays `0/.`. `0/1` and `0|1` stay different strings.

A sites-only line has no `GT` field. Its comparison token is `no-call`, and that comparison does not emit `REC_GT_MISSING`. Absent `GT` on a sample column and a fully missing `GT` also share `no-call`. Their original text does not. If the locus key and full `ALT` match and any original field differs, including `.` versus `./.` or a sites-only line versus `./.`, the code is `REC_REPEATED_CALL`, not `REC_CONFLICT` and not `REC_IDENTICAL_SOURCE`. A partial genotype does not use `no-call`. `0/.` against `./.` is a different genotype-call key and is `REC_CONFLICT`. `unusable` against `no-call`, and `unusable` against `0/1`, are also different keys and are `REC_CONFLICT`. That comparison still does not select either duplicated GT subfield.

`REC_REPEATED_CALL` is the same locus key, the same full `ALT` string, and the same genotype-call key, when the records are not identical source records. Differing fields include `ID`, `QUAL`, `FILTER`, `INFO`, `FORMAT`, the original sample text, and `DP`, `AD`, and `GQ`. Every source line remains independently recoverable. No rule selects or combines evidence. A derived allele may record the source-line identities and must not store a chosen evidence value. The lines may still be normalized as the same allele when the allele is supported. Their evidence stays on the source lines.

`REC_CONFLICT` is the same locus key and a different full `ALT` string or a different genotype-call key. It blocks normalization of every source record in the group. Unrelated loci continue. `0/1` and `0|1` conflict because the comparison keeps the separator. The original lines are both kept.

`REC_DUPLICATE` is withdrawn in version 1.2. Implementations of this version must not emit it. It is not reused for a narrower event.

Normalization-equivalent records: different source keys whose derived left-aligned alleles would be the same. They are not identical source records, not repeated calls, and not conflicts. Both may normalize when the allele is a supported SNV or pure small indel. Each derived allele cites its own source line. `REC_NORMALIZED_EQUIVALENT` records the equivalence. Neither source line is discarded. Left-alignment itself is TIM-58. This contract only requires that equivalence after that later step must not collapse the source lines.

## 3.7 Sites-only VCF

A sites-only file ends at `INFO`. It has no sample column and no sample genotype.

When the file is otherwise valid and the germline, build, and reference gates are open, it may undergo:

- structural validation
- reference-base validation
- allele normalization of supported alleles
- allele-level transcript and consequence annotation, once those resources exist

It must not undergo genotype filtering, zygosity analysis, inheritance analysis, or sample-level candidate prioritization. Those operations require one sample column and a supported diploid `GT`. Their state on a sites-only file is `NOT_ASSESSED`.

A sites-only file must not produce a patient genotype, a reference genotype, a negative genotype result, or any genotype-based conclusion. The reason genotype operations are `NOT_ASSESSED` is that genotype data is absent by input design. When `germline=true` and the other file gates are open, the outcome is `ACCEPTED_WITH_WARNINGS` with the file warning `VCF_SITES_ONLY`, not `ACCEPTED` and not `REC_GT_MISSING`. A missing germline assertion still makes the file `BLOCKED` with `VCF_GERMLINE_NOT_DECLARED`. A supplied value other than `germline=true` and `germline=false` still makes it `BLOCKED` with `VCF_GERMLINE_MALFORMED`. `germline=false` still makes it `REJECTED`.

A file that has one sample column and a missing `GT` is not sites-only. The sample identifier exists and the genotype is `MISSING`, with `REC_GT_MISSING`. The same genotype operations are blocked. Allele-level operations follow section 3.5. `REC_GT_MISSING` also covers a present `GT` subfield `.`, `./.`, or `.|.`, and a partially missing value such as `0/.`. An empty GT subfield on the one usable `GT` key remains `REC_GT_INVALID`. A duplicated `GT` key is not that case and is not `REC_GT_MISSING`. An omitted trailing non-GT field remains absent. None of those sample-column cases is `VCF_SITES_ONLY`.

## 3.8 Genome build and reference validation

GRCh37 and GRCh38 are the only builds. Confirmation rules are in section 3.1. Automatic inference is never stored as a confirmed build.

| Situation | Outcome | Normalization and annotation |
| --- | --- | --- |
| `germline=true`, every build declaration is the same exact `GRCh37` or `GRCh38`, the registered sequence is labeled with that build, and supported `REF` bases match | `ACCEPTED` or `ACCEPTED_WITH_WARNINGS` | Permitted for supported alleles |
| Germline assertion absent | `BLOCKED`, `VCF_GERMLINE_NOT_DECLARED` | No |
| Supplied assertion other than `germline=true` and `germline=false` | `BLOCKED`, `VCF_GERMLINE_MALFORMED`. Not absent and not `germline=false`. | No |
| External `germline=false` | `REJECTED`, `VCF_NOT_GERMLINE` | No |
| No build declaration, including a file whose only assembly line is `##assembly` or whose only `##reference` value is a locator | `BLOCKED`, `VCF_BUILD_MISSING` | No |
| Only unrecognized non-locator tokens (`hg19`, `hg38`, a patch) | `BLOCKED`, `VCF_BUILD_NOT_CONFIRMED` | No |
| A reference locator or `##assembly` URL together with one contig `assembly=GRCh38` | Build confirmed as `GRCh38`. The URL is not a declaration. | Permitted when the other gates are open |
| A recognized declaration together with a different recognized value, any unrecognized declaration, or a malformed `##contig` line | `BLOCKED`, `VCF_BUILD_AMBIGUOUS` | No |
| Build confirmed, no sequence registered | `BLOCKED`, `VCF_REFERENCE_NOT_CONFIGURED` | No |
| Build confirmed, registered sequence labeled with the other build | `BLOCKED`, `VCF_REFERENCE_BUILD_MISMATCH` | No |
| Shared `REF` does not match the registered sequence | One `REC_REF_MISMATCH` for the record. Every allele from that record is blocked. File `BLOCKED` only when the otherwise-eligible set is non-empty and every allele in it is in such a record. An empty set does not block the file. | No for that record |
| `POS` is on the contig and `POS + length(REF) - 1` is past the end | `REC_REF_INTERVAL_OUT_OF_RANGE`. Not `REC_REF_MISMATCH` and not `REC_POS_OUT_OF_RANGE`. | No for that record |
| `POS` is `0` or `N+1` on a registered contig of length `N` | Telomeric position. Not `REC_POS_OUT_OF_RANGE`. No derived allele. Genotype operations no. | No |
| Registered reference marks the contig mitochondrial | `REC_CONTIG_MITO`. Nuclear normalization, annotation, and genotype operations no. | No |

The rows name closed gates. They are not mutually exclusive. Every closed gate is recorded. A file-level rejection, including `germline=false`, gVCF, and BCF, sets the outcome to `REJECTED`. Otherwise a row that says `BLOCKED` sets that outcome. `REC_REF_MISMATCH` blocks the file only when the otherwise-eligible set in section 3.5 is non-empty and every allele in it belongs to a mismatched record. An empty set does not. `REC_REF_INTERVAL_OUT_OF_RANGE` does not block the file.

A contig-prefix link inside one registered build is allowed only when both names are listed for that contig. It is recorded as a name link on the derived allele. The source `CHROM` text stays unchanged. It is not a coordinate liftover and it is not allowed across GRCh37 and GRCh38.

## 3.9 Acceptance criteria

A future validator satisfies this contract when the tests below pass. This document does not add those tests and does not change fixture bytes. Checksums in `tests/fixtures/wes_wgs/MANIFEST.json` remain the corpus identity.

Corpus coordinates are synthetic. They are not claimed to match GRCh37 or GRCh38 bases. The outcomes below are the structural expectations. They do not assume a live FASTA comparison. An implementation that points these fixtures at a real reference will receive `REC_REF_MISMATCH` or `BLOCKED`. That result does not by itself mean the structural expectation is wrong.

Genotype permission means genotype filtering, zygosity, inheritance, and sample-level prioritization.

| Fixture | Outcome | Classification and codes | Normalize | Annotate | Genotype ops |
| --- | --- | --- | --- | --- | --- |
| `01_grch38_snv_v42.vcf` | `ACCEPTED` | Supported SNV. Build `GRCh38`. `GT` `0/1`. | Yes | Yes | Yes |
| `02_grch37_indel_v43.vcf` | `ACCEPTED` | Supported deletion. `length(AT) - length(A) = 1`. Build stays `GRCh37`. | Yes | Yes | Yes |
| `03_missing_qual_filter_info_v44.vcf` | `ACCEPTED` | Supported SNV. `QUAL`, `FILTER`, and `INFO` are `MISSING`. `GT` `1/1`. | Yes | Yes | Yes |
| `04_missing_gt_v45.vcf` | `ACCEPTED_WITH_WARNINGS` | The filename is historical. The header ends at `INFO`, so the file is sites-only. `VCF_SITES_ONLY`. Not `REC_GT_MISSING`. No genotype is created. | Yes, allele `G>A` | Yes, allele-level | `NOT_ASSESSED`. Genotype data is absent by input design. |
| `05_partial_genotype_metrics_v42.vcf` | `ACCEPTED` | `GT` `0/1` supported. `DP` and `GQ` `MISSING`. Those filters are `NOT_ASSESSED`. | Yes | Yes | Yes. DP and GQ filters do not run. |
| `06_multiallelic_v42.vcf` | `ACCEPTED` | Two supported SNVs. `REC_ALLELE_DECOMPOSED`. Source `ALT` `G,T` kept. `GT` `1/2`. | Yes, both alleles | Yes, per ALT index | Yes |
| `07_phased_v42.vcf` | `ACCEPTED` | Phased genotype `0\|1` is preserved. `PS` stays `MISSING`. | Yes | Yes | Yes. No phase set is created. |
| `08_unphased_v42.vcf` | `ACCEPTED` | `0/1` stays unphased. | Yes | Yes | Yes |
| `09_unnormalized_indel_v42.vcf` | `ACCEPTED` | Supported deletion of length 2 (`GAC` to `G`). Source alleles retained. | Yes, as a derived left-alignment | Yes | Yes |
| `10_duplicate_records_v42.vcf` | `ACCEPTED` | Identical data lines, including `QUAL`, `FILTER`, and `INFO`. `REC_IDENTICAL_SOURCE`. Both lines kept. The info code does not make the outcome `ACCEPTED_WITH_WARNINGS`. | Yes, one derived allele citing both lines | Yes | Yes |
| `11_symbolic_sv_v42.vcf` | `ACCEPTED_WITH_WARNINGS` | `<DEL>` with `END` is not gVCF. Allele reasons `symbolic` and `structural_variant`. Record attribute `structural_variant` from `SVTYPE=DEL`. `GT` `0/1` also raises `REC_GT_CALLS_UNSUPPORTED`. Not a negative result. | No | No | No |
| `12_cnv_v44.vcf` | `ACCEPTED_WITH_WARNINGS` | Allele reasons `symbolic`, `structural_variant`, and `cnv` from `<DUP>`. Record attributes `structural_variant` and `cnv` from `SVTYPE=DUP`. `GT` `0/1` also raises `REC_GT_CALLS_UNSUPPORTED`. `CN` is not interpreted. Not a negative result. | No | No | No |
| `13_mtdna_v42.vcf` | `ACCEPTED_WITH_WARNINGS` | Primary class `snv`. `REC_CONTIG_MITO` and record attribute `mitochondrial` block it, so `REC_UNSUPPORTED` is emitted. `GT` `1/1` also raises `REC_GT_CALLS_UNSUPPORTED`. Not a negative result. | No | No | No |
| `14_repeat_expansion_v42.vcf` | `ACCEPTED_WITH_WARNINGS` | Allele reasons `symbolic` and `repeat_expansion` from `<STR12>`. Record attributes `structural_variant` and `repeat_expansion` from `SVTYPE=STR`. `GT` `0/1` also raises `REC_GT_CALLS_UNSUPPORTED`. Not a negative result. | No | No | No |
| `15_complex_mnv_v42.vcf` | `ACCEPTED_WITH_WARNINGS` | Equal-length replacement, difference 0, length 2. `REC_UNSUPPORTED` `complex`. `GT` `0/1` also raises `REC_GT_CALLS_UNSUPPORTED`. Not split. | No | No | No |
| `16_gvcf_non_ref_v42.vcf` | `REJECTED` | `VCF_GVCF_UNSUPPORTED` because `ALT` is `<NON_REF>`. | No | No | No |
| `17_multisample_v42.vcf` | `REJECTED` | `VCF_MULTISAMPLE`. Neither sample is selected. | No | No | No |
| `18_missing_build_v42.vcf` | `BLOCKED` | `VCF_BUILD_MISSING`. Not `REJECTED`. | No | No | No |
| `19_malformed_columns.vcf` | `REJECTED` | `REC_COLUMNS` on the data line. No invented allele. | No | No | No |
| `20_not_a_vcf.bcf` | `REJECTED` | `VCF_BCF_UNSUPPORTED`. A real BCF is rejected the same way. | No | No | No |
| `21_family.ped` | `REJECTED` | `VCF_PEDIGREE_UNSUPPORTED`. | No | No | No |
| `90_streaming_grch38_v42.vcf` | `ACCEPTED` | 2,000 supported GRCh38 SNVs, each with `GT` `0/1`. | Yes, per record | Yes, per record | Yes |

The streaming fixture also requires that a future parser not hold the uncompressed file as one string. That is an implementation constraint. This document does not implement it.

### Examples

In each record, `→` is one TAB. The line ends with LF or CRLF.

Valid diploid SNV. Both the source line and a later normalized allele remain:

```text
chr1→100000→rs0→A→G→50→PASS→.→GT→0/1
```

Supported deletion of event length 2. The anchor `G` is in both alleles and is not part of the event length:

```text
chr1→900000→.→GAC→G→50→PASS→.→GT→0/1
```

Equal-length replacement. Both residuals are non-empty. Unsupported complex allele. The source line is kept and is not split:

```text
chr1→160000→.→AC→GT→50→PASS→.→GT→0/1
```

Delins with a net length difference of 1. Both residuals are non-empty, so this is not a pure insertion:

```text
chr1→160001→.→AC→GTG→50→PASS→.→GT→0/1
```

No alternate allele. The ALT field is present and is exactly `.`. No derived allele:

```text
chr1→160002→.→A→.→50→PASS→.→GT→0/0
```

Spanning deletion beside a supported SNV. `*` is not `<*>`, and the file is not rejected as gVCF:

```text
chr1→160003→.→A→G,*→50→PASS→.→GT→0/1
```

Invalid record. The line stops before `ALT`. The repair is not to append an allele:

```text
chr1→200000→.→A
```

Sites-only record. The file warning is `VCF_SITES_ONLY`. Allele normalization is allowed. No genotype is created:

```text
chr2→400000→.→G→A→50→PASS→.
```

### Corpus gaps

These rules are binding and have no fixture. No fixture file was added or edited for version 1.8 or version 1.9. The rows below assume the external assertion `germline=true`. If that assertion is absent, the outcome is `BLOCKED` with `VCF_GERMLINE_NOT_DECLARED` before these record results are used for analysis. A supplied value other than `germline=true` and `germline=false`, such as `germline=yes`, is `BLOCKED` with `VCF_GERMLINE_MALFORMED`. It is not `VCF_GERMLINE_NOT_DECLARED` and it is not `VCF_NOT_GERMLINE`.

| Gap | Proposed synthetic case | Expected result |
| --- | --- | --- |
| 50 bp pure deletion boundary | `REF` is one anchor base plus 50 deleted bases, `ALT` is that anchor, `GT` `0/1` | `ACCEPTED`. Residual deletion length 50. Normalize and annotate. Genotype ops yes. |
| 51 bp pure deletion boundary | Anchor plus 51 deleted bases, `ALT` is that anchor, `GT` `0/1` | `ACCEPTED_WITH_WARNINGS`. `REC_UNSUPPORTED` `long_indel`. No normalization. Not a negative result. |
| 50 bp pure insertion boundary | `REF` is one anchor, `ALT` is that anchor plus 50 inserted bases, `GT` `0/1` | `ACCEPTED`. Residual insertion length 50. |
| 51 bp pure insertion boundary | Anchor plus 51 inserted bases, `GT` `0/1` | `ACCEPTED_WITH_WARNINGS`. `REC_UNSUPPORTED` `long_indel`. |
| Delins with net difference 1 | `REF=AC`, `ALT=GTG`, `GT` `0/1` | `ACCEPTED_WITH_WARNINGS`. `REC_UNSUPPORTED` `complex`. Not a small indel. Source text unchanged. |
| Two pure indel ALT alleles | `REF=A`, `ALT=AT,ATG`, `GT` `1/2` | `ACCEPTED`. Residual insertion lengths 1 and 2. `REC_ALLELE_DECOMPOSED`. Both normalize. Source `ALT` unchanged. |
| No alternate allele | Whole `ALT` is `.`, `GT` `0/0` | `REC_NO_ALTERNATE`. No derived allele. Not `REC_ALLELE_INVALID`. Site-level `0/0` only. Not a clinical negative. |
| No alternate allele with an ALT index | Whole `ALT` is `.`, `GT` `0/1` | `REC_NO_ALTERNATE` and `REC_GT_INVALID`. No derived allele. Genotype ops no. |
| Spanning deletion alone | `ALT` is `*` | `ACCEPTED_WITH_WARNINGS`. `REC_UNSUPPORTED` `spanning_deletion`. Not a gVCF rejection. |
| Spanning deletion beside an SNV | `ALT=G,*`, `GT` `0/1` | SNV normalizes. `*` is unsupported. Genotype ops yes. File is not rejected. |
| Spanning deletion called by GT | `ALT=G,*`, `GT` `1/2` | SNV may normalize. `REC_GT_CALLS_UNSUPPORTED`. Genotype ops no. `<*>` is not involved. |
| gVCF star symbol | `ALT` is `<*>` | `REJECTED`. `VCF_GVCF_UNSUPPORTED`. This is not the spanning-deletion allele `*`. |
| Repeated call with different evidence | Two lines, same `CHROM`, `POS`, `REF`, `ALT`, and `GT`, different `QUAL` | `ACCEPTED_WITH_WARNINGS`. `REC_REPEATED_CALL`. Both lines and both `QUAL` values remain. No value is chosen. |
| Identical source lines | Two data lines with every field the same | `REC_IDENTICAL_SOURCE`. Not `REC_REPEATED_CALL`. |
| Supported ALT plus symbolic ALT | `ALT=G,<DEL>`, `GT` `0/1` | `ACCEPTED_WITH_WARNINGS`. Allele 1 normalizes. Allele 2 is `REC_UNSUPPORTED` with `symbolic` and `structural_variant`. Genotype ops yes. |
| Supported ALT plus symbolic ALT called by GT | `ALT=G,<DEL>`, `GT` `1/2` | `ACCEPTED_WITH_WARNINGS`. Allele 1 normalizes. `REC_GT_CALLS_UNSUPPORTED`. Genotype ops no. |
| Haploid GT | `GT` `1` on an autosomal SNV | `ACCEPTED_WITH_WARNINGS`. `REC_GT_PLOIDY_UNSUPPORTED`. Allele normalizes. Genotype ops no. No sex inference. |
| Polyploid GT | `GT` `0/1/1` | `ACCEPTED_WITH_WARNINGS`. `REC_GT_PLOIDY_UNSUPPORTED`. Allele normalizes. Genotype ops no. |
| Partially missing GT | `GT` `0/.` | `ACCEPTED_WITH_WARNINGS`. `REC_GT_MISSING`. Not hemizygous and not `0/0`. Allele normalizes. Genotype ops no. |
| Invalid allele index | `GT` `0/2` with one ALT | `ACCEPTED_WITH_WARNINGS`. `REC_GT_INVALID`. Allele normalizes. Genotype ops no. |
| gVCF without GT | `<NON_REF>` and no sample column, plus a later SNV line | `REJECTED`. `VCF_GVCF_UNSUPPORTED`. The SNV does not continue. |
| `<*>` block | One `ALT` `<*>` | `REJECTED`. `VCF_GVCF_UNSUPPORTED`. |
| Symbolic SV with `END` and `GT` `0/0` | `<DEL>`, `END`, `SVTYPE=DEL`, `GT` `0/0` | Not gVCF. `ACCEPTED_WITH_WARNINGS`. `REC_UNSUPPORTED` with `symbolic` and `structural_variant`. `0/0` does not call the symbolic allele, so `REC_GT_CALLS_UNSUPPORTED` does not apply. The site genotype may be reported only as explicit `0/0` at that site. It is not a gene-level negative. |
| Absent `GT` beside fully missing `GT` | Same locus and `ALT`, one sites-only line and one `GT` `./.` | `REC_REPEATED_CALL`. Both use the comparison token `no-call`. The original lines stay different and recoverable. Not `REC_CONFLICT`. |
| Partial `GT` beside fully missing `GT` | Same locus and `ALT`, `GT` `0/.` and `GT` `./.` | `REC_CONFLICT`. `0/.` is not `no-call`. Neither line is normalized. |
| Phased and unphased call | Same locus and `ALT`, unphased `GT` `0/1` and phased `GT` `0\|1` | `REC_CONFLICT`. The separator is part of the genotype-call key. Both lines are kept. |
| Sequence ALT with `SVTYPE` | `ALT=G` and `INFO` `SVTYPE=DEL` | Not normalized. Primary class `snv`. `REC_UNSUPPORTED` with `structural_variant`. |
| Symbolic allele without `SVTYPE` | `<FOO>` | `REC_UNSUPPORTED` with `symbolic` only. |
| Both builds declared | `##reference=GRCh38` and a contig `assembly=GRCh37` | `BLOCKED`. `VCF_BUILD_AMBIGUOUS`. The `##assembly` line is not a build site. |
| Recognized build plus alias | `##reference=GRCh38` and a contig `assembly=hg38` | `BLOCKED`. `VCF_BUILD_AMBIGUOUS`. `hg38` does not confirm GRCh38. |
| Alias only | `##reference=hg19` | `BLOCKED`. `VCF_BUILD_NOT_CONFIRMED`. |
| Patch name only | Contig `assembly=GRCh38.p14` and no exact build token | `BLOCKED`. `VCF_BUILD_NOT_CONFIRMED`. The same token on `##assembly` is not a build declaration and is `VCF_BUILD_MISSING` when nothing else is declared. |
| Conflicting duplicate | Two lines, same `CHROM` `POS` `REF`, `ALT` `G` versus `T` | `ACCEPTED_WITH_WARNINGS`. `REC_CONFLICT`. Neither line normalized. Both kept. |
| Normalization-equivalent pair | `GAC>G` and the left-aligned form of that same deletion as two source lines | Both source lines kept. Both may normalize. `REC_NORMALIZED_EQUIVALENT`. Sources are not merged. |
| Prefix equivalence | `chr1` and `1` for the same `POS` `REF` `ALT` only when the registered sequence lists both names | They share a locus key. The original `CHROM` text differs, so they are not identical source records. The same `GT` is `REC_REPEATED_CALL`. A different `GT` is `REC_CONFLICT`. Source `CHROM` text is unchanged. |
| Gzip text VCF, and gzip of BCF | Not in the corpus | Text gzip follows this contract. BCF gzip is `VCF_BCF_UNSUPPORTED`. |
| Real BCF magic number | `20_not_a_vcf.bcf` is text with a `.bcf` name | A real BCF is also `VCF_BCF_UNSUPPORTED`. |
| REF match and REF mismatch against a registered FASTA | Corpus positions are invented | Match allows normalization. Mismatch is `REC_REF_MISMATCH` and does not liftover. |
| Mitochondrial record with no alternate allele | Registered mitochondrial contig, `REF=A`, whole `ALT` `.`, `GT` `0/0` | `GT` `0/0` is syntactically valid and may be shown as written. It is not a reference genotype. No genotype-dependent operation. `REC_NO_ALTERNATE`, `REC_CONTIG_MITO`, and record attribute `mitochondrial`. No `REC_UNSUPPORTED`. No derived allele. Not a clinical negative. The name alone is not enough. |
| No alternate allele with `SVTYPE=DUP` | Whole `ALT` `.` and exact `SVTYPE=DUP` | `REC_NO_ALTERNATE`. Record attributes `structural_variant` and `cnv`. No `REC_UNSUPPORTED`. No derived allele. |
| No alternate allele with `SVTYPE=STR` | Whole `ALT` `.` and exact `SVTYPE=STR` | `REC_NO_ALTERNATE`. Record attributes `structural_variant` and `repeat_expansion`. No `REC_UNSUPPORTED`. No derived allele. |
| Mitochondrial no-alternate allele with `SVTYPE` | A registered mitochondrial contig, whole `ALT` `.`, `SVTYPE=DUP` | `REC_NO_ALTERNATE`, `REC_CONTIG_MITO`, and record attributes `mitochondrial`, `structural_variant`, and `cnv`. No `REC_UNSUPPORTED`. No derived allele. |
| Explicit missing GT with an omitted trailing field | `FORMAT` `GT:DP` and sample `.` | `REC_GT_MISSING` only. Genotype state `MISSING`. `DP` stays absent. Not `REC_FIELD_TYPE`. Allele normalization may continue. Original sample text is kept. Genotype operations no. |
| Empty GT subfield | `FORMAT` `GT:DP` and sample `:10` | `REC_GT_INVALID`. The empty subfield is not `.`. `DP` is still read. Original sample text is kept. |
| Contig assembly attribute | `##contig=<ID=chr1,assembly=GRCh38>` | One recognized declaration `GRCh38`. |
| Contig line without assembly | `##contig=<ID=chr1,length=100>` | No build declaration from that line. |
| Empty assembly attribute | `##contig=<ID=chr1,assembly=>` | Unrecognized declaration. |
| Malformed contig line | `##contig=<ID=chr1` and no build declaration | No token is extracted. The file is not rejected for that line alone. The build stays `VCF_BUILD_MISSING`. |
| Malformed contig line beside a recognized build | `##reference=GRCh38` and `##contig=<ID=chr1` | `BLOCKED`. `VCF_BUILD_AMBIGUOUS`. The recognized token is not used. |
| Two assembly attributes | `##contig=<ID=chr1,assembly=GRCh38,assembly=GRCh37>` | `VCF_BUILD_AMBIGUOUS`. |
| `SVTYPE` flag or unknown value | `SVTYPE` with no `=`, or `SVTYPE=`, or `SVTYPE=FOO`, on `ALT=G` | Not normalized. `structural_variant` only. No `cnv` and no `repeat_expansion`. |
| Repeated `SVTYPE` values | `SVTYPE=DEL;SVTYPE=DUP` on `ALT=G` | `REC_FIELD_TYPE` for `INFO`. Original INFO kept. No record attribute from `SVTYPE`. Neither value is chosen. The SNV may still normalize. |
| Recognizable breakend | `ALT` `G]chr2:100]` | `REC_UNSUPPORTED` with `complex` and `structural_variant`. Not normalized. |
| Bracket that is not a breakend | `ALT` `G[chr2:100` | `REC_ALLELE_INVALID`. Not `breakend`. |
| REF interval past the contig end | `POS` is on the contig and `POS + length(REF) - 1` is past it | `REC_REF_INTERVAL_OUT_OF_RANGE`. Not `REC_REF_MISMATCH`. Record not normalized. File not `BLOCKED` for this alone. |
| Omitted trailing FORMAT value | `FORMAT` `GT:DP` and sample `0/1` | Not `REC_FIELD_TYPE`. `DP` stays absent and is not invented as `.`. `GT` is read. Allele normalization may continue. Genotype operations follow the `GT`. |
| Space-delimited data line | Columns separated by spaces, and this is the only data line | `REJECTED`. `REC_COLUMNS`. The line is retained and is not a parsed record. Normalize no. Annotate no. Genotype operations no. |
| TAB-delimited data line | The same fields separated by single TAB characters | The line can parse. Spaces are not required and are not inserted. |
| UTF-8 BOM | The bytes `EF BB BF` precede `##fileformat=VCFv4.5` | `REJECTED`. `VCF_FILEFORMAT_MISSING`. The mark is not stripped. No record analysis. |
| CRLF line endings | Every line ends with CRLF, including the last data line | Accepted. The separator is not part of the last field. Same record rules as LF. |
| Missing final line separator | The last data line has no LF or CRLF, and it is the only data text | GenomIQ ingestion rule. The tail is retained and is not parsed. This does not prove truncation. `REJECTED`. `VCF_NO_DATA_RECORDS`. Not `REC_COLUMNS`. |
| Header and no data line | A valid header and zero data lines | `REJECTED`. `VCF_NO_DATA_RECORDS`. Bytes retained. No analysis. |
| Valid record beside a malformed line | One parsed SNV line and one complete line with too few TAB fields | A `REC_COLUMNS` line is not a parsed source record. When the file also has at least one parsed record, and no file-level rejection or blocking gate applies, the file is `ACCEPTED_WITH_WARNINGS`. The retained line is the reason step 3 fails. The finding remains `REC_COLUMNS`. It is not `ACCEPTED` and it is not `REJECTED`. |
| Called invalid ALT | `REF=A`, `ALT=<>`, `GT=0/1` | `REC_ALLELE_INVALID` and `REC_GT_CALLS_INVALID`. Not `REC_UNSUPPORTED` and not `REC_GT_INVALID`. Original text kept. Normalize no. Genotype operations no. |
| Invalid ALT beside a supported ALT | `ALT=G,<>`, `GT=0/1` | Allele 1 may normalize and be annotated. Allele 2 is `REC_ALLELE_INVALID`. Genotype operations yes. |
| Same record, invalid ALT called | `ALT=G,<>`, `GT=1/2` | Allele 1 may normalize. `REC_GT_CALLS_INVALID`. Genotype operations no. |
| Sites-only with germline assertion | Header ends at `INFO`, `germline=true`, one eligible SNV | `ACCEPTED_WITH_WARNINGS`. `VCF_SITES_ONLY`. Not `REC_GT_MISSING`. Normalize and annotate the allele. Genotype operations `NOT_ASSESSED`. |
| Sites-only without germline assertion | The same sites-only file with no assertion | `BLOCKED`. `VCF_GERMLINE_NOT_DECLARED`. No analysis. |
| REF mismatch on a multiallelic record | One record, `ALT=G,T`, and the shared `REF` differs from the registered base | One `REC_REF_MISMATCH`. Neither allele is normalized. Another record with a matching `REF` continues. The file is not `BLOCKED`. |
| Only otherwise-eligible allele mismatches | One supported SNV and its shared `REF` differs | That allele is blocked. The otherwise-eligible set has one member, so the file is `BLOCKED`. No liftover. |
| One match and one mismatch | Two otherwise-eligible alleles on different records. One `REF` matches and one does not. | The file is not `BLOCKED`. The matching record continues. The mismatched record does not. |
| Empty otherwise-eligible set | No supported SNV or small indel. No other file gate is closed. | `ACCEPTED_WITH_WARNINGS`. Not `BLOCKED`. The empty set is not a negative result. |
| Unsupported record with a REF mismatch | Only `<DEL>`, and the shared `REF` differs on a comparable interval | `REC_REF_MISMATCH` is recorded. The allele stays `REC_UNSUPPORTED`. The file is not `BLOCKED`, because the otherwise-eligible set is empty. Not a negative result. |
| Empty `CHROM` | A complete line whose `CHROM` field is empty | Parsed. Retained. `REC_FIELD_TYPE`. State `INVALID`. Reference check, normalization, annotation, and genotype operations no. Not rewritten. |
| Empty `POS` | A complete line whose `POS` field is empty | Parsed. Retained. `REC_FIELD_TYPE`. Not `REC_POS_OUT_OF_RANGE`. State `INVALID`. No reference check and no normalization. |
| Empty `REF` | A complete line whose `REF` field is empty | Parsed. Retained. Not VCF-conformant. Not rewritten as `.`. `REC_FIELD_TYPE` on `REF`. State `INVALID`. That record is not normalized. Other fields are not invented. |
| Empty `ALT` field | The `ALT` column is present and has no characters | `REC_ALLELE_INVALID`. Not `REC_NO_ALTERNATE` and not `.`. No allele is invented. Normalize no. |
| Empty ALT token beside a supported ALT | `ALT` `G,` with an empty second token, `GT` `0/1` | Allele 1 may normalize. The empty token is `REC_ALLELE_INVALID`. Genotype operations yes. The empty token is not rewritten as `.`. |
| Duplicated `GT` | `FORMAT` `GT:GT`, sample `0/1:1/1` | No GT value is selected. `REC_FIELD_TYPE`. Not `REC_GT_MISSING`. Genotype state `INVALID`. Genotype operations `NOT_ASSESSED`. An eligible allele may normalize. Original text kept. |
| Duplicated `GT` around `DP` | `FORMAT` `GT:DP:GT`, sample `0/1:10:1/1` | No GT value is selected. `DP` is read. Genotype state `INVALID`. |
| Duplicated `GT` after `DP` | `FORMAT` `DP:GT:GT`, sample `10:0/1:1/1` | No GT value is selected. `DP` is read. The first or last `GT` is not preferred. |
| Partially phased genotype | File version 4.5, `GT` `0\|1/2`, one eligible SNV allele called by an in-range index | `ACCEPTED_WITH_WARNINGS`. Valid partial phasing. `REC_GT_PLOIDY_UNSUPPORTED`. Original text kept. No phase set. The eligible allele may normalize and be annotated. Genotype operations no. |
| Same genotype on VCF 4.2 | File version 4.2 and `GT` `0\|1/2` | `REC_GT_INVALID`. Not a partial-phase call. Allele normalization may continue. Genotype operations no. |
| Leading phase indicator | File version 4.5, `GT` `/0/1` on one eligible SNV | `REC_GT_PHASE_UNSUPPORTED`. Text preserved and not rewritten as `0/1`. Allele may normalize. Genotype operations no. |
| Single breakend | `ALT` `G.` and `ALT` `.A` | `REC_UNSUPPORTED` with `complex` and `structural_variant`. Not `REC_ALLELE_INVALID`. No mate is paired. Normalize no. Annotate no. Genotype operations no when `GT` calls that allele. |
| Fractional CN | File version 4.5, `CN` `3.5` | Accepted and preserved. Not rounded. Does not add `cnv`. CNV analysis remains outside the MVP. |
| Fractional CN on 4.4 | File version 4.4, `CN` `3.5` | `REC_FIELD_TYPE` for `CN`. Original text kept. No numeric value is invented. |
| Lowercase sequence allele | `REF=A`, `ALT=g`, MVP diploid `GT` | Eligible SNV. Not `REC_ALLELE_INVALID`. Original `g` preserved. Case-insensitive reference match. Normalize yes when the other gates are open. |
| Telomeric position | Registered contig length `N`, `POS` `0` or `POS` `N+1`, `GT` `0/0` | Not `REC_POS_OUT_OF_RANGE`. No derived allele. Not a reference genotype. Normalize no. Annotate no. Genotype operations no. |
| GT not first | `FORMAT` `DP:GT` and sample `10:0/1` | `REC_FIELD_TYPE` for `FORMAT`. `GT` text is parsed. Genotype operations no. An eligible allele may normalize. Original sample text kept. |
| Duplicate FORMAT key | `FORMAT` `GT:DP:DP` and sample `0/1:10:20` | `REC_FIELD_TYPE`. The unique `GT` is read. `DP` is not assigned. Original sample text kept. |
| Quoted structured metadata | `##contig=<ID=chr1,assembly="GRCh38",description="human, primary">` | One recognized declaration `GRCh38`. The comma inside quotes is not a new attribute. |
| Standard assembly URL | `##assembly=https://example.test/bnd.fa` and no build token | `BLOCKED`. `VCF_BUILD_MISSING`. The URL is not read as GRCh37 or GRCh38. |
| Negative VAF and VAF above 1 | `VAF` `-0.5` and `VAF` `1.5` | `REC_FIELD_TYPE` for `VAF`. Original tokens kept. No value is rewritten. |
| VAF inside the fraction range | `VAF` `0.5`, `.5`, `1e-3`, `0`, and `1` | Accepted. Exact decimal values stay in the closed range 0 through 1. |
| Integer boundaries | `DP` `2147483647`, `DP` `2147483648`, `DP` `-1`, and integer `-2147483641` | `2147483647` is accepted and not interpreted. The other three are `REC_FIELD_TYPE`. No rounding and no substitution. |
| Mitochondrial name without a mapping | Contig `MT` while the registered reference lists only `chrM` as mitochondrial and does not list `MT` | `REC_CONTIG_UNKNOWN` when `MT` is absent. Not `REC_CONTIG_MITO`. The names are not aliased. |
| Invalid versus unsupported ALT | `ALT` `<>` beside `ALT` `<DEL>` | `<>` is `REC_ALLELE_INVALID` and not `REC_UNSUPPORTED`. `<DEL>` is `REC_UNSUPPORTED` with `symbolic` and `structural_variant`, and not `REC_ALLELE_INVALID`. |
| `90_streaming_grch38_v42.vcf` size | 72,207 bytes | It does not stand in for a production-sized WES or WGS file. |

## Decisions finalized in 1.1 through 1.9

- A pure insertion or deletion is classified by removing the shared prefix and suffix, without writing a normalized allele. Its length is the remaining inserted or deleted sequence. The cutoff remains 50. A net length difference alone does not make a delins a small indel. TIM-58 owns left-alignment.
- The whole `ALT` value `.` means no alternate allele was written. It is not an invalid sequence and not a missing field.
- The allele `*` is an unsupported spanning deletion. The allele `<*>` remains a file-level gVCF rejection. They are not interchangeable.
- Each ALT allele is classified independently. A supported allele is normalized even when a sibling allele is unsupported. The original `ALT` string stays in the source record.
- Genotype-dependent analysis accepts only a complete diploid `GT` whose called ALT indexes are supported. Haploid, polyploid, missing, and partially missing genotypes are preserved and block those operations only.
- gVCF file rejection is exactly `<NON_REF>` or `<*>`. `END` on a generic symbolic SV does not reject the file.
- Build confirmation requires every declaration to be exactly the same `GRCh37` or `GRCh38`. Aliases, patches, and paths do not confirm a build, and they make an otherwise recognized file ambiguous.
- Identical source lines, repeated calls with different evidence, conflicting source records, and normalization-equivalent alleles are four different cases. Source lines and their evidence fields are not dropped or aggregated. `REC_DUPLICATE` is not a version 1.2 code.
- Sites-only input can be validated and normalized at allele level. It emits `VCF_SITES_ONLY` and does not emit `REC_GT_MISSING`. It cannot produce a genotype result.
- A file with no supported allele stays `ACCEPTED_WITH_WARNINGS`. That status is file acceptance with an empty supported-candidate set, not a successful negative analysis.
- Version 1.3 keeps every applicable unsupported reason. The primary class is the only layer that stops at the first matching row.
- Version 1.3 defines GT with a grammar. Malformed text is `REC_GT_INVALID`. Valid haploid and polyploid text is `REC_GT_PLOIDY_UNSUPPORTED`. Any `.` token in a well-formed genotype is `REC_GT_MISSING`.
- Provenance identity, original line text, `REC_IDENTICAL_SOURCE`, `REC_REPEATED_CALL`, and `REC_CONFLICT` use different keys. Absent `GT` and fully missing `GT` share the comparison token `no-call` and do not become one stored line.
- Germline status is an external assertion for both single-sample and sites-only input. The VCF does not supply it. Absence is `BLOCKED` with `VCF_GERMLINE_NOT_DECLARED`. An explicit false value is `REJECTED` with `VCF_NOT_GERMLINE`. Version 1.9 adds a fourth result: a supplied value other than the exact strings `germline=true` and `germline=false` is `BLOCKED` with `VCF_GERMLINE_MALFORMED`. That value is not stored or reported as absent, and it is not `germline=false`.
- Version 1.4 keeps record-level marks when `ALT` is `.`. A mitochondrial no-alternate record still has `REC_CONTIG_MITO` and `mitochondrial`.
- `SVTYPE` is an exact case-sensitive INFO key. One occurrence adds `structural_variant`. Only the exact values `DUP`, `CNV`, and `STR` add `cnv` or `repeat_expansion`. A repeated key is not usable and is not unioned.
- A paired breakend is one of the four bracket forms in section 3.1. A single breakend is `G.` or `.A`. Any other bracket text is `REC_ALLELE_INVALID`. Breakends stay unsupported.
- FORMAT type and count checks are only those named in section 3.1. `PL` is not checked against `Number=G`. One bad field does not invent another field’s value.
- `REC_REF_INTERVAL_OUT_OF_RANGE` is the code for a REF interval that ends past the contig. `POS` itself being out of range, and a base mismatch on a valid interval, stay separate codes.
- Version 1.5 keeps `REC_UNSUPPORTED` on alleles only. A whole-field `ALT` `.` with `SVTYPE` or a mitochondrial contig keeps `REC_NO_ALTERNATE` and the record attributes, and it does not gain `REC_UNSUPPORTED`.
- An omitted trailing FORMAT value is not malformed. `GT` `.` is `REC_GT_MISSING`. An empty `GT` subfield is `REC_GT_INVALID`. Absent subfields are not invented. Extra sample values are `REC_FIELD_TYPE`.
- Mitochondrial `GT` `0/0` on `ALT` `.` is syntactically valid and is not a reference genotype. No genotype-dependent operation runs.
- A `##contig` assembly value is read only from a structured line, and quoted commas are not extra attributes. A malformed contig line contributes no build token. Beside any other build declaration it makes the build ambiguous. Alone, it does not confirm a build and does not reject the file.
- Version 1.6 keeps TAB, UTF-8 without a BOM, and LF or CRLF as the text-record rules. Record order is not an MVP validation gate.
- A valid VCF genotype is not `REC_GT_INVALID` only because the MVP diploid form does not use its ploidy or partial phasing. `REC_GT_PHASE_UNSUPPORTED` is the warning for a valid diploid genotype with a leading phase indicator.
- Single breakends `G.` and `.A` are unsupported breakends. `<DUP:TANDEM>` and `<CNV:TR>` keep the symbolic reasons defined in section 3.1. An unknown symbolic ID stays `symbolic` only.
- `VAF` is a fraction from 0 through 1. `-0.5` is rejected. Depth, allele depth, `GQ`, `PL`, and `PS` are non-negative and are not rewritten.
- `##assembly` is a breakpoint-assembly locator. A URL is not a build. Exact `GRCh37` or `GRCh38` on `##reference` is a GenomIQ convention. Mitochondrial status comes from the registered reference.
- `REC_ALLELE_INVALID` and `REC_UNSUPPORTED` do not share an allele. `REC_ALLELE_DECOMPOSED` requires a derived allele from a multiallelic record. `REC_COLUMNS` rejects the file only when every complete data line fails to parse. A header with no parsed data record is `VCF_NO_DATA_RECORDS`.
- Version 1.7 keeps one shared `REF` check per source record. A genotype that calls an invalid ALT is `REC_GT_CALLS_INVALID`. Section 3.5 decides which operations run. `VAF` and the version-dependent `CN` checks are GenomIQ conventions.
- Version 1.8 defines an otherwise-eligible allele once. `REC_REF_MISMATCH` blocks the file only when that set is non-empty and every member belongs to a mismatched record. An empty set stays `ACCEPTED_WITH_WARNINGS` unless another gate applies. It is not a negative result.
- A duplicated FORMAT key assigns no occurrence. A duplicated `GT` selects neither subfield, emits no `REC_GT_MISSING`, and stores genotype state `INVALID`. A unique key beside it stays readable.
- The text-record rules are the GenomIQ VCF ingestion profile. A retained partial parse is not full VCF conformance. An empty field is not the missing token `.`.
- Version 1.9 keeps every 1.8 rule except the two gaps named in the revision history. A retained `REC_COLUMNS` line beside a parsed record, with no rejection or blocking gate closed, is `ACCEPTED_WITH_WARNINGS`. Fixture 19 stays `REJECTED`. The finding code and its error severity are unchanged. A parsed record cannot also carry `REC_COLUMNS`.

## Deferred decisions

Implementations must not resolve these by choosing a default.

- Whether a later version should accept `hg19` and `hg38` as confirmed synonyms. Version 1.9 does not.
- Whether the 50 bp cutoff should move. Version 1.9 keeps it.
- Whether an unsupported-only file should use an outcome other than `ACCEPTED_WITH_WARNINGS`. Version 1.9 keeps that outcome and forbids reading it as a negative analysis.
- Whether gVCF spellings other than `<NON_REF>` and `<*>` should reject the file. Version 1.9 does not guess. Any other symbolic allele is `REC_UNSUPPORTED` and does not reject the file. Adding spellings is a contract change, not an implementation option.

## Assumptions

- `PASS` is a caller token, not a GenomIQ clinical result.
- Contig-prefix linking is allowed only inside one registered reference, and only when both names are listed.
- The synthetic corpus is the structural test set. It is not a reference-base test set.
- Allele-level annotation is permitted by this contract when the gates are open. No annotation engine is specified or implemented here.
- This contract does not define a pathogenicity score, and it does not read an INFO or FORMAT value as one.

## Requirements that belong elsewhere

- TIM-54 decides the stored shape of uploads, digests, source lines, derived alleles, ALT-index citations, validation states, and error codes. Those objects must be able to represent `MISSING`, `UNKNOWN`, `NOT_ASSESSED`, `UNSUPPORTED`, and `INVALID` without collapsing them to a reference genotype.
- The current knowledge schema does not represent this contract. New storage is a TIM-54 design. The TIM-50 audit found the configured knowledge database is the cluster database named `postgres`; patient VCF bytes do not belong there.
- A parser, ingestion pipeline, reference FASTA registration, and annotation are later implementation issues. This document does not claim that any of them exist.
