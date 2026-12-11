# 24. Clinical knowledge-gap register

Audit date: 23 November 2026.

Ranked by clinical harm and by whether later reasoning depends on the gap. Ease of adding a gene is not the ranking. This register does not approve a clinical sentence and does not expand the 44 records.

Authoritative sources named here are the appropriate authorities for the domain. “Available” means the source class exists in the public scientific system. It does not mean this pass downloaded it. Retrieval limits are in the last column’s notes and in document 22.

## Critical

### G-01. Allele definitions that turn a star name into variants

1. Priority: Critical.
2. Missing knowledge: For CYP2C9, CYP2C19, CYP2D6, DPYD, TPMT, NAT2, and HLA alleles, the defining variants, reference sequence, and function value.
3. Why a laboratory needs it: A report that says `*4` or `*15:02` is not interpretable unless the laboratory’s assay and the knowledge base mean the same allele.
4. Tasks that depend on it: Phenotype assignment, activity scores, copy-number interpretation, and any future diplotype not already typed as a row.
5. Relationships: star allele → defining variants → function; diplotype → phenotype.
6. Incomplete conclusion without it: A matched row may describe a different allele than the laboratory reported. An unmatched star produces silence or a wrong neighbor row.
7. Sources: PharmVar for pharmacogenes; IPD-IMGT/HLA for HLA nomenclature. PharmVar API returned HTTP 401 on 23 November 2026. HLA nomenclature was not downloaded.
8. Database enrichment: yes, after the source is retrieved. No allele may be invented.
9. Also requires a new data model: an allele entity. A longer Markdown cell will not make the definition computable.
10. Depends on: gene identity, transcript, genome build.

### G-02. Phenotype as a computed state, not a stored label

1. Priority: Critical.
2. Missing knowledge: The rule that maps allele functions, activity scores, and copy number to a phenotype, including indeterminate and “possible intermediate.”
3. Why a physician needs it: The action depends on the phenotype. A genotype missing from a table is not the same as a normal phenotype.
4. Tasks: Every pharmacogenetic recommendation that is defined on a phenotype.
5. Relationships: diplotype → phenotype under a named, versioned rule.
6. Incomplete conclusion: The current matcher returns no recommendation, or a partial string match, when the diplotype was never written down. It cannot say “indeterminate.”
7. Sources: CPIC diplotype and allele-function tables. Gene and pair catalogs were retrieved. Full allele-function tables were not imported.
8. Enrichment: yes, as versioned rules beside the current rows.
9. New model and later software: the rule evaluator. Out of scope for this audit.
10. Depends on: G-01, laboratory copy-number and phase.

### G-03. Co-gene and “not tested” conditions

1. Priority: Critical.
2. Missing knowledge: Structured conditions for NUDT15 with TPMT, CYP2C9 and ancestry with VKORC1, HLA-A*31:01 with HLA-B*15:02, ABCG2 with some statins, CYP4F2 and rs12777823 with warfarin.
3. Why a laboratory needs it: A single-gene result is often all the instrument returns. The recommendation may assume a second gene.
4. Tasks: Thiopurine, warfarin, carbamazepine, and statin interpretation.
5. Relationships: many genes → one recommendation, with an explicit branch for not tested.
6. Incomplete conclusion: Document 20 showed that a TPMT percentage written “when NUDT15 is normal” must not be shown as if NUDT15 were tested. The same shape applies to the other co-genes. ABCG2 and CYP4F2 are absent, so a statin or warfarin conclusion that needs them cannot be derived.
7. Sources: CPIC thiopurine, warfarin 2017, carbamazepine, and statin guidelines. Reviewed in part for documents 20 and this audit. Not fully re-imported as rules.
8. Enrichment: yes. Co-genes can be references before they are full gene essays.
9. New model: condition and co-gene status. Software must see the input panel.
10. Depends on: G-02 and laboratory metadata (G-06).

### G-04. Evidence class separated from the sentence

