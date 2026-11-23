# 136. Laboratory method compatibility

Accessed 23 November 2026. Research only. A method is compatible with a use case only when the laboratory’s validation covers the variant class the use case requires. The name of the method is not that validation. Documents 62, 63, 86, and 91 are the sources for the limits. This file applies them to the use cases in document 131.

## Methods

| Method | What it can be | What it is not |
|---|---|---|
| Targeted pharmacogenomic panel | A menu of genes and variant classes the laboratory lists | Proof that *1, a deletion, or a negative HLA type was established |
| Targeted disease panel | A menu for a diagnostic indication, if that scope is later accepted | A pharmacogenomic rule, and not a whole-exome negative |
| WES | An assay with capture intervals | Coverage of deep introns, promoters, HLA, CYP2D6 structure, or mtDNA |
| WGS | An assay with genome-wide ambition and its own validated intervals | A solved HLA type, a repeat size, or a complete genome |
| HLA typing | A resolution and an allele menu | A CYP phenotype |
| CNV assay | An integer copy number and a method | A metabolizer class for GSTM1 or GSTT1 |
| Structural-variant assay | Deletion or hybrid evidence | An SNV reread |
| Mitochondrial test | A mitochondrial claim and a heteroplasmy rule | A result from SOD2 |
| Family-based test | Parental genotypes when they exist | A repair for an unvalidated variant class |

## Minimum method and extra testing

