# Group 9 dossiers — guideline pharmacogenes added as separate files

Accessed 2026-11-23. These four files are closer to CPIC than groups 1–8. The important gaps are missing alleles, missing co-genes, and places where FDA and CPIC do not use the same drug list.

## DPYD

### Current GenomIQ coverage

`data/group9_DPYD.txt`. Activity-score phenotypes for normal, intermediate, and poor function, with HGVS examples including `c.1905+1G>A` (`*2A`), `c.1679T>G` (`*13`), `c.85T>C` (`*9A`), HapB3, and homozygous poor-function combinations. Drugs in the pharmacogenomic table: capecitabine, fluorouracil, tegafur. Five recommendation bullets. The interpreter can expand `*2A/*2A` to `c.[1905+1G>A];[1905+1G>A]`.

### External findings

CPIC pairs: capecitabine and fluorouracil are level A and used for recommendations. A third pair is level C and is not a recommendation; the drug list identifies the actionable drugs as capecitabine and fluorouracil, which matches the local statement that tegafur is not an actionable CPIC pair.

Guideline `DPYD and Fluoropyrimidines`, id 100419, version 73, ClinPGx `PA166251462`, URL `https://www.clinpgx.org/guideline/PA166251462`. Ten unique recommendation rows were downloaded, classifications Strong and Moderate, drugs capecitabine and fluorouracil only.

FDA section 1: capecitabine, partial or complete DPD deficiency, avoid use in complete deficiency, no dose has proven safe in complete deficiency, individualize partial deficiency. Fluorouracil, partial or complete deficiency, no dose has proven safe in complete deficiency, and the retrieved sentence says insufficient data to recommend a dose in partial deficiency. Flucytosine, complete DPD deficiency, do not use. Flucytosine is not in the GenomIQ DPYD drug table.

PharmVar allele definitions were not retrieved.

### Gap class

The main CPIC fluoropyrimidine structure is present. Flucytosine is missing. Full allele tables, including alleles whose activity value changed between guideline versions, are not stored as versioned allele records. The local file already notes a July 2026 activity-value issue for one allele; that note was not re-derived from CPIC in this pass and should stay marked as a local note until the allele table is re-downloaded.

### Conflicts

FDA fluorouracil text in the retrieved table says insufficient data to recommend a partial-deficiency dose. CPIC does publish activity-score dose reductions and uses Strong or Moderate classifications. That is a real difference in recommendation content. Tegafur is local and level C, not an actionable CPIC pair. Do not present tegafur as if it had the capecitabine recommendation.

### Limitations

DPWG fluoropyrimidine recommendations were not retrieved. EMA product information was not retrieved. Allele frequencies were not retrieved. Rare alleles not in the three local examples can be misread as normal if the test does not cover them; that limitation belongs in the report and was not given a population percentage here.

### Proposed addition, not approved

Add the FDA flucytosine contraindication as an FDA statement. Store CPIC and FDA fluorouracil partial-deficiency positions side by side. Do not add tegafur dose text.

### Review

Required. Fluoropyrimidine toxicity is life-threatening, and the FDA/CPIC dose difference must be resolved by a clinician, not by this research file.

## HLA-B

### Current GenomIQ coverage

`data/group9_HLA-B.txt`. Genotype rows distinguish `*15:02` from negative combinations with HLA-A `*31:01`, and from a row about continued use after three months. Drugs: carbamazepine, oxcarbazepine, phenytoin, lamotrigine. The file already says other level A pairs exist for abacavir, allopurinol, phenytoin, and fosphenytoin and that they concern other alleles.

### External findings

Actionable CPIC drugs: abacavir, allopurinol, carbamazepine, fosphenytoin, oxcarbazepine, phenytoin.

Guidelines:

- Carbamazepine and oxcarbazepine, with HLA-A, id 100423, version 72, `https://www.clinpgx.org/guideline/PA166251448`.
- Abacavir, id 100421, version 72, `https://www.clinpgx.org/guideline/PA166251444`. Downloaded recommendations: one Strong row to use standard dosing, and one Strong row, "Abacavir is not recommended."
- Allopurinol, id 100422, version 72, `https://www.clinpgx.org/guideline/PA166251446`. Downloaded recommendations: one Strong row for standard dosing, and one Strong row, "Allopurinol is contraindicated."
- Phenytoin is also in the CYP2C9 / HLA-B guideline.

