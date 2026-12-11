# 34. CYP2D6 structural alleles

Accessed 23 November 2026. Sources are PharmVar gene-support PDFs and the PharmVar structural-variation tutorial. CPIC function values are from the 26 October 2026 function workbook already read in document 29. No dose is derived here.

## Sources

- PharmVar, “Read Me” for CYP2D6: `https://www.pharmvar.org/gene-support/Read%20Me_CYP2D6.pdf`. States M33388 errors and the 1846 versus 1847 shift. NG_008376.3 matches *1. NG_008376.4 (August 2018) adds 819 bp upstream and 1540 bp downstream and is otherwise identical. LRG_303 matches NG_008376.4.
- PharmVar, CYP2D6 variation document: `https://www.pharmvar.org/gene-support/Variation_CYP2D6.pdf`. *5 text below is taken from that PDF.
- Turner et al., Clin Pharmacol Ther 2023;114(6):1220–1237. doi:10.1002/cpt.3044. PMC10840842. Structural-variation tutorial.
- ClinVar VCV000016890 for one submitted *5 deletion interval. Not a universal breakpoint.
- CPIC allele-function workbook, Last-Modified 26 October 2026. Activity values only.

## *5, the deletion

Status: **Partially resolved.**

PharmVar’s variation PDF says CYP2D6*5 is a deletion of the entire CYP2D6 gene. The downstream repeat on that allele is called REPdel. The same paragraph says it is unknown whether every deletion called *5 has the same breakpoints. The database description is “deletion of the entire gene.”

The tutorial dates the allele to a large deletion described in people who were poor metabolizers and then named *5. It assigns activity value 0 for activity-score calculation. REP6 and REP7 are the repetitive elements involved. The tutorial gives those elements as chr22:42123192–42125972 and chr22:42135344–42138124 and says they are not believed to change function. It also says sequence variability inside REP elements of structural alleles has not been systematically characterized, so the tutorial’s drawings do not distinguish REP6, REP7, REP-DEL, and REP-DUP.

ClinVar VCV000016890 describes a deletion on GRCh37, NC_000022.10:g.(42519196_42521970)_(42531353_42534124)del, and cites literature including a 12.1 kb span and an 11.5 kb deletion. Those are published examples. They are not a single PharmVar breakpoint. The CPIC SNP definition grid has no nucleotide difference for *5, which is expected: a whole-gene deletion is not a SNV row. The function workbook’s “no function / activity 0” does not define the breakpoints.

Assay limit, from the tutorial: copy-number methods can show a missing gene. They do not by themselves prove that every missing copy has the same REPdel junction.

## Duplications and xN

Status: **Partially resolved.**

The variation PDF says duplicated copies carry a CYP2D6-like downstream region, and that laboratories use incompatible text such as `(*1/*1)x1`, `1N`, and `(*1/*5)1N`. It says there is no standard for that text.

The CPIC function workbook, read previously, separates:

| Row | Activity value | Clinical function | Evidence strength on that row |
|---|---|---|---|
| *1x2 | 2.0 | Increased function | Limited |
| *1x≥3 | ≥3.0 | Increased function | Limited |
| *2x2 | 2.0 | Increased function | Limited |
| *2x≥3 | ≥3.0 | Increased function | Limited |
| *4x2 and *4x≥3 | 0.0 | No function | Moderate |

GenomIQ’s `*1/*1xN` and `*1/*2xN` do not say whether N is 2 or at least 3. Those rows have different activity values. A duplication of *4 does not increase function. The tutorial warns that a TaqMan cluster shift at 1847G>A or 2851C>T can suggest which allele is duplicated, and that the shift is unreliable when only one heterozygous site is informative.

## Hybrids and tandems

Status: **Verified as categories from the tutorial. Individual switch regions were not re-sequenced here.**

The tutorial states:

- CYP2D7::CYP2D6 hybrids are collectively CYP2D6*13. They differ in switch region and are nonfunctional.
- CYP2D6::CYP2D7 hybrids include *36, *61, *63, *68, and *83. There is no single star for all of them, because an exon 9 conversion has not been shown to make every such hybrid nonfunctional.
- The star-allele region used by PharmVar is 6066 bp on NG_008376.4, positions 3436–9501 from the sequence start, or −1584 through 4482 from the ATG.
- Tandem examples in the function workbook include *36+*10 and *13+*1. A tandem is two gene copies in cis. It is not a multiplication of one star.

The tutorial says there is no HGVS rule it regards as adequate for these structures, and that PharmVar displays the locus in transcription order (CYP2D8–CYP2D7–CYP2D6), while the chromosome encodes the cluster on the reverse strand.

## What must not be inferred

A SNV table that lacks a row for *5 does not mean *5 is *1. A copy-number of three does not mean three copies of *1. A hybrid is not defined by rs3892097. None of these structures were given new breakpoints in this research.
