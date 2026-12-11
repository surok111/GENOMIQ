# 52. Phenotype inputs and assay requirements

Accessed 23 November 2026. This list is what a later calculator would need. It is not the calculator. A missing partner gene is a missing input. It is not normal function.

## Genes with a formal system

| Gene | Variants or alleles required | Zygosity | Phase | Copy number or structure | Partner gene | Reference | Must be indeterminate or stopped |
|---|---|---|---|---|---|---|---|
| CYP2C9 | Stars with activity values 1, 0.5, or 0. *2, *3, and *5 are defined. Others need the function table | Diploid diplotype | Yes, when more than one variant is present | Not part of the CPIC score | None for the phenotype. Warfarin and phenytoin actions need VKORC1 or HLA-B | CPIC/PharmVar RefSeq used in the workbook | Any allele with no activity value. A test that only types *2 and *3 must not call other decreased-function alleles reference |
| CYP2C19 | Function of each star: increased, normal, decreased, no function, or uncertain | Diploid | Yes. *2/*17 is not *1 plus a count | Not part of the standard map | None for the phenotype | NG_008384.3. *38 is the genomic reference; *1 is also normal | One or two uncertain alleles (*1/*12, *2/*12, *12/*14). Untested sites are not *1 |
| CYP2D6 | Activity value of each star, including 0, 0.25, 0.5, and 1 | Diploid, after structure is known | Yes. The duplicated allele must be identified | Integer count for each allele. Hybrids *13, *36, *61, *63, *68 are structures, not SNVs. *5 is a whole-gene deletion | None | NG_008376.4. Do not use M33388 positions | xN, unknown hybrid, *83, or an unphased duplication. Do not default a missing copy-number assay to two copies or to ultrarapid |
| SLCO1B1 | Full diplotype. rs4149056 plus rs2306283 at minimum for *5 versus *15. *14 for increased function | Diploid | Yes | Not in the 2022 phenotype table | None for the phenotype. Statin action also uses ABCG2 rs2231142 and CYP2C9 | NG_011745.1 | 521 alone. Uncertain alleles follow the possible-decreased or indeterminate rows |
| NAT2 | PharmVar alleles after the c.803 reference switch. *1 and *4 increased. *5, *6, *7 decreased | Diploid | Yes | No | None for the phenotype | NG_012246.1, NM_000015.3 | *6A or *7B until a crosswalk is accepted. Any uncertain allele. A panel missing c.803 cannot separate *1 from *4 or *6 from *34 |
| DPYD | HGVS variants on a named transcript, each with a published activity value | Two alleles. Two variants are presumed in trans only when phase or the CPIC “two lowest” rule is the chosen method | Required when two variants are present if a diplotype is reported | Not a copy-number gene in the tables read | None | NM_000110.4 for current AMP names. The 2017 table used NM_000110.3 | Untested gene. A normal score of 2 only if the sites in the panel were tested and were reference. Do not use 0.75. DPWG would stop, rather than score, two decreased alleles or one decreased plus one no-function allele |
| TPMT | Phased stars. *3A is both *3B and *3C in cis, one allele | Diploid | Yes for *3A | No | None for the TPMT phenotype. Thiopurine recommendation also needs NUDT15 | NG_012137.3 | *9, *12, and other uncertain alleles: possible intermediate or indeterminate, per the 2025 table. Do not call them no function |
| HLA-B | Named allele at a stated resolution. *15:02 is the carrier class in the CPIC citations | Presence of at least one copy | Not a SNP phase problem | The allele is a sequence group, not a copy-number phenotype | HLA-A*31:01 for the carbamazepine table in the local record | IPD-IMGT/HLA release used for sequence, 3.66.0. The clinical rule uses the two-field name | Not tested is not negative. *15:11 is not *15:02. A two-field call is not B*15:02:01:01 |
| VKORC1 | rs9923231, or -1639G>A on a stated strand | Diploid genotype | Single site | No | CYP2C9 for every warfarin algorithm read. Clinical variables for CPIC. DPWG also uses CYP2C9 when both are variant | NC_000016.10 in the CPIC definition workbook. DPWG also accepts c.1173 because of linkage, which was not re-genotyped here | Missing genotype is not C/C. Rare resistance alleles were not given a bin |
| HFE | p.Cys282Tyr and p.His63Asp | Homozygous C282Y is the principal genotype GeneReviews names | Phase for compound heterozygosity | No | Iron studies for clinical, biochemical, or non-penetrant class | NM_000410.4 | Genotype alone does not assign those three clinical phenotypes |
| APOE | rs429358 and rs7412 | Both sites | Required | No | None for the isoform | NM_000041.4, GRCh38 | Unphased double heterozygote. One site missing |

## Partner genes that are not in the 44

| Partner | Used by | Can the current panel calculate the phenotype? | Can it calculate the joint recommendation? |
|---|---|---|---|
| NUDT15 | Thiopurine guideline, separate phenotype table | TPMT phenotype, yes, for diplotypes whose alleles are stored and defined | No. Missing NUDT15 is not normal NUDT15 |
| ABCG2 | Statin guideline, rs2231142 | SLCO1B1 phenotype, only from a real diplotype, which is not stored | No |
| HLA-A | Carbamazepine table with HLA-B*15:02 | HLA-B*15:02 carrier status, as a two-field class, with the assay limits above | No. The combined table needs both carrier results |
| CYP4F2 and rs12777823 | CPIC 2017 warfarin text says the Gage and IWPC algorithms do not include them, and that they are added when known | VKORC1 genotype, yes, as an input | The published algorithms can run without them. They are optional additions, not silent normal alleles |

## Genes with no calculator inputs

NQO1, HLA-DRB1, FUT2, F2, F5, PCSK9, CYP1A2, MCM6/LCT, COMT, MTHFR, AHCY, CBS, CYP1A1, GSTP1, GSTM1, GSTT1, and TP53 have no retrieved phenotype formula. GSTM1 and GSTT1 still need a copy-number assay with a control before a null call is molecularly valid. That call is not a phenotype score.

SOD2, CAT, GPX1, IL6, TNF, NLRP3, CRP, MTHFD1, VDR, GC, LPL, ACTN3, FTO, PPARG, MTR, and MTRR are not given phenotype inputs. GC still needs phased rs7041 and rs4588 if an isoform name is stored.

## Assay quality

Every system above needs a record of what was tested. Coverage that does not include the defining variant is a no-call for that allele, not a normal allele. CYP2D6 SNV tests that cannot see *5, a duplication, or a hybrid must not emit *1/*1. HLA negative means negative for the alleles in the assay. DPYD activity score 2 means the tested sites matched reference, and the report has to list those sites.
