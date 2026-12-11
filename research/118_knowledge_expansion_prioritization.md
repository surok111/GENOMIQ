# 118. Knowledge-expansion prioritization

Accessed 23 November 2026. Research only. Priority is qualitative. No scores, weights, or percentages are assigned. A high tier means “do this before adding a large gene catalog,” not “this gene is medically more important than a child’s metabolic disease.”

## How an item was placed

Each item was read against the same questions. An item sits in the lowest tier whose objection it fails, so a famous gene with an unread recommendation table does not outrank a wrong local phenotype.

| Question | What moves an item up | What holds it down |
|---|---|---|
| Clinical relevance | A sourced rule changes drug safety or distinguishes affected from carrier. | A literature association, a nutrigenetic sentence, or a disputed gene–disease pair. |
| Strength of established evidence | CPIC or DPWG table actually read, FDA section that was read, ACMG SF table, or ClinGen Definitive or Strong row that was opened. | A guideline title whose cells were not opened. Moderate or Limited validity. Refuted relationships. |
| Frequency in laboratory work | The current 44-gene product already emits a conclusion that depends on the gap, or the assay is a routine targeted test. | A domain GenomIQ does not yet accept as a product. |
| Potential to change interpretation | The current text can assign the wrong class, the wrong direction of effect, or a normal partner. | The gap only adds a new essay beside a correct silence. |
| Feasibility of reliable data | The source is public and was identified precisely. | PharmVar was not accessible. The DPWG spreadsheet was not downloaded. Penetrance is unknown. |
| Assay detectability | A targeted allele or a unique-sequence SNV can be defined. | HLA, CYP2D6 structure, PMS2, GBA1, alpha-globin deletions, F8 inversion, repeats, mtDNA heteroplasmy. |
| Complexity | One partner gene and a not-tested state. | A full secondary-finding catalog, structural alleles, or a second interpretation system. |
| Dependencies | The item is blocked by identity, phase, or a second gene. | — |
| Product value | It makes the current pharmacogenetic statements safer, or it is the minimum set if disease review is later approved. | It enlarges the lookup table without a rule. |

Document 106 still applies. Disease relationships are a separate extension from metabolizer rules. Prioritizing a disease gene does not mean mixing it into the warfarin algorithm.

## Tier 1. Essential correctness and safety

These items affect conclusions the project can already imply. New disease panels do not outrank them.

