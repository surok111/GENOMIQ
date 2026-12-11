# Group 5 dossiers — drug-metabolizing enzymes and a transporter

Accessed 2026-11-23. This is the group where CPIC guidelines and the FDA associations table apply directly. Several local sentences are stronger or broader than the source retrieved for that drug.

CPIC recommendation text below is quoted from `research/sources/cpic_recommendations_unique.json`, downloaded 2026-11-23 from `https://api.cpicpgx.org/v1/recommendation_view`. The tricyclic-antidepressant download stopped at the API page limit of 500 rows, so that one guideline is incomplete in the local extract.

## CYP2C9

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

## CYP2C19

### Current GenomIQ coverage

Phenotypes for `*1/*1`, intermediate examples `*1/*2`, `*1/*3`, `*2/*17`, poor examples `*2/*2`, `*2/*3`, `*3/*3`, and rapid examples `*1/*17`, `*17/*17`. Drug text includes clopidogrel, citalopram, escitalopram, voriconazole, proton-pump inhibitors, and several FDA-labeled drugs such as mavacamten, abrocitinib, clobazam, belzutifan, flibanserin, and brivaracetam. The proton-pump inhibitor row says poor metabolizers should have a dose reduction and cites CPIC and FDA.

### External findings

Actionable CPIC drugs: amitriptyline, citalopram, clomipramine, clopidogrel, dexlansoprazole, doxepin, escitalopram, imipramine, lansoprazole, omeprazole, pantoprazole, sertraline, trimipramine, voriconazole.

Guideline records: clopidogrel id 100411 version 72; proton-pump inhibitors id 110076 version 69; voriconazole id 100410 version 72; plus the shared tricyclic and SSRI guidelines with CYP2D6.

Downloaded recommendation classifications include Strong, Moderate, Optional, and No Recommendation. Proton-pump inhibitor rows are not uniformly Strong.

FDA section 1, retrieved 2026-11-23: clopidogrel, intermediate or poor metabolizers, lower active metabolite, consider another P2Y12 inhibitor; citalopram, poor metabolizers, maximum recommended dose 20 mg. Pantoprazole is also section 1: higher concentrations; consider a dose reduction in children who are poor metabolizers; no dose adjustment for adult intermediate or poor metabolizers. Section 3 is headed as pharmacokinetic only, and it says the impact on safety or response has not been established. Omeprazole, lansoprazole, dexlansoprazole, and escitalopram are in that section. Mavacamten is section 2: the titration schedule already accounts for CYP2C19, so a genotype-based adjustment is not necessary.

### Gap class

Major CPIC drugs are named. The local PPI sentence does not preserve the adult pantoprazole FDA statement or the CPIC classification split. Tricyclic and SSRI recommendations are only partly represented. Allele definitions and the `*17` increased-function assignment were not re-downloaded from PharmVar.

### Conflicts

Local "reduce the PPI dose" in poor metabolizers, cited to CPIC and FDA, versus three different FDA placements. Pantoprazole section 1 says no adult dose adjustment. Omeprazole, lansoprazole, and dexlansoprazole are section 3, where FDA says a safety or response effect has not been established. Escitalopram is also section 3, while citalopram is section 1 and has a 20 mg maximum for poor metabolizers. Mavacamten: a local dose number versus the FDA section 2 statement that genotype-based adjustment is not necessary because titration already accounts for it. These need human review before either sentence is preferred.

### Limitations

DPWG was not retrieved. CPIC and DPWG have historically differed for some CYP2C19 drugs; that comparison is explicitly not done. The tricyclic extract is page-limited.

### Proposed addition, not approved

Replace the single PPI dose sentence with drug-specific, population-specific, source-specific statements. Keep FDA drugs that are not in CPIC, such as abrocitinib and clobazam, labeled as FDA rather than CPIC.

### Review

Required.

## CYP2D6

### Current GenomIQ coverage

