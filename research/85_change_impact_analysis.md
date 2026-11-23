# 85. Change-impact analysis

Accessed 23 November 2026. Research only. Seven traces show what would have to be re-examined if a representative knowledge element changed. They are not proposals to make those changes, and they do not apply the unpublished DPYD value or the corrected local labels.

The chain in every trace is the same shape:

changed knowledge → affected relationships → affected phenotype rules → affected clinical interpretations → reports and historical reproducibility.

Two dispositions are used.

**Revalidation.** The inputs or the outputs of a rule change. A later report must be computed again under the new version, or it must keep the old version explicitly. The old report is not overwritten.

**Informational.** The wording around an unchanged rule changes. No phenotype, dose, or validity condition moves. The note is recorded. Dependent calculations are not reopened.

The current interpreter matches stored strings. It will not notice these dependencies until a versioned rule layer exists. A snapshot that does not rewrite live clinical tables, which is the limitation already recorded for this repository, is the right place for history. It is not a substitute for revalidation of a future calculation.

## Trace 1. Allele definition

**Element.** NAT2 core definition after the 11 March 2024 reference switch, which makes c.803 part of allele identity. Local \*6A and \*7B are the tokens that would be affected. This trace also covers the CYP2C19 reference fact that untested sequence is not \*1, because that is the same kind of change: the definition of the reference allele.

**Relationships.** GV-05, AD-06, SV-10. For the CYP2C19 analogue, GV-02 and AD-08.

**Phenotype rules.** PH-05. A diplotype can enter the 2025 rapid, intermediate, poor, or indeterminate map only when the alleles are the CPIC cores. \*1/\*1 and \*4/\*4 are rapid if they are those cores. The local phrase "normal speed" is not a class either before or after the definition change.

**Clinical interpretations.** CI-12. Local isoniazid percentages are already unresolved. A cleaner allele definition does not make those percentages a hydralazine rule. Q-14 stays open.

**Reports.** Any historical NAT2 phenotype that was emitted from a \*6A or \*7B string is bound to the legacy name. It is not restated as \*6 or \*7.

**Disposition.** Revalidation of every NAT2 phenotype and of every recommendation that consumed it. Informational only for a note that says the switch date, if no stored diplotype used the legacy names. In this knowledge base the legacy names are stored, so the disposition is revalidation. The same disposition applies to a future CYP2C19 change that stopped treating untested sites as \*1: every \*1 call that was a default would be revalidated, and a call that named \*1 because those sites were tested would not.

## Trace 2. Functional assignment

**Element.** A change of DPYD c.1129-5923C>G from the published activity 0.5 to 0.75. The July 2026 note describes that change and says the database stays at 0.5 until publication. This trace does not adopt 0.75. It shows the blast radius if a later published guideline did.

**Relationships.** FN-06, SV-04, DF-02. The proxy variant c.1236G>A is not the allele that the note limits the change to. Other variants that share 0.5 are outside the note.

**Phenotype rules.** PH-06. A heterozygote that is now activity score 1.5 would become 1.75 if the allele value changed and the other allele stayed at 1. The published bins that were read are 2, 1 or 1.5, and 0 or 0.5. They do not contain 1.75. The phenotype rule would need its own review. It would not inherit a new bin by arithmetic alone. Compounds that DPWG does not score remain DF-01 even if 0.75 were published. CPIC versus DPWG is a separate conflict.

**Clinical interpretations.** CI-11 and Q-13. Dose percentages in an unpublished draft, including figures cited from an educational handout in document 50, are not part of this trace. A published guideline would still have to be read before a dose changed.

**Reports.** Reports that used score 1.5 for a HapB3 heterozygote would stay 1.5 under the 0.5 assignment. They would be revalidated only against the published successor. They would not be edited in place.

**Disposition.** Revalidation of HapB3-containing activity scores, of the phenotype bins, and of any fluoropyrimidine interpretation that used those scores. Informational for a citation of the July 2026 note that leaves 0.5 in force. The CYP2D6\*41 shift from 0.5 to 0.25 is the comparison case: it is revalidation of the stored value, and it is not a phenotype-bin change for the two diplotypes that were checked, because both values land in the same 2019 class. That smaller trace still revalidates the value record. It does not, by itself, revalidate every CYP2D6 recommendation.

## Trace 3. Phenotype mapping

