# Group 8 dossiers — carcinogen metabolism and TP53

Accessed 2026-11-23. NAT2 is the one gene in this group with a current CPIC dose guideline. The glutathione transferases and CYP1A1 do not have one in the catalog retrieved. TP53 Pro72Arg must not be mixed with Li-Fraumeni hotspot variants.

## CYP1A1

### Current GenomIQ coverage

`data/group8_onco.txt`. Haplotypes `*1/*1`, `*2A/*2A`, `*2C/*2C`, `*2B/*2B`. Section 1.3, pharmacogenetics, is empty. Section 1.4 has 11 recommendation bullets.

### External findings

CYP1A1 is absent from the CPIC gene table and the FDA associations table retrieved 2026-11-23. No CPIC guideline. Star names of this older MspI / Ile462Val style were not re-validated against PharmVar. The legacy nomenclature page that was opened was CYP2D6, not CYP1A1.

### Gap class

Haplotype labels are present. Defining variants, phase, and allele function were not retrieved from a current allele authority. Empty section 1.3 is an accurate reflection of the missing guideline, not a parsing failure by itself.

### Conflicts

None in CPIC or FDA.

### Limitations

Carcinogen-activation epidemiology was not re-reviewed. It is not a prescribing guideline.

### Proposed addition, not approved

Do not add a drug dose. If the star names are kept, attach the defining variants from a cited nomenclature source later.

### Review

Required if cancer-risk bullets are shown as clinical screening advice.

## NAT2

### Current GenomIQ coverage

The header is slow versus rapid acetylator. Genotypes include `*1/*1`, `*4/*4`, `*4/*5`, `*4/*6`, `*5/*5`, `*6/*6`, `*5/*6`, and `*7B` combinations. Substrates named in the file include isoniazid, hydralazine, sulfonamides, and tobacco carcinogens. A CPIC hydralazine dose table is not present. Six recommendation bullets.

### External findings

NAT2 is in the CPIC gene table. Eight pairs: one level A used for a recommendation, hydralazine. Other pairs are B/C or C and are not recommendations.

Guideline `NAT2 and Hydralazine`, id 6478852, version 19, ClinPGx `PA166416361`, URL `https://www.clinpgx.org/guideline/PA166416361`.

Recommendation text downloaded 2026-11-23:

- Rapid metabolizer, Moderate: consider a starting total daily dose of at least 75 mg. Titrate up to 300 mg total daily dose as tolerated. Rapid metabolizers typically require a 50–100 percent higher maintenance dose than poor metabolizers.
- Intermediate metabolizer, Moderate: the same starting and titration sentence, with the same 50–100 percent comparison.
- Poor metabolizer, Moderate: initiate at a total daily dose of 40 to 75 mg. Titrate carefully. Use caution with total daily doses of 200 mg or more.
- Indeterminate: no recommendation.

FDA associations table: amifampridine and amifampridine phosphate, NAT2 poor metabolizers, are in section 1, with lowest recommended starting doses. Hydralazine is listed as "Nonspecific (NAT)", poor metabolizers, higher systemic concentrations. Isoniazid is also "Nonspecific (NAT)". The FDA hydralazine row does not contain the CPIC milligram ranges above.

### Gap class

Acetylator phenotypes are present. The CPIC hydralazine doses are missing. Amifampridine is missing. Defining variants for `*4`, `*5`, `*6`, and `*7` were not retrieved from an allele database. `*1` and `*4` both appear as normal-looking genotypes and need a nomenclature note before they are treated as interchangeable.

### Conflicts

CPIC gives NAT2-specific hydralazine doses and a Moderate classification. FDA describes hydralazine under nonspecific NAT and does not state those doses. Both can be stored. Neither should be rewritten as the other. Isoniazid remains an FDA nonspecific-NAT pharmacokinetic statement, not a CPIC NAT2 guideline in the catalog retrieved.

### Limitations

DPWG isoniazid recommendations were not retrieved. Allele frequencies by ancestry were not retrieved. Slow-acetylator panels miss alleles that are more common in some populations; that limitation is stated without inventing the missing allele list.

### Proposed addition, not approved

