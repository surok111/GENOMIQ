# 25. Deterministic inference requirements

Audit date: 23 November 2026.

Each example shows the knowledge an inference engine would need. Examples marked **retrieved pattern** use relationships that CPIC or FDA documents already state, as reviewed for document 20 or the CPIC extracts. They are not approval to implement a rule and not a new dose. Examples marked **hypothetical infrastructure** show the shape of reasoning only. They are not clinical conclusions.

The runtime in mind is a rule engine over explicit facts. It is not a language model.

## Example 1 — Thiopurine phenotype when NUDT15 was not reported

**Status:** retrieved pattern. CPIC thiopurine guideline, ClinPGx `https://www.clinpgx.org/guideline/PA166251442`, rows in `research/sources/cpic_recommendations_unique.json`.

**Available facts**

- TPMT diplotype and the allele-function rule that yields TPMT intermediate metabolizer.
- Input flag: NUDT15 result is absent, not “normal.”
- CPIC statement for `NUDT15=No Result` and `TPMT=Intermediate Metabolizer`, Strong: start based on TPMT at 30–80% of the standard dose when that standard is at least 2 mg/kg/day, and do not treat a dose that is already below standard as requiring a further cut.
- Separate CPIC statement for both genes intermediate: 20–50%, Moderate.
- Separate FDA label statement for mercaptopurine: poor metabolizers generally tolerate 10% or less; refer to the label. This statement is a different evidence class.

**Required relationships**

- Diplotype → TPMT phenotype.
- Recommendation → applies only under a named NUDT15 status.
- Recommendation → evidence class and source version.
- FDA statement → conflicts with, or sits beside, the CPIC statement. Neither overwrites the other.

**Inference**

If the phenotype rule returns TPMT intermediate and NUDT15 is absent, the engine selects the CPIC no-result statement and does not select the both-gene 20–50% statement. It can display the FDA sentence only as a label statement, not as a merged percentage.

**Conditions**

- The TPMT alleles used in the diplotype were on the assay.
- The activity or function assignment matches the guideline version.
- The drug is azathioprine, or the engine has a retrieved statement that the same interaction applies to mercaptopurine or thioguanine.

**Limitations**

- The engine must not infer that NUDT15 is normal.
- It must not emit 20–50%.
- It must not average 30–80% with FDA 10%.
- PMID 41618934 was not re-read. A newer version could add statements. It would not delete the stored older ones.

**Evidence**

CPIC recommendation rows retrieved 23 November 2026. FDA table snapshot, section 1, mercaptopurine and thioguanine.

## Example 2 — No warfarin percentage from VKORC1 alone

**Status:** retrieved pattern. CPIC warfarin guideline, 2017 PDF.

**Available facts**

- VKORC1 genotype is one of C/C, C/T, T/T, identified as rs9923231 / c.-1639.
- CYP2C9 *2 and *3 status, or an explicit “not tested.”
- CYP2C9 *5, *6, *8, *11 status, or “not tested.”
- The CPIC statements: use a published algorithm in non-African adults; if African ancestry and those extra CYP2C9 alleles were not tested, dose clinically without the pharmacogenetic algorithm; if they were tested, run the algorithm and then apply 15–30% or 20–40% according to how many of those alleles are present.
- rs12777823 and CYP4F2 statements exist in the same PDF and are absent from the current VKORC1 record.

**Required relationships**

- VKORC1 genotype → input of an external algorithm, not a percent edge.
- CYP2C9 diplotype → input of the same algorithm.
- Ancestry context → selects the branch. Ancestry is a clinical input, not a genotype.
- Missing optional genotypes → a named branch, not a default of zero effect.

**Inference**