**Element.** The CYP2C9 map that places \*2/\*2, activity score 1, in intermediate rather than poor. The 2020 phenytoin update is already the current map. The local cell still labels \*2/\*2, \*2/\*3, and \*3/\*3 together as poor.

**Relationships.** PH-01, FN-01, SV-02, CI-03. \*2/\*3 is score 0.5 and \*3/\*3 is score 0. Those two tokens are not part of the mapping change.

**Phenotype rules.** Only the \*2/\*2 token changes class. Neighboring poor-metabolizer tokens stay poor. A cell-level edit that relabeled the whole cell would be a new error.

**Clinical interpretations.** Phenytoin and fluvastatin consume the CYP2C9 phenotype, so an interpretation that treated \*2/\*2 as poor would be revalidated. The warfarin algorithms that were read consume CYP2C9 genotypes and clinical factors, not the word "poor." A phenotype-label change does not, by itself, change a genotype-based coefficient. It does change any sentence that keyed off the poor label. Amitriptyline does not use CYP2C9.

**Reports.** Historical rows that displayed the local poor label for \*2/\*2 remain historical. A new calculation uses intermediate and says which map it used.

**Disposition.** Revalidation of \*2/\*2 phenotype outputs and of drug interpretations that used the poor class for that diplotype. Informational for \*2/\*3 and \*3/\*3, whose class does not move, aside from a note that they shared a cell with the affected token.

The CYP2C19 split of \*1/\*17 (rapid) from \*17/\*17 (ultrarapid) is the same kind of mapping change. It revalidates any recommendation that consumed the combined label, including amitriptyline Table 4. It does not revalidate \*1/\*2, \*1/\*3, or \*2/\*17, which stay intermediate.

## Trace 4. Guideline recommendation

**Element.** A revision of one quoted thiopurine cell, for example the both-intermediate band of 20–50%. The current local file quotes that cell as Moderate. This trace does not invent a replacement band.

**Relationships.** MG-01, CI-02, DF-05, SV-07. CG-01, the TPMT phenotype, is upstream and does not move merely because a dose cell moves.

**Phenotype rules.** None. TPMT normal, intermediate, possible intermediate, poor, and indeterminate stay the phenotype layer. NUDT15 keeps its own phenotype.

**Clinical interpretations.** Only dose cells that the new guideline actually changes. Unread cells of the grid stay unread. A change to the both-intermediate cell does not rewrite the standard-dose cell or the 30–80% cell unless the new table says so. FDA wording that already differs (document 13, C-08) remains a separate unresolved conflict. A guideline revision does not close it.

**Reports.** A report that printed 20–50% stays tied to the quoted version. The next report uses the successor cell only after that cell is read and versioned. Missing NUDT15 still withholds the dose under either version.

**Disposition.** Revalidation of the changed cells and of reports that displayed them. Informational for the TPMT phenotype names, and for thiopurine drugs only if the new table says the interaction remains the same for azathioprine, mercaptopurine, and thioguanine. If the new table split the drugs, that split would be revalidation, not a note.

## Trace 5. Laboratory coverage requirement

**Element.** A requirement that CYP2D6 copy number, \*5 deletion, hybrid identity, and an allele-dropout statement are mandatory before a complete diplotype. Document 63 already states that requirement. This trace asks what changes if an assay's validated scope gains or loses one of those classes.

**Relationships.** LAB-05, LAB-06, LAB-08, AD-01, AD-13, DF-20.

**Phenotype rules.** PH-03. An SNV diplotype whose activity score does not use a duplication can remain computable when the structural classes are declared out of scope, and only if the report says those classes were not tested. The moment the report implies \*1/\*1 with "no \*5" or "no duplication," the missing class blocks the phenotype. xN never becomes ultrarapid because the scope improved in prose. The integer and the allele identity have to be present.

**Clinical interpretations.** Amitriptyline joint cells that need a CYP2D6 phenotype. Codeine, tamoxifen, and metoprolol sentences in the local file are already under Q-09 and DF-29. A coverage change does not settle those wording conflicts. It does decide whether the CYP2D6 phenotype input exists.

**Reports.** A report issued under an assay version that did not claim copy number cannot be re-read as a later assay that does. The sample would need the structural result, or a new test.

**Disposition.** Revalidation of CYP2D6 phenotypes and of every joint rule that consumes them, for samples whose scope changed. Informational for genes with no structural dependency, such as a single-site VKORC1 genotype, unless the same assay version also dropped that site. DPYD activity score 2 is the parallel case: adding or removing one HGVS site from the tested-site list revalidates score 2 and does not revalidate a heterozygote call at a different site that remains covered.