Add the four CPIC hydralazine statements with classification Moderate and guideline version 19. Add the FDA amifampridine rows as FDA section 1, separate from hydralazine. Do not convert isoniazid into a NAT2 dose table without a retrieved guideline.

### Review

Required before hydralazine doses are displayed. Heart-failure dosing is a clinical decision.

## GSTP1

### Current GenomIQ coverage

Ile105Val genotypes `AA`, `AG`, `GG`, with a frequency column. Section 1.3 is empty. Eight recommendation bullets.

### External findings

GSTP1 is in the CPIC gene table. Five pairs, non-removed level D, none used for a recommendation. No CPIC guideline. FDA associations table: no GSTP1 row.

### Gap class

A single-variant genotype is present. Chemotherapy response claims in the bullets were not re-sourced and have no CPIC recommendation behind them.

### Conflicts

None between CPIC and FDA.

### Limitations

Ile105Val does not describe the second common codon 114 variant or haplotype phase. That limitation was not quantified here.

### Proposed addition, not approved

No dose. Label bullets that lack a PMID as unverified.

### Review

Required if a platinum or other cytotoxic dose is tied to Ile105Val.

## GSTM1

### Current GenomIQ coverage

Copy-number genotypes `non-null/non-null`, `non-null/null`, `null/null`. Section 1.3 is empty. Seven recommendation bullets.

### External findings

GSTM1 is in the CPIC gene table. Two pairs, both level D, not recommendations. No CPIC guideline. FDA table: no GSTM1 row.

### Gap class

The deletion model is the right biological model, and the file uses it. Gene dose beyond present/absent, and distinction from a failed assay, are not specified. No drug guideline was found.

### Conflicts

None in CPIC or FDA.

### Limitations

Copy-number assays cannot separate one copy from two copies unless the method says so. The local three-row table implies that distinction. The method is not stated.

### Proposed addition, not approved

State the assay limitation. No dose.

### Review

Required if null status is used to change cancer screening or chemotherapy.

## GSTT1

### Current GenomIQ coverage

The same three deletion genotypes as GSTM1. Empty pharmacogenetics section. Eight recommendation bullets.

### External findings

GSTT1 is absent from the CPIC gene table and the FDA associations table retrieved 2026-11-23.

### Gap class

Deletion genotypes are present. No guideline was found. Interaction with GSTM1 is mentioned in this literature class and was not re-quantified.

### Conflicts

None in the sources retrieved.

### Limitations

Same assay-copy limitation as GSTM1.

### Proposed addition, not approved

No dose.

### Review

Same boundary as GSTM1.

## TP53

### Current GenomIQ coverage

Pro72Arg genotypes `CC`, `CG`, `GG`. A second table lists R175H, R248Q, R273H, and R282W as hotspot variants with an ACMG column. Pharmacogenetics section is empty. Twelve recommendation bullets.

### External findings

TP53 is in the CPIC gene table. Two pairs were returned and both appear removed or without a usable level; neither is a recommendation. No CPIC guideline lists TP53. FDA associations table: no TP53 row.

Pro72Arg is a common coding polymorphism. R175H, R248Q, R273H, and R282W are cancer hotspot variants. This pass did not re-classify them in ClinVar. They are not pharmacogenetic star alleles, and they do not belong in the same interpretation path as Pro72Arg.

### Gap class

Both variant classes are named, which is useful only if they stay separate. Germline Li-Fraumeni interpretation, somatic tumor interpretation, and a common polymorphism are three different reports. None was verified from a current TP53 guideline in this pass. No drug dose was found.

### Conflicts

The ACMG column on hotspot rows may look like a completed classification. It was not checked against ClinVar in this pass, so it is unverified rather than confirmed.

### Limitations

ClinGen TP53 guidance was not retrieved. Hotspot rows can be somatic or germline; the file does not carry that distinction as a structured field.

### Proposed addition, not approved

Split the polymorphism from the hotspot list. Do not add a chemotherapy dose. Send hotspot results to a cancer-genetics review queue rather than the pharmacogenetic matcher.

### Review

Required. A pathogenic TP53 result is not a nutrigenetic or dosing result.
