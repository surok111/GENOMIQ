# HLA-B

Source note: group9.md. Accessed 2026-11-23. Research only. Not an approved change to GenomIQ.

### Current GenomIQ coverage

`data/group9_HLA-B.txt`. Genotype rows distinguish `*15:02` from negative combinations with HLA-A `*31:01`, and from a row about continued use after three months. Drugs: carbamazepine, oxcarbazepine, phenytoin, lamotrigine. The file already says other level A pairs exist for abacavir, allopurinol, phenytoin, and fosphenytoin and that they concern other alleles.

### External findings

Actionable CPIC drugs: abacavir, allopurinol, carbamazepine, fosphenytoin, oxcarbazepine, phenytoin.

Guidelines:

- Carbamazepine and oxcarbazepine, with HLA-A, id 100423, version 72, `https://www.clinpgx.org/guideline/PA166251448`.
- Abacavir, id 100421, version 72, `https://www.clinpgx.org/guideline/PA166251444`. Downloaded recommendations: one Strong row to use standard dosing, and one Strong row, "Abacavir is not recommended."
- Allopurinol, id 100422, version 72, `https://www.clinpgx.org/guideline/PA166251446`. Downloaded recommendations: one Strong row for standard dosing, and one Strong row, "Allopurinol is contraindicated."
- Phenytoin is also in the CYP2C9 / HLA-B guideline.

The downloaded abacavir and allopurinol rows did not include the phenotype string in the compact print. The alleles are the established CPIC alleles for those two drugs, and the local file already names them: `*57:01` for abacavir and the allopurinol allele is `*58:01`. This pass confirms the recommendation sentences and the guideline URLs. It does not paste a phenotype field that was empty in the compact extract. The FDA table does name the alleles:

- Section 1: abacavir, HLA-B `*57:01` positive, do not use.
- Section 1: carbamazepine, `*15:02` positive, avoid use unless potential benefits outweigh risks.
- Section 1: fosphenytoin and phenytoin, `*15:02` positive, consider avoiding them as alternatives to carbamazepine.
- Section 1: lamotrigine, `*15:02` positive, weigh risks and benefits.
- Section 2: allopurinol, `*58:01` positive, higher risk of severe skin reactions. The FDA section 2 sentence does not say "contraindicated."
- Section 2: oxcarbazepine, `*15:02` positive, higher risk of severe skin reactions.
- Section 2: pazopanib, `*57:01`, possible liver-enzyme elevation, monitor regardless of genotype. Pazopanib is not in the local HLA-B drug table.

CPIC carbamazepine recommendations were downloaded for carbamazepine and oxcarbazepine only. Lamotrigine is not in that CPIC drug list.

### Gap class

`*15:02` is matched. `*57:01` and `*58:01` are named in prose and are absent as genotype rows, so a positive result for those alleles will not match a recommendation. HLA-A `*31:01` is mentioned and HLA-A is not a gene record. Negative predictive value depends on the typing method and the population. That limitation is not quantified here.

### Conflicts

Allopurinol: CPIC Strong "contraindicated" versus FDA section 2 "higher adverse reaction risk," without the word contraindicated in the retrieved table. Carbamazepine: CPIC avoidance for a naive `*15:02` carrier versus the FDA wording "avoid use unless potential benefits outweigh risks." Oxcarbazepine is a CPIC Strong drug in the downloaded set and an FDA section 2 row. Lamotrigine is FDA, not in the CPIC carbamazepine recommendation extract. These are scope and strength differences. They need review before one sentence replaces another.

### Limitations

Allele ambiguity strings and two-field versus four-field resolution were not modeled. DPWG was not retrieved. A negative `*15:02` test does not exclude `*57:01` or `*58:01`.

### Proposed addition, not approved

Add separate genotype records for `*57:01` and `*58:01`, each with CPIC and FDA statements stored separately. Keep lamotrigine and pazopanib as FDA statements. Do not copy the carbamazepine "do not use" sentence onto lamotrigine.

### Review

Required. Severe cutaneous reactions and abacavir hypersensitivity are the clinical harms.
