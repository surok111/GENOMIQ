# VKORC1

Source note: group9.md. Accessed 2026-11-23. Research only. Not an approved change to GenomIQ.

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
