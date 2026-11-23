# 104. Structured knowledge and free text

Accessed 23 November 2026. Structure is allowed only where a source already makes a bounded statement. A structured field must not be stronger than that statement.

| Category | Representation | Why |
|---|---|---|
| Allele function category | Structured, with system and version. Original wording kept beside it | The CPIC labels are closed sets. Local synonyms such as “intermediate function” for SLCO1B1 are not members of that set and must not be normalized into “decreased” without a diplotype |
| Activity value | Structured number plus source version | 0, 0.5, 0.25, and 1 are table values. 0.75 stays a separate, unpublished value, not an overwrite |
| Diplotype | Structured only after the cell is split and each token is identified | A cell that lists three diplotypes is not one structured phenotype |
| Single-variant genotype | Structured variant observation | 521 TT/TC/CC can be stored. They do not gain a phenotype field |
| Phenotype class | Structured output of a named rule | Only for systems that have a class list. Not for warrior/worrier, ultra-slow, or percent activity |
| Drug recommendation that quotes a read guideline table | Structured rule output, linked to the table row | The phenytoin order and the amitriptyline cells that were read |
| Drug sentence that cites FDA, EMA, or HCSC | Free text until the label is opened | A structured “mandatory” flag would be stronger than the evidence |
| Partner gene | Structured precondition on the rule | “NUDT15 normal” is a precondition, not a stored result |
| Missing partner | Structured failure state from document 65 | Never a normal phenotype |
| Contraindication | Structured only when the guideline row says avoid or do not use, with its strength | Local “противопоказан” that was not matched to a row stays text |
| Assay limitation | Structured capability flags from document 62 | Prose can explain them. The flag is what the rule reads |
| Clinical uncertainty | Structured state: indeterminate, conflicting, or optional strength | The CPIC word Optional stays Optional. It is not converted to Strong |
| Biological explanation | Free text, linked to the gene or pathway | Mechanism is not a rule |
| Association row | Free text until the paper is opened. After that, a structured association may cite effect size, interval, n, and population if the paper states them | Inventing those fields from a local p value alone is not allowed |
| Warning that contradicts a table | Not structured as a current warning | The clopidogrel bleeding sentence is an example. It can remain as a historical local string |

Both, with a link, is the usual end state for a guideline row: the original sentence stays, and the structured fields are the parts a rule may read. Informational only is the end state for the 567 rows, the folate sums, and the nickname phenotypes.

Splitting a cell is a future editorial act. This audit does not split any source row.
