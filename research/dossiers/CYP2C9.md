# CYP2C9

Source note: group5.md. Accessed 2026-11-23. Research only. Not an approved change to GenomIQ.

### Current GenomIQ coverage

`data/group5_pharmaco.txt`. Phenotype rows use `*1/*1`, `*1/*2`, `*1/*3`, `*1/*5`, and `*2/*2`, `*2/*3`, `*3/*3`. Drug rows include warfarin, phenytoin, celecoxib, and siponimod.

### External findings

CPIC gene: present. Actionable pairs (`usedforrecommendation` true, not removed): celecoxib, flurbiprofen, fluvastatin, fosphenytoin, ibuprofen, lornoxicam, meloxicam, phenytoin, piroxicam, tenoxicam, warfarin.

Guidelines retrieved:

- `CYP2C9 and NSAIDs`, id 110058, version 70, ClinPGx `PA166251464`, URL `https://www.clinpgx.org/guideline/PA166251464`.
- `CYP2C9, HLA-B and Phenytoin`, id 100412, version 72.
- `CYP2C9, VKORC1, CYP4F2 and Warfarin`, id 100425, version 73, URL `https://www.clinpgx.org/guideline/PA166251465`.
- `SLCO1B1, ABCG2, CYP2C9, and Statins`, id 100426, version 73. Fluvastatin is the CYP2C9 statin in the actionable pair list.

Recommendation rows were downloaded for NSAIDs, phenytoin, and statins. The warfarin guideline record exists, and both `recommendation?guidelineid=eq.100425` and `recommendation_view` filtered on the name Warfarin returned zero rows. CPIC is not serving a fixed warfarin dose table through that API. The GenomIQ VKORC1 file already says the warfarin output is an algorithm.

FDA section 1 examples retrieved the same day: celecoxib, poor metabolizers or `*3` carriers, reduce the starting dose to half of the lowest recommended dose in poor metabolizers; siponimod, do not use in `*3/*3`; warfarin, select the initial dose using clinical and genetic factors and monitor INR; flurbiprofen, use a reduced dose in poor metabolizers. Ibuprofen is in a later section of the same FDA table: poor metabolizers or `*3` carriers, may result in higher systemic concentrations. That is a pharmacokinetic statement, not the celecoxib dose sentence.

### Gap class

Phenytoin, celecoxib, siponimod, and warfarin are present in some form. Missing as sourced CPIC recommendation records: flurbiprofen, ibuprofen, lornoxicam, meloxicam, piroxicam, tenoxicam, fosphenytoin, and fluvastatin. Allele definitions and activity values were not retrieved from PharmVar because the API requires a key. `*5` is named locally; its defining variant was not re-verified. CYP4F2 is part of the warfarin guideline and is not a GenomIQ gene.

### Conflicts

CPIC publishes NSAID recommendations, including ibuprofen. The FDA table places ibuprofen in a pharmacokinetic section and celecoxib in the therapeutic-management section. The difference is the strength and the kind of claim. It should be preserved, not averaged. Siponimod `*3/*3` avoidance is an FDA labeling statement in the retrieved table; this pass did not find a CPIC siponimod pair in the actionable list.

### Limitations

DPWG and EMA were not retrieved. Population frequencies were not retrieved. The empty warfarin recommendation endpoint is an access limitation, not proof that CPIC abandoned the guideline.

### Proposed addition, not approved

Store each CPIC NSAID and phenytoin recommendation with its phenotype, classification, and guideline version. Store FDA siponimod `*3/*3` as a label statement. Do not invent warfarin milligram doses. Do not copy CYP4F2 into CYP2C9.

### Review

Required before any new dose sentence is shown.
