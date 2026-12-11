# 35. HLA sequence definitions

Accessed 23 November 2026.

## Source

- IPD-IMGT/HLA release 3.66.0, file date 2026-10-14, GitHub `ANHIG/IMGTHLA` branch `Latest`, file `Allelelist.txt`. Header of the file that was read: version IPD-IMGT/HLA 3.66.0, origin `https://github.com/ANHIG/IMGTHLA/Allelelist.txt`.
- Release index: `https://www.ebi.ac.uk/ipd/imgt/hla/release/`. Release 3.66 is dated 2026-10.
- Field definitions: `https://www.ebi.ac.uk/ipd/imgt/hla/alleles/help/fields/`. A two-field query is expanded with a wildcard. G groups share exons routinely sequenced (exon 2+3 for class I, exon 2 for class II). P groups share the antigen-recognition domain.
- Alignment references for release 3.66: `https://www.ebi.ac.uk/ipd/imgt/hla/alignment/help/references/`. HLA-B CDS and genomic reference is B*07:02:01:01, accession HLA00132. HLA-DRB1 reference is DRB1*01:01:01:01, accession HLA00664.
- The allele HTML `https://www.ebi.ac.uk/ipd/imgt/hla/alleles/allele/?allele=B*15:02:01` returned a shell. The string `15:02` was not in the response. The API URL tried returned HTTP 404. Nucleotide bases were not read. Failure of that page is not evidence that the allele is absent. The allele list contains it.

## What a GenomIQ HLA token is

GenomIQ writes two-field names (`*15:02`, `*07:01`, `*31:01`). In IPD-IMGT/HLA a two-field name is an allele group. Release 3.66.0 contains many longer names under each group. A two-field result does not identify one genomic sequence.

Expression suffixes (N, Q, and others) are a separate field. None of the GenomIQ tokens include a suffix.

## Names found in the release list

| GenomIQ token | Where it appears | What release 3.66.0 contains | Example accession read from the list |
|---|---|---|---|
| HLA-B*15:02 | `data/group9_HLA-B.txt` genotype cell and prose | Many alleles from B*15:02:01:01 through at least B*15:02:21 | HLA00165 = B*15:02:01:01 |
| HLA-B*15:11 | Same file, carbamazepine annotation prose | B*15:11:01:01 through at least B*15:11:10 | HLA00174 = B*15:11:01:01 |
| HLA-A*31:01 | Same file, paired with *15:02 | A long series beginning A*31:01:02:01. The exact string A*31:01:01:01 was not in the file that was read | HLA00097 = A*31:01:02:01 |
| HLA-DRB1*07:01 | `data/group2_immune.txt` genotype table | DRB1*07:01:01:01 through a long suffix series, including DRB1*07:01:02 and later | HLA00719 = DRB1*07:01:01:01 |
| Other DRB1 two-field names | Same file, “key variants” line and annotation tables: *15:01, *03:01, *04:01, *04:03, *04:05, *11:01, *13:01, *13:02, *01:01, *01:02, *08:01, *08:02, *08:03, *09:01, *10:01, *12:01, *12:02, *14:01, *14:54, *15:02, *16:01, *16:02, plus further names in individual annotation rows | Not opened one by one. The same two-field rule applies | Not extracted |

HLA-B*57:01 and HLA-B*58:01 are not genotype cells in GenomIQ. They are named in prose as other alleles. The release list contains B*57:01:01:01 (HLA00381) and B*58:01:01:01 (HLA00386), each with many longer names. That confirms the names exist. It does not add them to the *15:02 row.

## Resolution and ambiguity

Status for every two-field token above: **Partially resolved.**

Recorded:

- Official nomenclature is the WHO / IPD-IMGT/HLA name.
- Release is 3.66.0, 2026-10-14.
- A two-field name matches more than one allele id.
- Class I sequence differences that distinguish alleles in a G group sit in exons 2 and 3. Those bases were not aligned in this pass.
- Class II G-group differences for DRB1 sit in exon 2. Those bases were not aligned.
- Incomplete coverage is inherent: a laboratory result of `*15:02` does not say whether the allele is B*15:02:01:01 or B*15:02:21, and does not say whether introns were sequenced.

Not recorded, because the sequence files were not read:

- The nucleotide string.
- An INSDC accession for each allele.
- Which exons are incomplete for each id. The field guide says the database can store CDS start, CDS end, and whether the CDS is complete. Those fields were not retrieved per allele.

## Differences that define the allele

Not established nucleotide-by-nucleotide in this pass. The alignment tool uses B*07:02:01:01 as the HLA-B reference. Defining *15:02 requires a mismatch list against that reference or against another B*15 allele. That alignment was not generated. The allele list proves the name exists. It does not list the mismatched bases.
