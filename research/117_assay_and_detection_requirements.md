# 117. Assay and detection requirements

Accessed 23 November 2026. Research only. Inclusion of a gene does not mean every clinically relevant variant class is detectable. Document 91 is the method matrix for ordinary short-read exomes and genomes. This document applies that matrix to the domains in documents 110–116. It does not validate a kit, a caller, or a laboratory.

## Status words

Taken from document 91, shortened:

| Status | Meaning |
|---|---|
| Possible on a validated short-read assay | Unique-sequence SNV or small indel inside the stated interval, above the laboratory’s own quality rules. |
| Needs an extra validated method | The SNV VCF is not the observation. |
| Poorly served by short reads | Homology, repeats, or a mitochondrial contig the assay did not analyze. |
| Negative is a claim about the assay | No alternate allele in a VCF is not a normal phenotype and not a gene-negative result. |

ACMG technical standard, Rehder et al., Genetics in Medicine, 29 April 2021, as already used in document 91: exomes target coding sequence plus a short flank and have uneven coverage; genomes are more even and can include mitochondrial sequence only if that analysis is done; CYP2D6, GBA, PMS2, STRC, and HLA are named as loci where long reads are more capable. Complete coverage is not expected.

## Domain requirements

### Pharmacogenetic star alleles and HLA

| Target | Assay that can support the claim | What still fails |
|---|---|---|
| CYP2C9, CYP2C19, DPYD, TPMT, NUDT15, CYP2B6, CYP3A5, CYP4F2 point alleles | Targeted genotype assay that names the alleles on the panel, or a sequencing assay whose interval includes the defining variants. | An unlisted allele is not reference. Activity score 2 or a normal metabolizer requires the allele list. DPYD HapB3 is intronic. An exome that does not target that site cannot see it. |
| CYP2D6 | A method that measures copy number, distinguishes CYP2D6 from CYP2D7 and CYP2D8, and identifies hybrids. | Ordinary exome or genome SNV calls. Document 91 and documents 34 and 42. `*1` meaning “no star called” is not *1. |
| SLCO1B1 and ABCG2 | Phased diplotype for SLCO1B1. rs2231142 genotype for the ABCG2 rosuvastatin rule. | A single 521 genotype. |
| HLA-B and HLA-A | A method that states two-field resolution for the alleles in the rule (*15:02, *57:01, *58:01, *31:01). | Exome sequence of HLA. Ambiguous groups. A negative limited to alleles not on the assay. |
| UGT1A1 *28 | A method that counts the TA repeat. | A SNV caller that reports the flanks and not the repeat length. |
| G6PD | X-linked analysis with a stated policy for heterozygous and mosaic calls. The allele list is not yet in this project. | Treating one captured exon as the whole gene. |
| BCHE | Not specified beyond the FDA metabolizer words. | Any claim that a particular panel covers the relevant alleles. |
| MT-RNR1 m.1555A>G | Mitochondrial sequencing with a stated heteroplasmy floor. | Exome off-target reads. A nuclear-panel “PGx test” that never sequenced chrM. |
| RYR1 and CACNA1S | Coding SNV and indel detection is possible in unique exons when covered. The pathogenic-variant list was not retrieved, so analytical content is not known to be complete. | A gene-level negative. Deep intronic alleles, if any are later shown to matter, are outside a standard exome flank. |
| CFTR ivacaftor variants | Whatever variants the unopened eligibility list contains. Intronic and indel alleles are common in this gene. | Assuming an exome coding interval equals the drug label. |
| VKORC1 rs9923231 | A targeted SNV. The site is upstream. | An exome limited to coding sequence, if the capture does not include the promoter SNP. |
| rs12777823 | A targeted SNV in the CYP2C cluster. | Assigning it to CYP2C9. |

Targeted pharmacogenetic panels are the assay class that matches the current product. They are complete only relative to their allele list. WES and WGS are not automatically better for CYP2D6 or HLA.

### Germline disease sequencing