| Item | Why this tier |
|---|---|
| Evidence class on every claim that is allowed to look like a rule | Without it, a level-3 association, a CPIC sentence, and a local synthesis share one cell. Document 24 G-04. Every later addition inherits the error. |
| Stop the known wrong local classes | CYP2C9 *2/*2 is intermediate, not poor. CYP2C19 *1/*17 is rapid and *17/*17 is ultrarapid. CYP2D6 *1/*41 is not intermediate on the values that were read. `xN` is not ultrarapid. SLCO1B1 521 is not a diplotype and “intermediate” is not the CPIC function word. APOE ε2 is not “the C allele.” NAT2 is not “normal speed.” These are document 57. Leaving them in place makes any expansion unsafe. |
| Allele definitions for the stars the current rules already name | CYP2C9, CYP2C19, CYP2D6, DPYD, TPMT, NAT2, SLCO1B1, HLA-B. PharmVar is still closed. The gap stays critical and unfilled. No allele is to be invented while it is closed. |
| Not-tested partner behavior | NUDT15, HLA-A*31:01, ABCG2, CYP4F2, rs12777823. The current thiopurine, carbamazepine, statin, and warfarin texts are incomplete or actively misleading if the partner is assumed normal. This is safety of an existing rule, which is why the partners are Tier 1 even though they are new records. |
| Phenotype computation and indeterminate | A missing diplotype is not normal. Copy number has to be an integer. DPYD score 2 requires the tested-site list. |
| Direction of metabolism | Codeine, tramadol, and clopidogrel are activated. Several other CYP drugs are inactivated. One “reduce the dose” template is a safety defect. |
| Assay scope before any negative or *1 | HLA negative, CYP2D6 *1, GSTM1 null, and DPYD normal are the local cases. |
| MTHFR thrombophilia | ACMG 2013 says not to use the polymorphisms this way. The local joint thrombosis language is the wrong clinical relationship. Correctness is removal of a claim, not addition of folate genes. |
| Conflict holding | CPIC versus DPWG for DPYD compounds, thiopurine percents, and warfarin method. Tier 1 is to keep both, not to pick a winner in a research file. |
| HFE reporting limit and the false “heterozygote has no risk” sentence | The gene is already present. ACMG reports only p.C282Y homozygotes. A casual iron clearance is a safety issue if anyone reads the local sentence as a result. |
| TP53 must not be read as Li-Fraumeni | The symbol collision is a misinterpretation hazard, not an invitation to add a cancer panel first. |

Tier 1 does not include importing the 84 secondary-finding genes. Those findings matter clinically. They are not what makes the current pharmacogenetic text wrong.

## Tier 2. High-value expansion

After Tier 1 definitions exist, these additions change real laboratory interpretations and have a source that was opened.

| Item | Why this tier | Why not Tier 1 |
|---|---|---|
| Store NUDT15, HLA-A, ABCG2, and CYP4F2 as references with allele definitions | They complete Tier 1 rules. | The safety behavior (do not assume normal) is Tier 1 even before the full essay exists. The essay is Tier 2. |
| G6PD, once the CPIC drug table and an allele source are opened | X-linked drug hemolysis is a classic preventable adverse reaction. ClinGen validity is Definitive. | The drug table was not read, so the gene is not yet safe to encode. |
| RYR1 and CACNA1S anesthetic contraindication | FDA section 1 contraindications. CPIC record exists. RYR1 ClinGen MH relationship is Definitive. | Variant lists were not opened. CACNA1S validity is Moderate and must be stored as Moderate. |
| MT-RNR1 m.1555A>G | FDA section 1 for several aminoglycosides. A single variant, not a gene essay full of other mtDNA changes. | Needs a mitochondrial assay flag. Other variants were not in the row. |
| CYP3A5 and tacrolimus | FDA section 1 is concentration monitoring, which is a bounded action. CPIC record exists. | Alleles unread. |
| UGT1A1 split by drug | FDA rows for irinotecan, belinostat, and sacituzumab were read. DPWG sacituzumab monitoring decision was read. | Atazanavir CPIC table unread. A single UGT phenotype would be a Tier 1 error, so the split itself is the Tier 2 work. |
| BCHE for the two FDA neuromuscular blockers | Section 1, specific drugs, specific outcome. | No allele catalog and no CPIC guideline record. |
| APOE ε4/ε4 FDA antibody statements | The gene exists. Phase is the dependency. The statements are narrow. | Must not become an Alzheimer diagnosis. |
| CYP2B6 efavirenz as a section 2 association, stored as section 2 | The FDA bucket is explicit. | Not a dose. Methadone table unread. |
| Familial hypercholesterolemia trio, if disease review is in scope | LDLR ClinGen Definitive, PCSK9 Definitive, ACMG lists APOB. High laboratory frequency. | APOB FH alleles were not the row that was opened; hypobetalipoproteinemia was. Product scope is still a decision (document 109). CNV for LDLR is required before a negative. |
| HBB, HBA1, HBA2 for a disease extension | ClinGen Definitive rows were opened. Laboratories test them constantly. | Almost useless without structural alleles. Not a pharmacogenetic safety fix. |
| Correct CYP2D6 and HLA only after definitions and assay metadata exist | Highest pharmacogenetic complexity, highest miscall risk. | Doing it before PharmVar or an equivalent open allele file repeats document 30. |

## Tier 3. Important specialist domains

Real laboratory work, wrong to pretend it is the next pharmacogenetic patch, and incomplete as a specification.

| Item | Why it is specialist | What would promote it |
|---|---|---|
| The ACMG SF v3.3 list other than the genes already pulled into Tier 1 or 2 | Eighty-four-gene minimum for opportunistic exome and genome findings. Zygosity rules were read. Penetrance is admittedly weak. Transcripts and variant lists were not imported. | A product decision that disease review is in scope, then gene-by-gene transcripts and VCEP rules. Cancer genes with pseudogenes (PMS2) and TTN truncating-only stay here until the assay filter is specified. |
| BRCA1 and BRCA2 rearrangement testing, Lynch genes, APC, MUTYH biallelic | Definitive relationships were opened for the subset in document 114. | CNV methods and a refusal of the refuted breast-cancer relationships. |
| F8 and F9 | Definitive hemophilia. | An inversion method for F8 before any negative claim. |
| GBA1 Gaucher versus Parkinson | Both ClinGen Definitive, and easy to collapse. | A pseudogene-safe method and two relationship records. |
| PAH | Definitive phenylketonuria. Diagnostic and newborn-screening context, not an SF add in the paper’s terms. | A biochemical-result input. |
| CFTR beyond the ivacaftor pointer | The disease is central to genetic laboratories. The eligibility list was not opened, and the ClinGen row was not in the extract. | Those two sources. |
| GLA, OTC, ABCD1, CYP27A1, GAA, BTD, ATP7B, HNF1A, RPE65 | On the SF list for actionability. Time-sensitive treatments are the paper’s reason. | The same disease-scope decision. Heterozygous policy differs by gene and is already stated. |
| Cardiomyopathy and arrhythmia genes with a definitive row | KCNQ1, KCNH2, CALM1–3, MYBPC3, TTN for DCM, SCN5A for DCM. | Phenotype-specific filters. SCN5A long QT remains only the ACMG line until a ClinGen row is actually matched. |
| Repeat-expansion neurological tests | Standard in neurogenetic laboratories. | A primary source this pass did not open, plus an expansion assay. Until then they are named and not specified. |
| Full HLA, full mtDNA disease, somatic oncology | Different assays and different evidence. | A separate product. Somatic interpretation is not a gap in the germline files. |
| UGT2B17 with belzutifan | FDA section 1 names the both-poor case only. | A definition of the deletion allele and a grid that was not in the table. |
| IFNL3 | A real CPIC record for a regimen that is no longer the usual hepatitis C treatment. | A current therapeutic source. Not assumed. |
| Non-HFE iron genes | Biological caveats only. | A joint algorithm, which was not found. |
| CYP1A2 | Already in the panel and heavily discussed. | A phenotype source. None was retrieved. Stays unresolved, not expanded. |

## Tier 4. Research-only or insufficiently established

| Item | Why it stays here |
|---|---|
| Beta-blocker genes ADRB1, ADRB2, ADRA2C, GRK4, GRK5, and the opioid genes OPRM1 and COMT-as-guideline | The CPIC record exists. No recommendation cell was read. A title is not a dose. |
| SLC6A4 and HTR2A inside the SSRI guideline record | Same. Document 68 already refused a joint SSRI grid that was not read. |
| CYP3A4 | No CPIC statin recommendation in the paper document 67 read. KNMP offers a background PDF. The recommendation file was not downloaded. |
| Disputed or Limited long-QT genes (ANK2, KCNE1, KCNE2, and the others listed in document 114) | ClinGen already did the work of not calling them definitive. Adding them would reverse that. |
| MUTYH monoallelic cancer risk, Lynch genes as breast-cancer genes | Disputed or Refuted in the rows opened. |
| CACNA1C and other Moderate cardiovascular relationships | Not ignored forever. Not established enough for this catalog. |
| RUNX1, GCK, SLC4A1, ADA2 | ACMG SF v3.3 Table 3 refused or deferred them, with reasons. |
| ATM, CHEK2, CDH1, RAD51C, RAD51D, BRIP1 | Common on panels. Not on the SF table that was read. No ClinGen row opened this pass. |
| F9 thrombophilia, HBA methemoglobinemia | Limited in the rows opened. |
| Nutrigenetic expansion (FTO, ACTN3, PPARG, and similar) | Already the bulk of unsupported phenotype records. More of the same does not improve interpretation. |
| Polygenic scores | No method was retrieved. Document 106. |
| Inflammatory and detoxification associations as clinical rules | Mechanism and statistical association only. |
| Any gene added because a single paper reported an odds ratio | Excluded by the task rule and by the evidence split in document 114. |
| Somatic driver catalogs | Different clinical system. Insufficiently specified for this knowledge base, not insufficiently real. |

## Sequence that respects the dependencies

1. Fix evidence class, wrong local classes, and the ban on defaulting a missing partner. No new disease gene is required.
2. Define alleles for the pharmacogenes already in use, from a source that can be opened. Until PharmVar or a substitute workbook is retrieved, star names stay unresolved.
3. Add the four partner loci as references with not-tested states.
4. Open the unread tables before encoding G6PD, CFTR, CYP2B6-methadone, opioid COMT/OPRM1, or the beta-blocker genes.
5. Only if disease interpretation is explicitly in scope, add gene–disease relationships in the order: correct HFE, PCSK9, and TP53 collisions; then FH and the anesthetic genes; then hemoglobin and hemophilia with their structural assays; then the rest of SF v3.3 with zygosity filters; then specialist panels.
6. Do not implement Tier 4. Revisit it when a primary table is opened and the tier test is applied again.

## What this ordering refuses

- A count of new genes as a measure of progress.
- Treating ACMG secondary findings as more urgent than a wrong CYP2C9 phenotype the software can already print.
- Treating ClinGen Moderate as either “include everything” or “ignore the FDA contraindication.”
- A roadmap that skips assay metadata and then calls a VCF negative a clinical negative.