Phenotypes NM, IM, PM, UM with example diplotypes including `*4`, `*5`, `*10` is not in the short table, `*41`, and duplications `*1/*1xN`. The PM row says high toxicity risk for aripiprazole, atomoxetine, and metoprolol; codeine does not work; thioridazine is contraindicated. The UM row says codeine and tramadol are contraindicated and eliglustat is ineffective. A long drug table cites FDA, CPIC, EMA, and HCSC for many drugs. Tamoxifen IM/PM is described as reduced efficacy and a higher risk of breast-cancer recurrence.

### External findings

Actionable CPIC drugs from the pair table: amitriptyline, atomoxetine, clomipramine, codeine, desipramine, doxepin, fluvoxamine, hydrocodone, imipramine, metoprolol, nortriptyline, ondansetron, paroxetine, tamoxifen, tramadol, trimipramine, tropisetron, venlafaxine, vortioxetine.

Tamoxifen recommendations downloaded 2026-11-23, guideline `CYP2D6 and Tamoxifen`:

- Normal metabolizer, Strong: avoid moderate and strong CYP2D6 inhibitors; standard tamoxifen 20 mg/day.
- Ultrarapid metabolizer, Strong: the same standard-dosing sentence.
- Intermediate metabolizer: both an Optional row and a Moderate row are in the extract. The visible text says to consider an aromatase inhibitor, or an aromatase inhibitor with ovarian suppression, because those approaches are superior to tamoxifen regardless of CYP2D6 genotype (PMID 26211827).
- Poor metabolizer, Strong: recommend that alternative hormonal therapy.
- Indeterminate: no recommendation.

FDA associations table: tamoxifen, intermediate or poor metabolizers, lower active metabolite, and the impact on efficacy is not well established. Codeine ultrarapid metabolizers are in section 1, including contraindication in children under 12. Codeine poor metabolizers are in section 2, reduced efficacy. Atomoxetine poor metabolizers are in section 1. Eliglustat and thioridazine dose or contraindication sentences in the local table were not re-read from the current drug labels in this pass.

Ondansetron and tropisetron have a CPIC guideline and downloaded recommendations. Hydrocodone is an actionable pair. Neither is the center of the local genotype table.

Metoprolol recommendations from `CYP2D6 and Beta-Blockers`, downloaded the same day: normal metabolizer, Strong, standard dosing; intermediate, Moderate, standard dosing; poor metabolizer, Moderate, start at the lowest recommended dose, titrate to effect, monitor more closely for bradycardia, or consider another beta-blocker; ultrarapid, no recommendation because evidence of diminished effectiveness is insufficient. In the FDA table, metoprolol is section 3: poor metabolizers may have higher concentrations, and the section introduction says a safety or response effect has not been established. The local file cites FDA for a metoprolol dose reduction. That citation does not match section 3.

PharmVar current allele definitions were not retrieved. The public legacy page `https://www.pharmvar.org/htdocs/cyp2d6.htm` was fetched and is the archived nomenclature page. Its header still numbers alleles against M33388 and warns about sequencing errors. It is not an acceptable current allele catalog. The live PharmVar API requires a key and was not called.

### Gap class

Activity scores, hybrid alleles, tandem arrangements, and suballeles are missing. That is the main interpretation gap. Ondansetron, tropisetron, and hydrocodone recommendations are missing as structured records. Copy-number interpretation is named only by `xN`.

### Conflicts

Tamoxifen: local recurrence wording versus the FDA sentence that efficacy impact is not well established versus CPIC, which recommends alternative hormonal therapy for poor metabolizers and uses a weaker classification for at least one intermediate row. All three positions should stay visible. CPIC opioid recommendations and FDA codeine wording also need a line-by-line check before the local word "contraindicated" is applied to every age and every opioid.

### Limitations

DPWG not retrieved. EMA labels not retrieved. More than 100 alleles cannot be listed without PharmVar. The local claim of "25 percent of all drugs" was not re-verified.