## Trace 6. Co-gene dependency

**Element.** NUDT15 as a required input to a thiopurine dose, and HLA-A\*31:01 as a required input to two carbamazepine rows. Both dependencies already exist. This trace covers a change that added, removed, or narrowed the partner.

**Relationships.** MG-01, MG-03, CI-09, DF-05, DF-06.

**Phenotype rules.** TPMT phenotype rules do not take NUDT15. HLA-B carrier status does not take HLA-A. Removing the partner from the dose table would be a guideline change of the kind in trace 4. Adding a partner where the current positive branch does not use one would revalidate that branch.

**Clinical interpretations.** If a successor thiopurine table still requires both phenotypes, the dose stays blocked without NUDT15. If a successor carbamazepine table required HLA-A even for a positive \*15:02, CI-09 would no longer stand and the positive-only report would be revalidated. The oxcarbazepine row was read without HLA-A. Pulling HLA-A into oxcarbazepine would be a new dependency and would need the oxcarbazepine guideline, which was not re-opened. This trace does not add it.

**Reports.** A historical TPMT phenotype remains a phenotype. A historical dose that assumed NUDT15 normal is not reproducible as a complete interpretation. It is an incomplete interpretation under the rule that was quoted. A historical \*15:02-positive avoidance recommendation is reproducible without HLA-A only while CI-09 matches the version in force.

**Disposition.** Revalidation of the joint outputs. Informational for the single-gene phenotype, unless the successor rule changes the phenotype table itself. ABCG2 on rosuvastatin behaves the same way: a change to the ABCG2 half revalidates that half and leaves a valid SLCO1B1 statement in place when the SLCO1B1 rule did not change.

## Trace 7. Source or annotation version

**Element.** The CPIC allele-function workbooks dated 26 October 2026, the FDA table snapshot of 23 November 2026, and a transcript version such as NM_000110.4 versus NM_000110.3. A new workbook date, a new FDA snapshot, or a new transcript version is the change.

**Relationships.** SV-11, SV-12, LAB-03, and whichever FN or CI row cites the old version.

**Phenotype rules.** A workbook change revalidates the function values that differ and the phenotypes computed from them. Unchanged values are checked and then left. The check is part of revalidation. It is not permission to skip the diff. A transcript-version change revalidates every HGVS allele on that gene. Coordinates and rs accessions are supporting identity. They do not absorb a coding-sequence version change.

**Clinical interpretations.** An FDA snapshot change revalidates interpretations that cited a section. It does not convert section 3 into a safety rule, and it does not close document 13 by being newer. A CPIC guideline version change revalidates the drugs and phenotypes that version names. Genes absent from the new version are an informational note unless a local sentence had cited the old version as if it were current.

**Reports.** Each report names the workbook date, the guideline version, the transcript version, and the assay version it used. A later version produces a later report. The earlier report stays addressable. The empty warfarin recommendation endpoint remains an empty extract under the version that was called. It is not filled because a new snapshot might contain rows that were not retrieved.

**Disposition.** Revalidation wherever the diff touches a function value, an allele definition, a phenotype bin, a cited recommendation, or an HGVS accession. Informational for an access-date stamp, a URL move, a checksum of an unchanged file, and the section-count difference between 176 and 163. That difference is a documentation version fact. It does not move a phenotype.

## What forces revalidation, as a rule

| Change | Revalidation | Informational |
|---|---|---|
| Allele definition or reference allele | Phenotypes and joint rules that used the allele | A definition note for an allele the laboratory did not call |
| Activity or function value | Scores that include the allele, and bins if a boundary is crossed | A second value that leaves the checked diplotypes in the same class, after the value itself is recorded |
| Phenotype bin or class name | Interpretations keyed by the old class | Tokens in the same cell whose class did not change |
| Guideline cell | Reports that displayed that cell | Phenotype names the cell does not redefine |
| Assay scope | Results that implied the gained or lost class | Genes outside the changed scope |
| Co-gene precondition | The joint output | The single-gene phenotype, when the phenotype rule is untouched |
| Workbook, label, or transcript version | The elements the diff changes | Unchanged checksums, access dates, and the 176-versus-163 section note |

A missing input never becomes a normal result inside a revalidation. If the new rule needs a partner, a copy number, or a site the old assay did not test, the new report returns the missing-data state from document 83.

No production file was changed. No trace was applied to a report.
