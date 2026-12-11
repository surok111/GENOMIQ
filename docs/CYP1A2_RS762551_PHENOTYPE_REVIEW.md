# CYP1A2 rs762551 phenotype label — pending source review

Status: pending clinical/source review. The knowledge base was not changed.

## Records

Both statements are in the authored source `data/group5_pharmaco.txt` and in the parsed file `data/parsed_knowledge_base_clean.json`.

- Gene header: `CYP1A2 — Кофеин и психотропные средства`
- Section 4.2, title `Генотипы`, bullet: `AC / CC (Медленный метаболизатор): Кофеин долго циркулирует в крови...`
- Section 4.3, title `Таблица генотипов CYP1A2 (rs762551)`, row `AC`: phenotype `Промежуточный метаболизатор`
- Same table, row `CC`: phenotype `Медленный метаболизатор`

The section 4.3 drug table cites PharmGKB Level 3, DPWG, EMA, FDA, and PMIDs for individual drug rows. The closing line of that section is: `ClinPGx (PharmGKB) PA27093, DPWG, FDA/EMA Labels`, with the note that CYP1A2 is not a CPIC gene and the annotations are Level 3. Section 4.2 has no separate citation. The rsID named for the gene is rs762551 (-163C>A).

## What the project files do not establish

No file in this repository shows which external guideline, table, or PMID assigned `AC` to the slow label versus the intermediate label. The two labels disagree inside the same authored source. PA27093 identifies the gene record; it is not, in these files, a quotation that resolves the AC phenotype.

## Proposed correction, not applied

If a traceable source agrees with the genotype table, change only the section 4.2 bullet so `AC` is described as intermediate and `CC` remains slow. Do not apply that edit until the source is identified. The interpreter keeps the genotype-table phenotype for a matched `AC` result and does not let the section 4.2 bullet override it.