### Proposed addition, not approved

Add CPIC activity-score phenotypes and the missing CPIC drugs as separate sourced recommendations. Correct the tamoxifen display so FDA and CPIC are not merged into one recurrence sentence. Defer allele sequences until PharmVar is available.

### Review

Required. This is the highest-priority gene in the database.

## CYP1A2

### Current GenomIQ coverage

rs762551. Section 4.2 calls `AC` and `CC` slow metabolizers. The genotype table calls `AC` intermediate and `CC` slow. Drug rows include caffeine, clozapine, olanzapine, carbamazepine, and deferasirox. An internal note already says the annotations are level 3 and that CYP1A2 is not a CPIC gene. See `docs/CYP1A2_RS762551_PHENOTYPE_REVIEW.md`, which records the contradiction and does not authorize an edit.

### External findings

CYP1A2 is absent from the CPIC gene table retrieved 2026-11-23. No CPIC pair and no CPIC guideline. This pass did not find a CYP1A2 row in the FDA associations table. No new paper was found that assigns `AC` to slow versus intermediate. The pending review still stands.

### Gap class

The contradiction is confirmed and still unresolved. Inducibility by smoking is mentioned locally and was not re-sourced.

### Conflicts

Internal phenotype labels. No CPIC position exists to break the tie.

### Limitations

DPWG is cited in the local file and was not re-downloaded.

### Proposed addition, not approved

None. Do not change `AC` until a page, table, and date are attached. The existing review document is the right holding place.

### Review

Required. Already marked pending in the repository.

## SLCO1B1

### Current GenomIQ coverage

Genotypes `TT`, `TC`, and `CC` at position 521. Drug text is centered on simvastatin, with atorvastatin and rosuvastatin mentioned. The phenotype is still easy to misread as a metabolizer phenotype. SLCO1B1 is a hepatic uptake transporter.

### External findings

Actionable CPIC drugs: atorvastatin, fluvastatin, lovastatin, pitavastatin, pravastatin, rosuvastatin, simvastatin. Guideline `SLCO1B1, ABCG2, CYP2C9, and Statins`, id 100426, version 73. Ninety-one unique recommendation rows were stored, with classifications Strong, Moderate, Optional, No Recommendation, and `n/a`. ABCG2 and the fluvastatin-related CYP2C9 component are not GenomIQ genes.

FDA table retrieved 2026-11-23: simvastatin, SLCO1B1, 521 TC or 521 CC, intermediate or poor function, higher concentrations and higher myopathy risk, with higher risk on 80 mg than on lower doses. That row is in section 2. Atorvastatin, SLCO1B1, 521 CC only, is in section 3: may result in higher concentrations, and the section introduction says a safety or response effect has not been established. A simvastatin myopathy sentence must not be copied onto atorvastatin.

### Gap class

Simvastatin is present. The other six CPIC statins are not stored as phenotype-specific recommendations. Transporter-function terms are only partly aligned with the FDA wording. `*5` and other star alleles were not defined from PharmVar. The local `T/T` genotype is the reference function class only if 521T is the reference allele; that convention should stay explicit.

### Conflicts

No contradiction was found between "521C increases simvastatin exposure" in the local file and the FDA row. The conflict is completeness and phenotype vocabulary, plus the absence of ABCG2. A high statin dose recommendation must not be copied from simvastatin onto every other statin.

### Limitations

DPWG statin text was not retrieved. CPIC and DPWG have differed in statin scope in earlier published guidelines; that was not re-checked here. Population frequency of 521C was not retrieved.

### Proposed addition, not approved

Add the CPIC statin recommendations drug by drug, with transporter phenotype, classification, and the co-genes named as out of scope when those genotypes are unavailable. Keep the FDA 80 mg simvastatin statement as an FDA statement.

### Review

Required before statin text changes.