The downloaded abacavir and allopurinol rows did not include the phenotype string in the compact print. The alleles are the established CPIC alleles for those two drugs, and the local file already names them: `*57:01` for abacavir and the allopurinol allele is `*58:01`. This pass confirms the recommendation sentences and the guideline URLs. It does not paste a phenotype field that was empty in the compact extract. The FDA table does name the alleles:

- Section 1: abacavir, HLA-B `*57:01` positive, do not use.
- Section 1: carbamazepine, `*15:02` positive, avoid use unless potential benefits outweigh risks.
- Section 1: fosphenytoin and phenytoin, `*15:02` positive, consider avoiding them as alternatives to carbamazepine.
- Section 1: lamotrigine, `*15:02` positive, weigh risks and benefits.
- Section 2: allopurinol, `*58:01` positive, higher risk of severe skin reactions. The FDA section 2 sentence does not say "contraindicated."
- Section 2: oxcarbazepine, `*15:02` positive, higher risk of severe skin reactions.
- Section 2: pazopanib, `*57:01`, possible liver-enzyme elevation, monitor regardless of genotype. Pazopanib is not in the local HLA-B drug table.

CPIC carbamazepine recommendations were downloaded for carbamazepine and oxcarbazepine only. Lamotrigine is not in that CPIC drug list.

### Gap class

`*15:02` is matched. `*57:01` and `*58:01` are named in prose and are absent as genotype rows, so a positive result for those alleles will not match a recommendation. HLA-A `*31:01` is mentioned and HLA-A is not a gene record. Negative predictive value depends on the typing method and the population. That limitation is not quantified here.

### Conflicts

Allopurinol: CPIC Strong "contraindicated" versus FDA section 2 "higher adverse reaction risk," without the word contraindicated in the retrieved table. Carbamazepine: CPIC avoidance for a naive `*15:02` carrier versus the FDA wording "avoid use unless potential benefits outweigh risks." Oxcarbazepine is a CPIC Strong drug in the downloaded set and an FDA section 2 row. Lamotrigine is FDA, not in the CPIC carbamazepine recommendation extract. These are scope and strength differences. They need review before one sentence replaces another.

### Limitations

Allele ambiguity strings and two-field versus four-field resolution were not modeled. DPWG was not retrieved. A negative `*15:02` test does not exclude `*57:01` or `*58:01`.

### Proposed addition, not approved

Add separate genotype records for `*57:01` and `*58:01`, each with CPIC and FDA statements stored separately. Keep lamotrigine and pazopanib as FDA statements. Do not copy the carbamazepine "do not use" sentence onto lamotrigine.

### Review

Required. Severe cutaneous reactions and abacavir hypersensitivity are the clinical harms.

## TPMT

### Current GenomIQ coverage

`data/group9_TPMT.txt`. Diplotypes `*1/*1`; intermediate examples `*1/*2`, `*1/*3A`, `*1/*3B`, `*1/*3C`; poor examples including `*3A/*3A`. A possible-intermediate row is described. Azathioprine doses are tied to NUDT15 normal metabolizer status: standard dose, 30–80 percent, alternative drug, and 20–50 percent when both genes are intermediate. Drugs: azathioprine, mercaptopurine, thioguanine. The file cites CPIC and PMID 41618934 for the 2025/2026 guideline and a May 2026 clarification that one no-function allele plus one decreased-function allele is intermediate, not possible intermediate, with the same recommendation.

### External findings

Three actionable CPIC pairs, all level A: azathioprine, mercaptopurine, thioguanine. Guideline `TPMT, NUDT15 and Thiopurines`, id 100428, version 72, ClinPGx `PA166251442`, URL `https://www.clinpgx.org/guideline/PA166251442`. One hundred five unique recommendation rows were downloaded, classifications Strong and Moderate. NUDT15 is a co-gene and is not a GenomIQ gene record.

FDA section 1: azathioprine, mercaptopurine, and thioguanine, each with TPMT and/or NUDT15. Poor metabolizers: consider alternative therapy for azathioprine, and the mercaptopurine and thioguanine rows say poor metabolizers generally tolerate 10 percent or less of the recommended dosage. Intermediate metabolizers: dose reduction. Intermediate status for both genes may need a larger reduction. The FDA text says to use the labeling for specific doses.

