# 197. Architecture options comparison

Accessed 23 November 2026. Design recommendation only. No database was created and no engine was installed.

## The three options

| | A. Normalized relational | B. Relational core with explicit relationship and rule tables | C. Relational core plus a graph database |
|---|---|---|---|
| Idea | Third normal form tables. Relationships are foreign keys only. Rules live in application code | The same tables, plus first-class rule versions, claim links, and the typed relationship tables in document 188 | Clinical entities in PostgreSQL. Traversal of gene–variant–drug paths in Neo4j or a similar server |
| Rules | If-then hidden in Python | Rows that the evaluator in document 193 reads | Either still in PostgreSQL, or duplicated in the graph |

Option A is the smallest schema. Option B is option A plus the objects that must be versioned and audited as data. Option C adds a second store.

## Comparison

| Criterion | A | B | C |
|---|---|---|---|
| Integrity | Foreign keys are strong. A rule that is only code can drift from the rows | Foreign keys remain. Check constraints reject `label_only` alleles inside a reviewed rule and reject a missing partner default | Two stores can disagree. A graph edge without the relational constraint is a second, weaker integrity regime |
| Query complexity | Joins for identity are ordinary. Historical “why did this report say this” requires reading git, because the rule was code | Joins are longer and explicit. The explanation query is a join from interpretation result to rule version to passage | Path queries look shorter. The audit query still has to join back to PostgreSQL for versions, licenses, and review |
| Provenance | Possible, if every column carries a snapshot id. Easy to forget on a code path | Passage and snapshot ids are required on claims and on rule versions | Provenance is not a native graph feature. It would be properties that must be kept in lockstep with PostgreSQL |
| Versioning | Row versions are possible. Code versions are git commits, which the report does not store today. Document 130: the load records no parser version | Publication lists rule-version ids. The same input and the same publication replay | Graph “current” pointers fight immutable versions unless the graph is also snapshotted. That doubles the version machinery |
| Auditability | Good for entity edits. Weak for “which branch of code fired” | `kb_audit` plus rule-version ids. The condition row is data | Audit must cover two systems. Document 158 already requires one backup set for files and PostgreSQL. A third store widens that requirement |
| Performance | The 44-gene corpus and a few hundred rules are small. PostgreSQL is sufficient | Same. Rule evaluation is a lookup, not a graph traversal over the human genome | A graph engine’s advantage appears at large hop counts. The executable hops here are short: variant to allele to diplotype to class to one recommendation. Document 191’s combinations are two or three inputs, not a path search |
| Operational burden | One database, already in the repository | One database. More tables. No new process | A second service, backups, and a sync job. Document 158 refused a new server until a tier-1 file is pinned. This option violates that refusal |
| Migration | Map `kb_*` into tables. Rules stay in `interpreter.py` | Map `kb_*` as locators. Rules are drafted beside them. Legacy matcher keeps running | The same relational migration, plus a graph load that can drift |
| Maintainability | Familiar. Clinical changes require a developer and a deploy | A reviewer can see a rule row. Application code is the evaluator, which is generic | Two query languages. The team must decide which store is authoritative when they differ |
| Extensibility | A new relationship is a migration. That is acceptable and visible | A new typed table is a migration. The closed catalogue in document 188 wants that friction | New edge types are easy to add and easy to leave untyped. The task forbids untyped relationships |

## Recommendation

Option B. PostgreSQL holds entities, typed relationship tables, claims, and rule versions. The evaluator is ordinary code that only reads those rows. Option A leaves the normative if-then in code, which is the current `interpreter.py` problem: `KNOWN_VARIANTS` and hardcoded alerts have no passage id. Option C pays for path queries the rules do not need. Gene–drug–guideline navigation is a foreign key from a rule version to a drug and a passage, not a reason to traverse an open graph at runtime.

Trade-off that is accepted: rule-table joins are more verbose than a Cypher path, and adding a relationship type is a schema change. That friction is the integrity control. A JSONB blob for “the whole rule” is rejected inside option B as well, because it would hide the missing-data behavior from constraints. Child tables for inputs, conditions, and outputs are the point of B.

Trade-off that is not accepted: running phenotype assignment inside the database as a web of triggers. Triggers would be a second, hard-to-version engine. The evaluator stays a pure function of a publication id.

## What this does not deploy

No extension install, no new port, no graph license, and no move of `kb_*` into the new schema. Implementation remains a separate approval. The FUT2 mis-link and the missing HGNC snapshot block even an option-B load of gene identity.

## Fit to principles

Option B is the only one of the three that stores missing-data behavior, conflict behavior, and evidence class as rows the publication can pin. That is the requirement that a report name the knowledge version and the rule version. Option A can pin entity versions and still change the result by changing code. Option C can pin them only if the graph is forbidden from deciding anything the relational rule did not already decide, in which case the graph is a cache and not part of the foundation.
