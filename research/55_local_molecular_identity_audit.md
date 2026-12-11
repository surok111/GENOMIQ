# 55. Local molecular-identity audit

Accessed 23 November 2026. Compared with documents 28–43. No allele was renamed. A string is ambiguous when two different molecular results can produce it.

## Star alleles that are usable as written

These names match the allele definitions already recorded, provided the star was assigned by a method that saw the defining variants. The local row does not itself show the chromatogram or the VCF.

| Gene | Tokens | Identity status |
|---|---|---|
| CYP2C9 | *1, *2, *3, *5 | Defined. *3 is clinically no function and biochemically decreased. The local function cell “сниженная” does not say that |
| CYP2C19 | *1, *2, *3, *17 | Defined. *1 and *38 are both normal function. No local row uses *38. Untested sites are not evidence of *1 |
| CYP2D6 | *1, *2, *3, *4, *5 | Defined. *5 is a whole-gene deletion, not an SNV. *4 is rs3892097. The 1846 and 1847 counts are the same variant on different reference coordinates |
| CYP2D6 | *41 | Defined as a haplotype. Activity value is versioned: 0.5 in the 2019 example, 0.25 in the 26 October 2026 function workbook. The haplotype identity does not depend on that value |
| TPMT | *1, *2, *3A, *3B, *3C | *3A is one haplotype carrying both the *3B and *3C variants. It is not a third nucleotide. A local *3A token is unambiguous only if phase was already resolved |
| NAT2 | *1, *4, *5, *6 | Current cores only if they are the PharmVar alleles. The local key-SNP list omits c.803G>A, which the reference switch requires for *4 versus *1 and for *6 versus older names |
| DPYD | *2A, *5, *9A, *13 | Legacy labels of single variants, not multi-variant haplotypes. The rows also give HGVS. Those HGVS strings are the more stable identifiers |
| HLA-B | *15:02 | Two-field group. It is the class used in the CPIC citations. It is not B*15:02:01:01. *15:11 is a different allele and is not a local phenotype row |

## Strings that do not identify one molecular result

| Locator | String | Why it is not unique |
|---|---|---|
| group5:122 | *1/*1xN, *1/*2xN | `xN` has no integer. The duplicated allele is named, which is necessary, and the count is not. Document 42: do not default an unknown count to two copies |
| group5:80 | *1/*17, *17/*17 in one cell | Each diplotype is molecularly defined. The cell is not, because a matcher cannot tell which one was observed |
| group5:212–214 | 521 TT, TC, CC | rs4149056 alone. *5 and *15 both carry 521C. *14 does not. Phase and rs2306283 are absent. A 521 genotype is not a diplotype |
| group5:220–221 | *5/*15 written as equal to 521 CC | The recommendation table asserts an equivalence the genotype table does not have the variants to prove |
| group8:94 | *6A, *7B | Legacy names. Document 36: *6A on the frozen NAT2 page is c.282C>T plus c.590G>A, without c.803. PharmVar *6 is c.590G>A plus c.803G>A after the reference switch. Not the same pair of nucleotides. *7A/*7B versus *7 has the same problem |
| group8:85 | four-SNP panel | c.191, c.341, c.590, c.857. Missing c.803 and c.282. This is the shortcut panel, not a haplotype call |
| group7:107 and group7:151 | Y328C, Tyr/Cys, AA/AG/GG | No cysteine allele at residue 328 was found. p.Tyr328Asp is NM_000687.4:c.982T>G. The local letters A and G do not match that change (T>G). Do not rename Y328C to Y328D |
| group7:159 | 844ins68 | Historical name. ClinVar records NM_000071.2:c.832_833ins68. The current transcript is NM_000071.3 and was not re-mapped. The row does not say whether T833C is on the same allele |
| group4:32–36 | APOE T/T + T/T and the other four | Usable for those five if the header order rs429358 then rs7412 is the plus-strand or the coding letters in document 37. Each of these five has at most one heterozygous site, so phase is determined. E2/E4, which would be heterozygous at both sites, is absent and would be ambiguous |
| group4:59 | C-аллель rs7412 called E2 | Identity error in prose. rs7412 C is the reference allele shared by ε3 and ε4. ε2 is rs7412 T |
| group3:871–873 | rs4588 CC/TT and rs7041 TT/GG/TG | Strand is not stated. GC is on the minus strand. Coding letters and genomic letters are different bases. `TT` is not an allele pair of genomic rs7041 (A/C). The Gc2 label on rs4588 TT + rs7041 GG is not a demonstrated haplotype |
| group8:289–291 | TP53 CC (Pro/Pro) with phenotype Arg/Arg, and GG (Arg/Arg) with phenotype Pro/Pro | The genotype cell and the phenotype cell name opposite amino acids. rs1042522 was not given an HGVS protein call in documents 37–43. The row does not identify which nucleotide is Pro |
| group4:146–148 | F5 CC, CT, TT | rs6025 has three variant alleles in the dbSNP page opened earlier, not only Leiden. The local table does not give HGVS. Plus-strand T can be the Leiden allele because the gene is on the minus strand and the coding change is G>A. That reading was not re-checked against a genotype VCF. The string `T` alone is not the HGVS allele |
| group4:87–89 | F2 GG, GA, AA | Consistent with plus-strand rs1799963 G>A as recorded in document 38. No second variant is in the phenotype table. rs5896 appears only in a drug row |
| group1:162 | CYP1A2 -163C>A | Older position count. Document 38: NM_000761.5:c.-9-154C>A. No star *1F is stored |
| group8:34 | CYP1A1 *2A T/T (3801C) | Legacy *2A is the MspI variant only. The activity cell on the legacy page is blank. *2B needs both variants and phase, which the local allele cell calls “Смешанный” |
| group6:68 | MCM6 -13910C>T | One rs, rs4988235. The European persistence reading is not a universal molecular identity |
| HLA-DRB1 group2:1404 | *07:01 | Two-field group. Sequence not retrieved for this audit. Other DRB1 names in the variant prose are not phenotype rows |
| GSTM1, GSTT1 | null / non-null | Not a breakpoint. Copy number 0, 1, and 2 are different results. A failed PCR without a control is not null |
| VKORC1 | C/C, C/T, T/T | Usable as rs9923231 if C is the reference allele on the strand the assay used. The row also equates T/T with -1639 A/A. That equivalence is the guideline’s description. c.1173, which DPWG accepts because of linkage, is not a local genotype row |
| DPYD HapB3 | c.1129-5923C>G and c.1236G>A | The causal variant and the proxy are not the same nucleotide. The July 2026 note, if it were ever adopted, would apply only to c.1129-5923C>G. Local rows name both. They do not set 0.75 in the genotype table |

## Copy number, phase, and resolution that the strings omit

No local phenotype row contains an integer CYP2D6 copy number, a hybrid name (*13, *36, *61, *63, *68, *83), a phased double-heterozygote APOE genotype, a phased NAT2 diplotype with c.803, or an HLA allele at four-field resolution. Absence of those strings is an input gap, not a negative result.
