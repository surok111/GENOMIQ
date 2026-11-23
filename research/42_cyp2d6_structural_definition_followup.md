# 42. CYP2D6 structural definition follow-up

Accessed 23 November 2026. This adds to document 34. Official allele definitions are separated from examples of breakpoints.

Two PharmVar texts were open, and they do not use the same coordinate generation:

- Current structural description: “CYP2D6_Variation_v1.6,” `https://www.pharmvar.org/gene-support/Variation_CYP2D6.pdf`, together with Turner and colleagues, Clin Pharmacol Ther 2023, PMC10840842, `https://pmc.ncbi.nlm.nih.gov/articles/PMC10840842/`.
- Legacy catalog: `https://www.pharmvar.org/htdocs/cyp2d6.htm`. This is the pre-transition Human P450 page. It still uses M33388-style numbers, including 1846 rather than 1847. It is a source for historical structure names. It is not the current coordinate standard. Document 33 established that difference.

The live PharmVar allele grid remained inaccessible.

## *5

Status: **partially verified. Conflicting lengths, one official class.**

The variation PDF defines *5 as deletion of the entire CYP2D6 gene and says it is unknown whether every allele called *5 has the same breakpoints. The legacy page says “CYP2D6 deleted” and gives the size as “11.5 or 13,” citing Gaedigk and colleagues 1991 and Steen and colleagues 1995. Those two sizes are already more than one length. ClinVar’s GRCh37 interval, recorded in document 34, is one submitted example.

The official definition that can be stored is “whole gene deleted.” A single junction coordinate cannot. The 11.5 kb and 13 kb figures are published examples, not a chosen breakpoint.

## *1 and *2 duplications, and higher copy number

Status: **partially verified. No unique breakpoint.**

The 2023 tutorial states that duplications and multiplications do not receive their own star alleles. *1x2 is two copies of the *1 haplotype. *1x≥3 is three or more. The same split exists for *2. The CPIC function rows that distinguish activity 2.0 from activity ≥3.0 were already read in document 29. Those rows are function values. They do not contain a breakpoint.

The legacy page lists some named duplication or tandem structures, including *4X2 and *36 in a duplicated or tandem arrangement. A duplicated *4 is still a *4 sequence. It is not an increased-function allele. No page opened here gave one genomic interval that defines every *1 duplication.

The local token xN does not say whether the copy number is 2 or at least 3.

## Hybrids

Status: **partially verified** for the class and the switch description below. Individual junction bases were not re-sequenced.

From the variation PDF and the tutorial:

- *13 is the consolidated name for CYP2D7::CYP2D6 hybrids. The legacy page says they share a CYP2D7-derived exon 1 with 137_138insT, which shifts the reading frame, and that the switch back to CYP2D6 differs by suballele. Some switch regions cannot be assigned to one gene because the sequence is shared. There is no single diagnostic SNP. Former names *16, *66, *67, *76, *77, *78, *79, and *80 were folded into *13 suballeles on that legacy page. The tutorial assigns activity value 0 to the class.
- *36 is a CYP2D6::CYP2D7 structure. The variation PDF says the switch is within or upstream of exon 9, and that *36 has been described both as an embedded exon 9 conversion and as a true switch to CYP2D7. Those are two structures under one star. The legacy page lists a singleton and a duplicated or tandem form, both with conversion to CYP2D7 in exon 9, and uses the old 4180G>C numbering.
- *61, legacy page: 3384A>C and CYP2D7 sequence from intron 7 onward. Cited to Kramer and colleagues 2009.
- *63, legacy page: an intron 1 conversion with CYP2D7 at positions 214–245, plus CYP2D7 sequence from exon 8 onward, on a *2-like background. Cited to Kramer and colleagues 2009. The position numbers are the legacy count.
- *68, variation PDF and legacy page: switch in intron 1, CYP2D7 from intron 1 onward. *68A and *68B are described as similar but not identical switches. *68 has been found in tandem with *4. The tutorial says it cannot be excluded as a singleton. An exon-9-only assay can call *68+*4/*5 as if it were *4/*5. That is a detection limit, not a change in the definition.
- *83 is named by the tutorial as one of the CYP2D6::CYP2D7 hybrids. It does not appear on the legacy page that was opened, and the variation-PDF extract that was read did not give its switch. The switch region is **unresolved**.

None of these hybrid definitions was inferred from a SNV table. The SNV positions on the legacy page are markers that travel with the structure. They are not the breakpoint.