This pass did not re-open PMID 41618934, so the local citation is recorded as a local citation rather than reconfirmed. The CPIC API guideline version retrieved today is 72.

### Gap class

TPMT diplotypes and the NUDT15 interaction are the strongest thiopurine content in the database. NUDT15 itself cannot be interpreted because it has no gene record. Defining variants for `*2`, `*3A`, `*3B`, and `*3C` are not stored. Possible-intermediate versus intermediate needs the May 2026 note checked against the downloaded recommendation phenotypes before the old term is deleted.

### Conflicts

The local 30–80 percent and 20–50 percent bands are more specific than the FDA table, which points to the label. That is a guideline-versus-label difference, not automatically an error. It should remain source-specific. A report that shows a TPMT dose while NUDT15 is unknown can overstate precision. CPIC recommendations in the download are phenotype combinations of both genes.

### Limitations

DPWG thiopurine text was not retrieved. Allele frequencies, especially alleles other than `*3A` outside European-ancestry panels, were not retrieved. A test that reports only `*3A` will miss `*3B` and `*3C`.

### Proposed addition, not approved

Add NUDT15 as a linked gene only after its own dossier and allele definitions exist. Until then, every TPMT recommendation that assumes normal NUDT15 should say that the second gene was not tested. Store FDA and CPIC dose language separately.

### Review

Required. Myelosuppression is the harm, and the two-gene assumption is easy to miss.

## VKORC1

### Current GenomIQ coverage

`data/group9_VKORC1.txt`. Genotypes `C/C`, `C/T`, `T/T` for rs9923231. The phenotype text identifies T/T with the −1639 A/A sensitivity genotype used in the warfarin guideline. Recommendations say to calculate the dose with a published algorithm that includes VKORC1 −1639G>A and CYP2C9 `*2` and `*3`, and to consider another anticoagulant when A/A coincides with a CYP2C9 poor-metabolizer genotype. Drugs: warfarin, acenocoumarol, phenprocoumon. The file states that a fixed VKORC1-only percentage was not the CPIC recommendation.

### External findings

One actionable CPIC pair: warfarin, level A. Guideline `CYP2C9, VKORC1, CYP4F2 and Warfarin`, id 100425, version 73, URL `https://www.clinpgx.org/guideline/PA166251465`. The recommendation endpoint returned zero rows for this guideline on 2026-11-23. Absence of rows agrees with an algorithm-style guideline and does not supply new milligram doses.

FDA section 1: warfarin / VKORC1 / −1639G>A variant carriers, alters dosage requirements, select the initial dose using clinical and genetic factors, monitor and adjust by INR. Separate FDA rows cover warfarin / CYP2C9 and warfarin / CYP4F2 p.Val433Met. CYP4F2 is not a GenomIQ gene. Acenocoumarol and phenprocoumon were not rows in the FDA table extract searched for this gene.

### Gap class

The rs9923231 genotype and the algorithm warning are present and match the empty CPIC dose table. CYP4F2 is missing. The optional 5–10 percent CYP4F2 adjustment that older warfarin text has used was not re-downloaded, because the recommendation endpoint was empty. It must not be copied in from memory. Acenocoumarol and phenprocoumon need their own CPIC or label citations; they are not in the warfarin FDA rows retrieved.

### Conflicts

No conflict was found between the local algorithm statement and the FDA "select the initial dose using clinical and genetic factors" sentence. A conflict would be created by a fixed percentage. CYP2C9 and VKORC1 must stay a joint interpretation. A VKORC1 result alone does not complete the CPIC warfarin guideline.

### Limitations

Gage and IWPC equations were not re-copied. They have different inputs and different ancestry limitations. The CPIC guideline text that tells which equation applies to which ancestry group was not re-read in this pass beyond the local file's existing statement. That ancestry rule should be re-verified from `PA166251465` before it is treated as settled. PharmVar was not required for a single upstream SNP, but the haplotype name −1639G>A versus rs9923231 should stay explicitly linked, as the local file already does.

### Proposed addition, not approved

Keep the algorithm statement. Add the FDA CYP4F2 row as a missing-gene limitation, not as a dose. Do not add acenocoumarol or phenprocoumon doses until a source row is stored. Re-read the ancestry paragraph from the guideline page before the next edit.

### Review

Required for any change to warfarin output. Not required to keep the current "use an algorithm, not a fixed percentage" statement, which is consistent with the sources retrieved.
