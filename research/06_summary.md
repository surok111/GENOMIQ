# Deliverable 7 — final research summary

Date of retrieval: 23 November 2026. This is a research summary. It is not a clinical validation and it does not make GenomIQ ready for clinical use.

## Counts

| Item | Number |
|---|---|
| Parser groups | 12 |
| Thematic groups | 9 |
| Gene records | 44 |
| Gene records fully assessed against the local file, the CPIC catalogs, and the FDA associations table | 44 |
| Gene records not assessed | 0 |
| Genes in the CPIC gene table | 22 |
| Genes with at least one actionable CPIC pair | 9 |
| Actionable CPIC drug-gene pairs in the extract | 64 |
| Genes with a retrieved finding that should change or qualify prescribing text | 12 |
| Genes with a current internal conflict already on file and not newly solved | 1 (CYP1A2) |
| Conflict rows written in the gap table | 16 |
| Genes that need a specialist before the related sentence is used or added | 17 |

The 12 genes with a new, source-backed prescribing finding are APOE, PCSK9, CYP2C9, CYP2C19, CYP2D6, SLCO1B1, NAT2, HLA-DRB1, MTHFR, DPYD, HLA-B, and TPMT.

The 17 genes for specialist review are those 12 plus CYP1A2, MTR, HFE, TP53, and VKORC1. VKORC1 is on the list because any future warfarin edit needs review. Its current "use an algorithm, not a fixed percentage" statement agrees with the sources retrieved.

"Fully assessed" has a boundary. DPWG text, EMA labels, PharmVar alleles, gnomAD frequencies, and the individual papers behind the large ClinPGx dumps were not retrieved. Those limits are in `LEDGER.md`. They are not hidden negative results.

## Verified findings

- The knowledge base is 12 authored files, 44 gene records, and 176 sections. Group 9 is four files, not one group of four genes inside a single file.
- Nine genes have CPIC recommendations that are meant to be used clinically. Thirteen other genes appear in the CPIC gene table and are not actionable there. Twenty-two genes are absent from that table.
- The FDA table separates therapeutic-management associations, possible safety or response associations, and pharmacokinetic-only associations. Section 3 says a safety or response effect has not been established. GenomIQ often cites "FDA" without that section.
- Concrete section errors already in local prose include proton-pump inhibitors, escitalopram versus citalopram, metoprolol, and atorvastatin versus simvastatin.
- MTHFR patient-facing text and the Pathogenic label conflict with the ACMG 2013 guideline that was read.
- HLA-B matching covers `*15:02` and does not cover `*57:01` or `*58:01`, which are the abacavir and allopurinol alleles in the sources retrieved.
- TPMT doses that assume normal NUDT15 cannot be completed, because NUDT15 is not a gene record.
- PCSK9 contains a statin dose suggestion that neither CPIC nor the FDA table supports.
- VKORC1 is the clearest current agreement: no fixed percentage, and the CPIC recommendation endpoint returned no warfarin dose rows.

## Hypotheses, not findings

- That DPWG agrees or disagrees with any conflict row.
- That a newer ACMG document reverses the 2013 MTHFR recommendations.
- That the local EMA and HCSC citations in group 5 are still accurate.
- That the July 2026 DPYD activity note and the TPMT PMID 41618934 citation match the current primary documents.
- Any allele definition, frequency, or activity value that was not opened from PharmVar or a guideline allele table.

## Most valuable changes, if later approved

1. Correct MTHFR so the report does not outrun the ACMG testing policy.
2. Store CPIC and FDA as separate statements for CYP2D6, CYP2C19, CYP2C9, and SLCO1B1, especially where FDA section 3 is being cited as a dose.
3. Add matchable HLA-B `*57:01` and `*58:01` records without collapsing their CPIC and FDA wording.
4. Say when NUDT15 was not tested on a TPMT result.
5. Put the PCSK9 dose sentence in quarantine.
6. Add evidence class to the large annotation groups so study rows cannot render as guidelines.

## Implementation sequence

The sequence in `04_roadmap.md` starts with specialist review of MTHFR, then an evidence-class field, then the group 5 wording conflicts, then HLA, TPMT, and DPYD. PharmVar, DPWG, and EMA come after access exists. No step should be coded from this directory without an explicit approval.

## Boundary

This research compared the existing database with primary catalogs and one genetics guideline. It did not prospectively test interpretation, and it did not establish clinical validity or clinical readiness.