1. Priority: Critical.
2. Missing knowledge: A claim typed as mechanism, association, guideline, regulatory label, or local synthesis, with source and version.
3. Why a physician needs it: A level-3 association and a CPIC Strong recommendation are not interchangeable. FDA section 3 is pharmacokinetic and does not establish a safety action.
4. Tasks: Any future inference that combines facts. Explanation of a conclusion.
5. Relationships: statement → source → evidence class; statement → conflict → other statement.
6. Incomplete conclusion: The current cell can cite “CPIC, FDA” for an action those sources do not share. Document 20 marked several such sentences unresolved.
7. Sources: CPIC, FDA table, DPWG, ClinPGx levels. The distinction is already visible in those sources.
8. Enrichment: yes, as a statement layer. Do not rewrite the current sentences in this task.
9. New model: required. The parser stores one string per cell.
10. Depends on: provenance. Blocks safe use of every other gap.

### G-05. Variant identity beyond a nucleotide pair

1. Priority: Critical.
2. Missing knowledge: Transcript, HGVS, genome build, zygosity, and phase on each variant the system is willing to interpret.
3. Why a laboratory needs it: `C/T` does not name the locus. The interpreter already special-cases MTHFR and Factor V Leiden because of this.
4. Tasks: Matching, Mendelian interpretation, and any cross-gene reasoning.
5. Relationships: variant → transcript → consequence; genotype → phased diplotype.
6. Incomplete conclusion: Two different variants with the same letters collapse. Unphased SNPs can be reported as an APOE isoform they do not prove.
7. Sources: HGVS standard, RefSeq, ClinVar, PharmVar. Identified. Not adopted as a catalog.
8. Enrichment: yes for the variants already discussed in the files.
9. New model: variant entity. Code dictionaries are not a substitute.
10. Depends on: G-01 for star alleles.

## High

### G-06. Laboratory negative knowledge

1. Priority: High.
2. Missing knowledge: What the assay can detect, what was not covered, no-calls, allele dropout, and whether copy number or a specific HLA allele was tested.
3. Why a laboratory needs it: “No variant reported” is not “normal metabolizer” and not “HLA negative.”
4. Tasks: All phenotype calls, especially CYP2D6, DPYD, HLA, and GSTM1/GSTT1.
5. Relationships: test method → detectable variant class; no-call → blocks phenotype.
6. Incomplete conclusion: A normal row is selected because the input looked like `*1/*1`, including when `*1` means “no star was called.”
7. Sources: AMP/CAP laboratory standards, assay documentation, CPIC caveats on allele coverage. Identified, not reviewed as a set.
8. Enrichment: the knowledge base can store “this rule assumes these alleles were tested.” The patient result must carry the laboratory facts.
9. New inputs in software, plus attributes on rules.
10. Depends on: G-01 and G-05. Independent of adding diseases.

### G-07. Inheritance and zygosity semantics for Mendelian statements

1. Priority: High.
2. Missing knowledge: Inheritance mode, required zygosity, phase, and penetrance for diseases already named in prose (HFE, VDR, AHCY, LPL, PCSK9 gain-of-function, and similar OMIM notes).
3. Why a physician needs it: A heterozygous carrier of a recessive disease is not an affected patient. A gain-of-function heterozygote is not a loss-of-function carrier.
4. Tasks: Any future move from “risk sentence” to “this result is consistent with a Mendelian condition.”
5. Relationships: zygosity + inheritance → clinical interpretation; variant class stays separate from that interpretation.
6. Incomplete conclusion: The current risk cell can be read as a diagnosis. The software has no recessive rule and must not grow one inside a sentence.
7. Sources: ClinGen gene-disease validity, OMIM, ClinVar. OMIM pages often failed or were not opened in earlier sessions. ClinGen was not reviewed here.
8. Enrichment: yes, only where a validity source is retrieved. Many current disease sentences may remain associations.
9. New model: gene-disease and variant-disease with zygosity constraints.
10. Depends on: G-04 and G-05. Not a reason to import all of OMIM.

### G-08. Drug as an entity with PK and PD roles

