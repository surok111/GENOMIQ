# 43. HLA sequence retrieval

Accessed 23 November 2026.

Source: IPD-IMGT/HLA allele API, `https://www.ebi.ac.uk/cgi-bin/ipd/api/allele/{accession}?project=HLA`, documented at `https://www.ebi.ac.uk/ipd/imgt/hla/about/help/api/`. Each record below reports `release_version` 3.66.0 and `release_date` 2026-10-14. The API returned the coding sequence, the genomic sequence, and the protein sequence. Those strings were read from the response. They are not copied into this file because of length. A two-field name is not any one of these sequences.

The earlier allele-list file was release 3.66.0 as well. The API is the current database response on the access date. It identified itself as release 3.66.0.

## Sequences retrieved

| Accession | Current name | Resolution | Sequence status | Sequence version | G group | P group | INSDC accessions in the record | Complete sequence retrieved |
|---|---|---|---|---|---|---|---|---|
| HLA00165 | B*15:02:01:01 | four-field | full gDNA, coding positions 1–1089 | 4 | B*15:02:01G | B*15:02P | includes M75138, M83192, KU319238, OZ121174, OZ255100 | yes, coding, genomic, and protein |
| HLA00174 | B*15:11:01:01 | four-field | full gDNA, coding positions 1–1089 | 3 | B*15:11:01G | B*15:11P | AM085497, D50294, GU812304, L11604, LN877334 | yes |
| HLA00719 | DRB1*07:01:01:01 | four-field | full gDNA, coding end 801 | 4 | DRB1*07:01:01G | DRB1*07:01P | not extracted from the history block | yes |
| HLA00097 | A*31:01:02:01 | four-field | full gDNA, coding end 1098 | 3 | A*31:01:02G | A*31:01P | not extracted | yes |

Previous names in the same records show the resolution history. B*15:02:01:01 was B*1502 before colons were added. DRB1*07:01:01:01 was DRB1*07011, then DRB1*070101, then DRB1*07010101. A*31:01:02:01 was A*31012. A two-field call of *15:02, *07:01, or *31:01 does not select these four-field sequences and does not select their G groups.

B*15:02:01:01 and B*15:11:01:01 are different sequences. Both were retrieved. They are not interchangeable under a shared *15 first field.

Release 3.66.0’s allele list, read in document 35, has many further alleles whose names begin B*15:02, B*15:11, DRB1*07:01, and A*31:01. Those sequences were not retrieved. A*31:01:01:01 was not a line in that list. The sequence retrieved for HLA-A*31:01 is specifically A*31:01:02:01.

## Named in GenomIQ and not retrieved as sequence

Disposition: **partially verified** as names in release 3.66.0 from document 35, **sequence not retrieved** in this pass.

HLA-B, from `data/group9_HLA-B.txt`: the two-field groups *15:02 and *15:11 each contain more alleles than the one four-field sequence above. HLA-A*31:01 likewise. Prose that names other HLA-B alleles, including B*57:01 and B*58:01, was not sequenced. Those two names exist in the allele list as groups (HLA00381 begins B*57:01:01:01, HLA00386 begins B*58:01:01:01). That is a name, not a sequence.

HLA-DRB1, from `data/group2_immune.txt`, two-field tokens whose sequences were not retrieved:

*15:01, *03:01, *04:01, *04:03, *04:05, *11:01, *13:01, *13:02, *01:01, *01:02, *08:01, *08:02, *08:03, *09:01, *10:01, *12:01, *12:02, *14:01, *14:54, *15:02, *16:01, *16:02, and the additional annotation tokens *01:03, *04:02, *04:04, *04:06.

Uncolonized legacy forms in the same file, HLA-DRB1*1101 and DRB1*1501, are the pre-2010 spellings of *11:01 and *15:01. The API history for DRB1*07:01 shows that style of name being replaced by the colon form. The same rule is not a sequence. HLA-B*5701 in the TNF section is the uncolonized form of B*57:01. Its sequence was not retrieved.

Defining amino-acid differences between these alleles were not aligned. The API returns a cigar against the locus reference. Those cigars were present for B*15:11:01:01 and were not interpreted residue by residue.