The engine can say which CPIC branch applies. It cannot print a milligram dose unless an approved algorithm is an implemented, versioned component with the required inputs. If *5/*6/*8/*11 were not tested in the African-ancestry branch, the inference is “dose clinically,” which means without the genetic algorithm.

**Conditions**

- The self-identified ancestry field is present and the guideline’s population description is attached to the rule.
- The algorithm version is cited. Gage and IWPC are named by CPIC. GenomIQ has not implemented either.

**Limitations**

- No VKORC1-only percentage.
- CYP4F2 and rs12777823 must not be silently treated as zero.
- Document 20 approved replacement wording for the ancestry paragraph and did not implement it.

**Evidence**

`https://files.cpicpgx.org/data/guideline/publication/warfarin/2017/warfarin.pdf`. FDA section 1 says to select the initial warfarin dose using clinical and genetic factors and to monitor INR. It does not supply the CPIC percentages.

## Example 3 — CYP2D6 phenotype cannot be derived today

**Status:** hypothetical infrastructure. The clinical phenotype rules exist at CPIC. GenomIQ does not hold the allele table. PharmVar was not readable.

**Available facts**

- A submitted string such as `*4/*10` or `*1/*1xN`.
- A local row may exist for a few of those strings.
- No retrieved table of defining variants, activity values, or the rule for combining a duplication with a no-function allele.

**Required relationships**

- Each star → variants and a function or activity value from a named PharmVar and CPIC version.
- Copy number → which haplotype is duplicated, and the integer count.
- Sum of activities → phenotype band, including ultrarapid, normal, intermediate, poor, and indeterminate.

**Inference**

None is authorized. The honest output is “this diplotype is not computable from the current knowledge base,” even if a prewritten row exists for a similar string. A prewritten row may be shown only as a stored quotation, with its evidence class, after G-04 exists.

**Conditions**

- Assay coverage includes the alleles and the copy-number method.

**Limitations**

- This example must not be filled in with plausible activity numbers.
- Tamoxifen and metoprolol actions remain unresolved in document 20 even after a phenotype exists, because CPIC, FDA section 3, and a DPWG annotation disagree.

**Evidence**

CPIC CYP2D6 guidelines were identified (tamoxifen, beta-blockers, and others in the pair catalog). Allele definitions: PharmVar, HTTP 401. DPWG metoprolol annotation PA166104995 was seen only through ClinPGx, not the KNMP file.

## Example 4 — HLA-B*15:02 does not answer abacavir or allopurinol

**Status:** retrieved pattern for the existence of distinct allele-drug pairs. The lead sentence for each pair is not chosen here. Document 20 left questions 4 and 5 for a specialist where CPIC and FDA wording differ.

**Available facts**

- The HLA-B record’s stated aim is *15:02 and carbamazepine.
- CPIC and FDA both discuss abacavir with *57:01 and allopurinol with *58:01.
- The file has no genotype cell for *57:01 or *58:01.

**Required relationships**

- Allele → drug → effect, one edge per pair.
- No edge from *15:02 to abacavir.
- Recommendation text → one source. CPIC allopurinol uses “contraindicated.” FDA section 2 states a higher risk of severe skin reactions and does not use that word in the retrieved table.

**Inference**

If the input is *57:01, the engine reports that the current record cannot match it. It does not borrow the carbamazepine sentence. After a specialist selects a sourced sentence and a row exists, the engine can return that sentence and the source. Until then it returns no clinical sentence.

**Conditions**

- The HLA typing resolution is sufficient to call the allele.
- For carbamazepine, naive versus prior tolerant use is a separate gate (document 20, question 5), still unresolved.

**Limitations**

- Clinical importance is not a match.
- A combined “HLA risk” phenotype is not a valid intermediate.

**Evidence**

CPIC abacavir and allopurinol guidelines PA166251444 and PA166251446. FDA table snapshot, 23 November 2026, sections 1 and 2.

## Example 5 — Folate genes and what may not be inferred

**Status:** retrieved limit, plus a hypothetical infrastructure for a pathway edge.

**Available facts**

- MTHFR, MTR, MTRR, AHCY, and CBS each have function prose and genotype rows.
- A folate interaction table states joint effects, including thrombosis and anticoagulation language.
- ACMG 2013: do not order MTHFR polymorphism testing for thrombophilia or recurrent pregnancy loss; genotype does not change standard folic acid.

**Required relationships**

- Gene → enzyme → metabolite, class = mechanism.
- Genotype → biochemical association with homocysteine, class = association, where a source supports it.
- Explicit non-edge: MTHFR genotype → indication for thrombophilia testing. The ACMG statement is a negative recommendation about testing, stored as its own evidence class.

**Inference**

The engine may list which enzymes in the stored folate set touch homocysteine remethylation or transsulfuration, labeled as mechanism. It may not conclude that the genotype causes thrombosis, pregnancy loss, or a need for L-methylfolate. Document 20 approved no clinical sentence for that cluster.

**Conditions**

- Any homocysteine value used later is a laboratory result, not a genetic inference.
- Cofactor deficiency is a clinical input. It is not implied by the genotype.

**Limitations**

- Joint genotype rows in the interaction table are not validated rules.
- AHCY recessive disease statements need zygosity and a pathogenicity source (G-07) before they can be anything other than prose.

**Evidence**

ACMG, Hickey, Curry, Toriello, Genet Med 2013, PMID 23288205. Pathway databases not reviewed. Erratum not opened.

## Example 6 — Statin disposition needs more than one transporter

**Status:** hypothetical infrastructure with a retrieved boundary. CPIC statin guideline URL `https://www.clinpgx.org/guideline/PA166264281` was used in document 20 for SLCO1B1-specific rows. The full multi-gene figure was not re-read here.

**Available facts**

- SLCO1B1 rs4149056 genotype and stored sentences about simvastatin.
- ABCG2 is not a gene record.
- Document 20 did not approve a single simvastatin or atorvastatin sentence, because CPIC phenotype-specific limits, FDA section 2 or 3, and a DPWG annotation do not match the local wording.

**Required relationships**

- Drug → transporters that materially affect it. Simvastatin is not rosuvastatin.
- SLCO1B1 function → simvastatin exposure.
- ABCG2 function → rosuvastatin exposure, only after that gene and that CPIC edge are stored.
- Recommendation → phenotype-specific and source-specific.

**Inference**

No statin recommendation is derived in this audit. The infrastructure conclusion is narrower: an SLCO1B1 result can be a candidate input to a future simvastatin rule and is not, by itself, a rosuvastatin dose. The 20 mg rosuvastatin cap in the current CC cell depends on HCSC and Swissmedic text that was not extracted.

**Conditions**

- Phenotype from G-02, not from grouping TC and CC into one bullet.
- Myopathy history and dose already prescribed are clinical context.

**Limitations**

- Do not copy an SLCO1B1 rule onto PCSK9. PCSK9 dose reduction is `INSUFFICIENT EVIDENCE` in document 20.
- PMID 35152405 Figure 1 was not re-read, so alternative statin names from that figure are not listed here.

**Evidence**

CPIC recommendation rows for simvastatin and atorvastatin in the saved extract. FDA snapshot: simvastatin in section 2, atorvastatin 521 CC in section 3. DPWG annotation PA166182844 via ClinPGx only.

## Example 7 — Recessive disease is not a genotype-row side effect

**Status:** hypothetical infrastructure. No pathogenicity classification is assigned.

**Available facts**

- A prose statement that pathogenic AHCY variants can cause an autosomal recessive deficiency, and that heterozygotes are usually asymptomatic.
- A genotype table that also uses an ACMG column the closure audit does not treat as an ACMG classification.

**Required relationships**

- Variant → pathogenicity, from ClinVar or a laboratory classification with criteria, stored separately from the local column.
- Gene → disease → inheritance mode, from a validity source.
- Two alleles → in trans → affected status only if both are pathogenic and phase is known.
- One heterozygous pathogenic allele → carrier state, not diagnosis.

**Inference**

With the facts actually stored, the engine infers nothing about diagnosis. With the relationships above, it could distinguish carrier from affected. Those relationships are not in the database.

**Conditions**

- Phase or parental testing when two different variants are present.
- The transcript of the HGVS name.

**Limitations**

- “Usually asymptomatic” is not a guarantee. Penetrance is not stored.
- This example is not an instruction to report AHCY carrier status.

**Evidence**

The inheritance sentence is local prose in `data/group7_folate.txt`. ClinGen and OMIM were not opened for AHCY in this pass. Until they are, the prose stays unstructured and unpromoted.

## What every inference must return

When a future engine does fire, the explanation is part of the result:

- the input facts, including “not tested”;
- the relationship types used;
- the source and version of each fact;
- the evidence class;
- the conditions that were true;
- the conclusions that were refused because a condition or a source was missing.

A result without that trace is a stored sentence, which is what the system can produce today.