1. Priority: High.
2. Missing knowledge: Drug identity, active moiety, whether the gene metabolizes the parent or produces the active metabolite, transporter versus enzyme versus target, and indication.
3. Why a physician needs it: Codeine and clopidogrel are activated. Tamoxifen’s active metabolite is the efficacy question. PPIs are inactivated. One “slow metabolizer, reduce dose” edge is false for some of these and unapproved for others.
4. Tasks: Multi-drug reports and any reasoning that is not a prewritten row.
5. Relationships: gene product → metabolizes or transports → drug; phenotype → exposure of a named analyte; exposure → clinical effect only when a source says so.
6. Incomplete conclusion: Group 5 genotype cells already bundle several drugs into one “reduce the dose” phrase.
7. Sources: CPIC guidelines, FDA labels, DrugBank or equivalent identifiers as identity only. CPIC drug keys exist in the retrieved API. Labels were not fully re-read.
8. Enrichment: yes.
9. New model: drug and analyte entities.
10. Depends on: G-04. Clinical rules still need G-03.

### G-09. Pathway membership as biology, separate from advice

1. Priority: High.
2. Missing knowledge: A folate-cycle and one-carbon map, a warfarin pharmacodynamic map, and a statin disposition map, each as genes and metabolites without prescribing verbs.
3. Why a laboratory needs it: Joint interpretation is the stated reason for groups 1 and 7. The only joint table mixes biology with clinical claims that are not approved.
4. Tasks: Explaining why two abnormal genes affect one metabolite. Refusing to explain a clinical outcome the pathway does not establish.
5. Relationships: gene → pathway → metabolite. Many-to-one.
6. Incomplete conclusion: Hyperhomocysteinemia is a biochemical state. ACMG 2013 does not make MTHFR genotype a thrombophilia or pregnancy-loss test. A pathway edge must not emit that clinical conclusion.
7. Sources: NCBI Gene summaries, Reactome or KEGG as pathway inventories, ACMG 2013 for the limit on MTHFR. Pathway databases were not reviewed in this pass. ACMG 2013 was read earlier.
8. Enrichment: yes, as non-recommending edges.
9. New model: pathway and metabolite. Software must label the edge “mechanism.”
10. Depends on: G-04. Does not depend on adding dozens of genes before the genes already in the folate file are linked.

### G-10. Population frequency and ancestry constraints

1. Priority: High.
2. Missing knowledge: Dataset, version, population, and allele count for any frequency the system shows, plus a constraint type for rules that are ancestry-dependent.
3. Why a physician needs it: A percent in a table looks like a personal risk. Ancestry in the warfarin guideline changes the dosing procedure and is not a race-to-dose shortcut.
4. Tasks: Variant prioritization context, warfarin, and any future statement about how common a genotype is.
5. Relationships: allele → frequency in dataset; population constraint → gates a rule.
6. Incomplete conclusion: Frequencies become phenotypes. The VKORC1 ancestry paragraph is incomplete relative to CPIC 2017 until the approved replacement in document 20 is implemented, and implementation has not been done.
7. Sources: gnomAD for frequencies; CPIC warfarin 2017 for the ancestry rule. gnomAD not reviewed. Warfarin PDF was reviewed.
8. Enrichment: yes. Frequencies are attributes, not recommendations.
9. New model: frequency observation and rule constraint.
10. Depends on: G-01. Must not block G-04.

## Medium

### G-11. Disease phenotype vocabulary

1. Priority: Medium for the current pharmacogenetic product. High if GenomIQ later accepts diagnostic referrals.
2. Missing knowledge: HPO terms, gene-disease validity, age of onset, and differential overlap.
3. Why a physician needs it: Only when the product’s job is to connect findings to genes. The current product matches a submitted gene.
4. Tasks: Candidate-gene support, not dosing.
5. Relationships: finding → gene; gene → disease with validity.
6. Incomplete conclusion: Importing disease names from the current prose would look like a diagnostic engine.
7. Sources: HPO, Orphanet, ClinGen. Identified, not reviewed.
8. Enrichment: possible later. Not the next pharmacogenetic step.
9. New model and a product-scope decision.
10. Depends on: G-04, G-05, G-07. `NOT_SUPPORTED_BY_CURRENT_SCOPE` until that scope is chosen.

### G-12. Structural variation, repeats, mitochondrial DNA, mosaicism