| ID | Minimum assay for the primary output | Further testing that may be required | Negative-result rule | What invalidates the interpretation |
|---|---|---|---|---|
| UC-PGX-01 | Targeted panel that includes the CYP2C19 stars being called | A method that sees *17 if rapid or ultrarapid is reported | Untested sites are `not_covered`, not *1 | Collapsed rapid/ultrarapid label. Missing build when HGVS is used |
| UC-PGX-02 | Panel or genotyping assay for CYP2C9 alleles in the equation and for rs9923231 | CYP4F2 or rs12777823 only if that adjustment is claimed | A missing genotype is not *1/*1 or C/C | Missing covariates. Mixing CPIC and DPWG |
| UC-PGX-03 | TPMT star assay with phase for *3A | None for the name | Unphased *3B plus *3C is not *3A | Using the dose file as the phenotype |
| UC-PGX-04 | UC-PGX-03 plus an NUDT15 assay | Both | A missing partner is not normal | Dose from TPMT alone |
| UC-PGX-05 | HLA typing at two-field resolution for *15:02 | HLA-A typing for any row except positive *15:02 avoidance | Negative only for alleles on the menu | Missing HLA-A treated as negative. *15:11 called *15:02 |
| UC-PGX-06 | HLA typing for *15:02 | None on the text that was read | Same negative limit | Importing the carbamazepine both-negative row |
| UC-PGX-07 | HLA typing plus a CYP2C9 assay | History, which is not a second genotype | Untested HLA-B is not the standard-dose fallback | *2/*2 reported as poor under the 2020 map |
| UC-PGX-08 | CYP2D6 assay with integer copy number and CYP2C19 assay that separates *17 genotypes | Structural assay if *5 or a hybrid is possible | *1/*1 without dropout and structural claims is incomplete | xN as ultrarapid. Optional cell treated as Strong |
| UC-PGX-09 | Assay of rs4149056 and rs2306283 with phase | None of ABCG2 or CYP2C9 for these drugs | 521 reference is not a normal-function diplotype | Calling 521 TC decreased or intermediate |
| UC-PGX-10 | UC-PGX-09 plus rs2231142 | The ancestry note is clinical context | Missing ABCG2 is not C/C | One three-gene statin score |
| UC-PGX-11 | UC-PGX-09 plus CYP2C9 | None of ABCG2 | Missing CYP2C9 blocks only that half | Using a CYP2C9 phenotype to invent the SLCO1B1 class |
| UC-PGX-12 | Targeted DPYD assay with a written site list and transcript version | A site outside that list needs another assay before score 2 | An untested site is not reference | 0.75. Averaging CPIC and DPWG. Proxy SNP in place of the causal base |
| UC-PGX-13 | Star assay plus, before a complete call, deletion, copy number, and dropout | Structural assay for hybrids | Failed SNV is not *5. Unknown N is not 2 | xN. Local *1/*41 intermediate label |
| UC-PGX-14 | Same as UC-PGX-13 | None that fixes the evidence conflict | Same | A drug sentence from Q-09 |
| UC-PGX-15 | Phased NAT2 assay including c.803 | A crosswalk if the laboratory reports *6A or *7B | Legacy name is not the core | Ultra-slow or normal as a class |
| UC-PGX-16 | HLA typing that includes *57:01 | Not satisfied by a *15:02-only assay | *15:02 negative is not *57:01 negative | Matching the *15:02 row to abacavir |
| UC-PGX-17 | HLA typing that includes *58:01 | Same separation | Same | Matching *15:02 to allopurinol |
| UC-PGX-18 | Both APOE SNPs, phased when both are heterozygous | None for the isoform | One missing site is not an isoform | Line 59. E2/E4 guessed |
| UC-PGX-19 | UC-PGX-18 | The label, which is evidence rather than another assay | The isoform is not the label | Extending ε4/ε4 wording to other isoforms |
| UC-PGX-20 | Same assay as UC-PGX-01 | Drug-specific evidence, not a second gene | Same *1 rule | One dose for three PPIs |
| UC-PGX-21 | Site assay with HGVS for the allele being claimed | The other gene is not required | F5 T is not a negative or a positive Leiden call | A summed score. The contraceptive alert as a rule |
| UC-PGX-22 | No assay is indicated for this objective | A second folate gene is not indicated | A missing MTHFR result is not a normal thrombophilia workup | Using the genotype as a thrombophilia test |
| UC-DX-01 through UC-DX-07 | The WES or WGS assay whose validated intervals cover the variant class under review | Confirmatory testing is the laboratory’s policy. Document 89 does not supply it | A site outside the intervals is `not_covered`. An empty candidate list is inconclusive | Calling the method name a complete genome. Using frequency as benign or pathogenic |
| UC-DX-08 | The proband assay plus parental assays | Phase from reads can sometimes replace parents for a specific pair of sites. It is a method, not an assumption | A missing parent blocks de novo and trans | Treating a trio as proof the variant class was validated |
| UC-DX-09 | A CNV or structural caller the laboratory has validated | Orthogonal confirmation when the laboratory’s policy requires it | Missing reads are not a deletion | Using GSTM1 null labels or CYP2D6 xN as this result |
| UC-DX-10 | A mitochondrial assay | WGS only if the laboratory claims mtDNA | WES is not this assay by default | Reading SOD2 as a mitochondrial variant |

## Detection limits that cut across methods

Short-read WES and short-read WGS both leave CYP2D6, HLA, and homologous loci difficult unless a dedicated caller is named. Document 91 adds GBA, PMS2, and STRC from the 2021 constitutional standard as further difficult loci. Those three genes are not in the 44 and are not given interpretations here.

Repeat expansions are outside every current use case. A panel, an exome, and a short-read genome do not become compatible with a repeat use case by being large.

A targeted pharmacogenomic panel can satisfy UC-PGX-13 or UC-PGX-05 when it claims copy number or HLA resolution. A genome that does not claim them cannot. Compatibility follows the claim, not the breadth of the sequence.

## Conditions that invalidate a negative

A negative gene, a *1 allele, an HLA-negative row, a DPYD activity score of 2, and a “no candidate” diagnostic draft are invalidated when any of these is true:

- The gene or class was not on `test_scope`.
- The site was outside `regions_interrogated` or inside a known gap.
- The filter or depth rule of that assay failed, or no rule was supplied.
- Allele dropout was not addressed for CYP2D6 or HLA.
- Copy number or a structural allele was required and was not measured.
- Phase was required and was not measured.
- The build or transcript was unnamed.
- For a diagnostic draft, the list was empty. Emptiness is an inconclusive result, not a negative genome.

No production file was changed.