| Domain | SNV in unique coding sequence | Copy number or structural variant | Negative result |
|---|---|---|---|
| ACMG SF cancer genes other than PMS2 | Possible when the exon is covered. | Large deletions need a CNV caller. EPCAM 3′ deletions, if used later for Lynch, are structural. | Coverage of the interrogated interval. VUS is not a negative and is not reportable as an SF under the table note. |
| PMS2 | Poorly served where PMS2CL homology exists. | Same, and harder. | A short-read call needs a disambiguation method before it is the Lynch relationship. |
| BRCA1 and BRCA2 | Possible for unique-sequence SNVs and small indels. | Large rearrangements are a known part of hereditary breast cancer testing and need a CNV method. The proportion was not re-measured this pass. | Exome-only SNV analysis is not a complete hereditary-breast-cancer test. |
| Cardiomyopathy genes except TTN | Possible for unique exons. | CNV separate. | Gene-negative requires the BED and a difficult-region mask. |
| TTN | Truncating variants only, and TTN is large. A truncating call needs a transcript and an exon model. | Structural variants are not the SF rule that was read. | A missense is not the SF relationship. |
| LDLR | SNVs possible. | Deletions and duplications are part of familial hypercholesterolemia and need a CNV method. Not quantified here. | SNV-only LDLR is not a complete FH test. |
| HBB | HbS and many thalassemia point alleles are SNVs and are possible. | Some beta-thalassemia alleles are deletions. | A sickle-cell solubility test is a different assay and was not reviewed. |
| HBA1 and HBA2 | Point alleles possible and are not the usual disease alleles. | Deletions and triplications need copy-number or gap-PCR methods. This is the main assay. | Two negative SNV calls are not alpha-thalassemia negative. |
| F8 | Some SNVs possible. | The common intron 22 inversion needs a method aimed at that rearrangement. The laboratory protocol was not opened. The class is named so it is not forgotten. | An exome-negative F8 is not hemophilia-negative. |
| F9 | SNVs are the usual class and are possible in unique sequence. | CNV less often the whole story. Not quantified. | Coverage still required. |
| GBA1 | Poorly served by short reads because of GBAP1. ACMG 2021 names GBA. | Recombinant alleles need a specific method. | A mismatched pseudogene base is not automatically pathogenic. |
| G6PD, F8, F9, GLA, OTC, ABCD1 | X-linked. The assay must not drop heterozygous calls or treat hemizygous reference as if ploidy were unknown. | ABCD1 reporting excludes a single heterozygous P/LP. The assay still has to see the allele in hemizygotes. | Sex or karyotype is an input to interpretation, not to the chemistry. |
| Repeat-expansion neurological loci | Not an SNV class. | Needs a dedicated expansion assay. Document 91: an ordinary genome VCF is not that assay. | Absence from a VCF is expected and uninformative. |
| Mitochondrial disease beyond the one PGx variant | Needs chrM analysis and a heteroplasmy threshold. | Deletions are a further class. | Off-target exome reads are not a validation. |

### Somatic and tumor biomarkers

Out of scope for the assay model of this knowledge base. A tumor specimen, an allele fraction, and a companion-diagnostic claim are different inputs. Running a germline caller on a tumor and matching TP53 to the group 8 row would be an assay-category error.

### Newborn-screening and biochemical assays

PAH, BTD, GAA, and the hemoglobin disorders also have biochemical tests. Genotype does not replace the biochemical result where the diagnosis is biochemical, and a screening metabolite does not define the allele. No screening algorithm was opened. The requirement is to keep the assay type on the result.

## What each product mode may assume

| Mode | May support, after validation | Must not assume |
|---|---|---|
| Targeted pharmacogenetic panel | The alleles on its list, for the genes it claims. | Alleles off the list. CYP2D6 copy number unless reported. HLA alleles it does not name. NUDT15 if it only reports TPMT. |
| Targeted disease panel | Genes and variant classes the panel validates, which may include CNV for BRCA or LDLR or PMS2 disambiguation. | That “panel” means the ACMG SF list, or that a panel negative is genome-negative. |
| WES | Unique-sequence coding SNVs and small indels inside the capture, unevenly. | Promoter SNVs such as VKORC1 if not targeted, intronic DPYD HapB3, HLA type, CYP2D6 structure, PMS2, GBA1, alpha-globin deletions, F8 inversion, mtDNA, repeat expansions, even coverage. |
| WGS | More even coding coverage and a chance to see noncoding sequence, plus mtDNA if analyzed. | That homology disappears. CYP2D6, HLA, PMS2, and GBA1 remain hard. Repeats need another pipeline. A lower mean depth can miss what a deep panel would see. |
| HLA typing | Two-field or higher calls for alleles the method resolves, with ambiguity strings. | A sequence match to one IMGT/HLA allele when the method only returned a group. |
| CNV or structural analysis | The resolution the caller validated. Document 91: exon-level events and homologous regions are the weak spot. PCR-free genome CNV is stronger than exome CNV and still not uniform. | A single genome-wide resolution. GSTM1 null as a phenotype rather than a copy number. |
| Mitochondrial analysis | Variants above the stated heteroplasmy limit on a named reference. | Nuclear genes of mitochondrial proteins (SOD2 is the local example) as if they were mtDNA. |

## Metadata every future result needs before a rule may fire

Already specified as types in documents 62 and 65. Applied here:

- assay identifier and version;
- genome build;
- transcript set;
- intervals or allele list actually interrogated;
- copy-number method, yes or no;
- HLA resolution and ambiguity;
- mitochondrial contig analyzed, yes or no, and heteroplasmy floor;
- phase method, or an explicit unphased flag;
- no-call versus reference;
- confirmation policy, or `not_stated`.

A rule that emits “normal metabolizer,” “HLA negative,” “*1/*1,” “no pathogenic variant,” or “not a carrier” without that metadata is using the assay as if it were the gene. Documents 24 and 91 already forbid that. New genes do not relax it.

## Domain-specific forbiddances

- Do not report a CYP2D6 phenotype from an exome VCF that lacks a copy-number and hybrid method.
- Do not report HLA-B*15:02 negative from an exome consensus sequence.
- Do not report alpha-thalassemia negative from HBA1 and HBA2 SNV absence.
- Do not report hemophilia A negative from F8 coding SNVs alone.
- Do not report a TTN secondary finding from a missense.
- Do not report MT-RNR1 from a nuclear panel.
- Do not treat GSTM1 assay failure as null/null.
- Do not treat a tumor TP53 variant as Li-Fraumeni or as the group 8 polymorphism.

These are assay limits. They are not clinical advice about who should be tested.
