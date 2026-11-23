# 30. Allele-definition gaps

Date: 23 November 2026.

The knowledge base names alleles. It does not define them. Every gap below is about definition, not about a prescribing sentence. Document 20 still governs those sentences.

## Absent from every record

- Reference sequence accession and version (NG, NM, NP) as a field.
- Genome build and coordinate as a field.
- Suballele identifiers.
- A structured list of defining variants for a named star allele.
- CPIC activity value stored separately from a phenotype word.
- Biochemical function stored separately from clinical function.
- Copy-number integer and which haplotype is copied.
- HLA sequence, resolution field, and expression suffix.
- Phase for two-SNP haplotypes (APOE, NAT2, SLCO1B1 `*15`, TPMT `*3A`, MTHFR compound genotypes).

## Conflicts and incomplete names

1. **CYP2C19 `*1` is not the reference row.** The CPIC definition sheet’s filled reference is `*38`. `*1` carries 80161A>G (rs3758581, p.I331V) relative to `*38`. Both `*1` and `*38` are clinical Normal function. GenomIQ does not mention `*38`.

2. **CYP2C9 `*3` biochemical versus clinical function.** Biochemical status Decreased function, clinical status No function, activity 0.0. The local file has a star and a phenotype label, not these two columns.

3. **SLCO1B1 `*15` and `*23`.** Biochemical Decreased function, clinical No function. `*5` is clinical No function and is only rs4149056. The local tables sometimes treat 521C as one state and sometimes name `*5` and `*15`. The extra variant in `*15` (rs2306283) is not required by every local row.

4. **CYP2D6 `*5`.** Function workbook: no function, activity 0.0. Definition grid: no nucleotide difference. Breakpoints were not in the sheet. The structural allele is functionally assigned and molecularly incomplete in the file that was read.

5. **CYP2D6 `*4` numbering.** Workbook core variant 1847G>A, rs3892097. Legacy literature often says 1846G>A. PharmVar’s numbering note was not opened. Unresolved.

6. **CYP2D6 copy number.** Local `*1xN` and `*2xN` do not match workbook rows `*1x2`, `*1x≥3`, `*2x2`, and `*2x≥3`, which have different activity values. Hybrids in the same workbook are absent from GenomIQ.

7. **NAT2 `*6A` and `*7B`.** No rows by those names. CPIC `*6` is 590G>A plus 803G>A. CPIC `*7` is 857G>A plus 803G>A. Legacy haplotypes often include more SNPs. The names are not equated in this audit.

8. **NAT2 `*4` versus `*1`.** Both are increased function. `*4` is 803G>A relative to `*1`. A sentence that calls `*4` the reference allele does not match the workbook’s reference row.

9. **DPYD `*7` and `*8`.** Not found as function-sheet row names. Definition unresolved.

10. **DPYD HapB3 activity.** Local file mentions 0.75 in a July 2026 note. The 26 October 2026 function row for c.1129-5923C>G and for the HapB3 pair shows activity 0.5 and decreased function. Both statements stand. Specialist review if a single activity value is required.

11. **TPMT `*9` and `*12`.** Clinical function Uncertain, evidence Inadequate. They are not no-function alleles in this workbook. Local annotations list them beside no-function stars.

12. **VKORC1 has no function workbook.** HTTP 404. The definition is rs9923231 C versus T on NG_011564.1. Stars in that source file are CYP2C9 alleles, which the file already distinguishes.

13. **HLA-B `*15:02` and HLA-DRB1 `*07:01`.** Official system is IPD-IMGT/HLA. The allele page that was requested did not contain the allele string. Sequence definition is missing from this audit, not declared absent from IPD.

14. **CYP1A1 stars and NQO1, GPX1, SOD2 local stars.** No CPIC definition workbook (CYP1A1 HTTP 404; the others are not PharmVar genes in the files that returned 200). Local `*2` tokens have no retrieved defining variant.

15. **CYP1A2 rs762551.** Confirmed as a CYP1A2 dbSNP record. No star definition was retrieved. The local AC phenotype contradiction (document 20, question 11) is a phenotype problem, not an allele-definition problem. It stays unresolved.

16. **GC isoforms and APOE isoforms.** Named in the knowledge base. The external haplotype or isoform definition was not opened. Phase is not stored.

17. **Single-variant genes.** The rs id was confirmed for the anchors in document 31. HGVS, transcript version, and reference allele were not returned by the esummary call. dbSNP’s blended clinical-significance strings conflict and are not function assignments.

18. **MTHFR, AHCY, CBS nicknames.** C677T is not stored with rs1801133 in the genotype row. Y328C and 844ins68 were not resolved to an rs id here.

19. **GSTM1 and GSTT1 null.** Gene-content alleles without a retrieved breakpoint or assay definition.

20. **Co-gene tables exist outside the 44 records.** NUDT15, ABCG2, and CYP4F2 have CPIC definition workbooks. GenomIQ has no allele entity for them. That is a coverage gap for multi-gene rules, not a finding that those alleles are undefined in CPIC.

## What is not a gap

- A missing rs id on an allele that already has an HGVS core variant in the CPIC sheet. The sheet sometimes leaves an rs cell blank. The allele row still exists.
- Extra alleles in the CPIC workbooks that GenomIQ never mentions. They are outside the current names. They show that the local star lists are samples, not catalogs.
- OMIM numbers that a star search accidentally matches. They are not alleles.

## Specialist review

Needed before anyone equates names or picks one activity value:

- NAT2 legacy names versus CPIC `*5`, `*6`, and `*7`.
- DPYD HapB3 0.5 versus the local 0.75 note.
- CYP2D6 `*4` position 1846 versus 1847, after the PharmVar note is opened.
- Whether local CYP2C19 `*1` should be described as carrying p.I331V relative to `*38`.
