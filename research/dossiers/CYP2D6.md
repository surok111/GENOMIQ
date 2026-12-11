# CYP2D6

Source note: group5.md. Accessed 2026-11-23. Research only. Not an approved change to GenomIQ.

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