1. Priority: Medium now, because the current panel barely represents them. Critical for any panel that reports CNVs, SMN1/SMN2, repeats, or mtDNA.
2. Missing knowledge: Those variant classes and the assays that detect them.
3. Why a laboratory needs it: The current genotype grammar cannot carry them.
4. Tasks: Future panels, not the current 44-row lookup.
5. Relationships: variant class → required assay; zygosity → dosage.
6. Incomplete conclusion: A CNV pasted from ClinVar into a note is not interpreted.
7. Sources: ClinGen dosage, mito-specific criteria, disease-specific guidelines. Not reviewed.
8. Enrichment: only with a variant-class model.
9. New model. `NOT_SUPPORTED_BY_CURRENT_SCOPE` for clinical use.
10. Depends on: G-05 and G-06.

### G-13. Drug-drug-gene and patient context

1. Priority: Medium as a knowledge gap, high at runtime once genetic rules exist.
2. Missing knowledge: Which recommendations change with inhibitors, pregnancy, age, prior tolerance, or organ function.
3. Why a physician needs it: The genotype row is not the whole decision. HLA-B*15:02 after three tolerant months is already a different sentence in the file.
4. Tasks: Safe gating of an otherwise valid genetic rule.
5. Relationships: context → condition on a recommendation.
6. Incomplete conclusion: The naive-patient row fires for every `*15:02` match.
7. Sources: The same CPIC and FDA documents, plus the clinical fields the ordering system collects. Context values are not in the knowledge base, correctly. The gates are missing.
8. Enrichment: store the gate. Do not store the patient.
9. Software inputs plus `MISSING_CONDITION` on rules.
10. Depends on: G-03 and G-04.

### G-14. Conflict and currency

1. Priority: Medium as infrastructure, critical whenever a rule is published.
2. Missing knowledge: Two statements can disagree, and a newer guideline does not silently delete the older one.
3. Why a laboratory needs it: Document 20 is a queue of unresolved conflicts. The matcher has no conflict state.
4. Tasks: Publication of any enriched rule.
5. Relationships: statement → conflicts with → statement; decision → selected display text.
6. Incomplete conclusion: The software presents one cell as the answer.
7. Sources: The sources already compared in document 20.
8. Enrichment: yes, the statement layer proposed in `05_data_model.md` and `14_data_model_completion.md`. Still not implemented.
9. New model.
10. Depends on: G-04.

## Low for this product stage

### G-15. Expression, tissue, and regulatory grammar

1. Priority: Low for prescribing. Medium for mechanistic explanation.
2. Missing knowledge: Tissue expression, regulatory variant class, dominant-negative mechanism.
3. Why it matters: Explanation quality. It does not by itself change a dose.
4. Tasks: Narrative mechanism, later research display.
5. Relationships: variant → regulatory target; gene → expressed in → tissue.
6. Incomplete conclusion: A mechanism sentence is read as a clinical effect.
7. Sources: GTEx, Ensembl regulation, NCBI Gene. Not reviewed.
8. Enrichment: optional after G-04 so mechanism stays labeled.
9. Attributes and edges, not a new clinical engine.
10. Depends on: G-04 and G-09.

### G-16. A larger gene catalog

1. Priority: Low until G-01 through G-06 exist.
2. Missing knowledge: Thousands of clinically valid genes are outside the 44 records. That is expected.
3. Why it is not first: Another gene essay in the same shape adds sentences the system still cannot combine.
4. Tasks: Future panel growth, after the substrate can represent a variant, a source, and a condition.
5. Relationships: all of the above, per gene.
6. Incomplete conclusion: Breadth is mistaken for the ability to reason.
7. Sources: ClinGen, CPIC gene table (22 of 44 symbols were in the retrieved CPIC gene table; 9 had an actionable pair).
8. Enrichment: later, one gene at a time, with a dossier and a retrieved source.
9. Same model as G-01, not a new spreadsheet.
10. Depends on: the critical tier.

## Cross-gap dependencies

G-04 (evidence class) and G-05 (variant identity) sit under everything clinical. G-01 and G-02 are the pharmacogenetic core. G-03 and G-06 stop single-gene overclaim. G-07 and G-11 are the diagnostic direction and stay behind an explicit product decision. G-16 waits.
