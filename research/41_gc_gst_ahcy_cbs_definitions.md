# 41. GC, GSTM1, GSTT1, AHCY, and CBS

Accessed 23 November 2026. Molecular definitions only.

## GC haplotypes

Status: **partially verified.**

dbSNP build 157, released 3 September 2024. GC is on the minus strand.

- rs7041, `https://www.ncbi.nlm.nih.gov/snp/rs7041`. GRCh38.p14 chr4:71752617. Forward alleles A>C, A>G, A>T. On NM_000583.4 the coding changes are c.1296T>G and c.1296T>A, both NP_000574.2:p.Asp432Glu, and synonymous c.1296T>C. NP_001191236.1 numbers the same residue Asp451.
- rs4588, `https://www.ncbi.nlm.nih.gov/snp/rs4588`. GRCh38.p14 chr4:71752606. Forward alleles G>A, G>C, G>T. On NM_000583.4, c.1307C>A is p.Thr436Lys, c.1307C>G is p.Thr436Arg, and c.1307C>T is p.Thr436Met. NP_001191236.1 uses residue 455.

Because the gene is on the minus strand, coding T is genomic A, coding G is genomic C, coding C is genomic G, and coding A is genomic T.

The three common haplotypes, written on NM_000583.4, match the combinations in the papers opened in task 33 (Int J Mol Sci 2022, `https://www.mdpi.com/1422-0067/23/2/933`, and PMC4366041):

| Name | Coding alleles | Protein on NP_000574.2 | Genomic forward alleles |
|---|---|---|---|
| Gc1f | c.1296T + c.1307C | Asp432, Thr436 | rs7041 A + rs4588 G |
| Gc1s | c.1296G + c.1307C | Glu432, Thr436 | rs7041 C + rs4588 G |
| Gc2 | c.1296T + c.1307A | Asp432, Lys436 | rs7041 A + rs4588 T |

A preprint that writes Gc1f as rs7041(A) and rs4588(G) is using the genomic forward letters. Papers that write rs7041(T) and rs4588(C) are using the coding letters. They are the same haplotypes. The genomic combination C+T, which would be Glu plus Lys, is the combination those papers describe as unobserved. That frequency claim was not re-counted from a genome database here.

The local file says the isoforms come from codons 416 and 420 of exon 11. Those numbers are not 432 and 436. Both numbering systems exist in the literature. They are not interchangeable on NP_000574.2. The rs id plus the NM_000583.4 change is the definition to keep. The isoform name is the haplotype, not a star allele.

Other alleles at these two rs ids (synonymous 1296T>C, Thr436Arg, Thr436Met) are not Gc1s or Gc2.

## GSTM1

Status: **partially verified.**

Source: Xu, Kelsey, Wiencke, and colleagues, “Characterization of the Human Class Mu Glutathione S-Transferase Gene Cluster and the GSTM1 Deletion,” Journal of Biological Chemistry, `https://www.jbc.org/article/S0021-9258(18)93759-2/fulltext`.

The paper maps the cluster as GSTM4–GSTM2–GSTM1–GSTM5. The null deletion is a recombination between a left repeat, about 5 kb downstream of GSTM2 and 5 kb upstream of GSTM1, and a right repeat, about 5 kb downstream of GSTM1. Homozygous deletion replaces 10.3 kb and 11.4 kb HindIII fragments with a 7.4 kb fragment. The same novel fragment was seen in 13 unrelated people (20 null alleles), which the authors take as evidence that most null alleles use those two regions.

The sequenced junction is more than 99 percent identical to both flanking repeats across 2.3 kb. The paper states that the crossover cannot be localized inside that 2.3 kb. There is no single-base breakpoint to store.

The same paper does not define a partial GSTM1 deletion as the common null allele. “Null” in that source means the gene is absent between those repeats. A later paper, Saitou and colleagues, Genome Biology and Evolution 2018, PMC5918908, also could not place the human breakpoint at one base and describes a junction PCR of about 12 kb versus a 215 bp product from the non-deleted gene, with a beta-globin control. A reaction that only tries to amplify GSTM1, and that has no control amplicon, cannot tell zero copies from a failed assay. Copy number 2, 1, and 0 are different genotypes. The local labels non-null/non-null, non-null/null, and null/null require a method that counts copies. They are not one sequence allele.

## GSTT1

Status: **partially verified. Primary breakpoint paper not opened.**

Butler and colleagues, PMC3399270, state that the GSTT1 null allele comes from recombination of two 403 bp flanking repeats and deletes about 54 kb, including the whole GSTT1 gene. That is a secondary statement. The primary sequence paper was not opened in this pass, so the 54 kb figure and the 403 bp repeats are not copied here as a verified breakpoint. OMIM *600436 gives a cytogenetic band, not a deletion junction.

The same assay limit applies. A missing PCR product without a control is not proof of zero copies. The local null label is a copy-number class, not a fully defined allele.

## AHCY Y328C

Status: **no authoritative definition found** for tyrosine-to-cysteine at residue 328.

The variant that was found at that residue is a different amino acid. ClinGen Allele Registry CA9820806, `https://reg.clinicalgenome.org/redmine/projects/registry/genboree_registry/by_canonicalid?canonicalid=CA9820806`:

- NM_000687.4:c.982T>G, MANE Select, NP_000678.1:p.Tyr328Asp
- GRCh38 NC_000020.11:g.34285625A>C
- GRCh37 NC_000020.10:g.32873431A>C
- NG_012630.2:g.31178T>G
- Other transcripts move the residue: NM_001161766.2:c.898T>G is p.Tyr300Asp, and NM_001322086.2:c.988T>G is p.Tyr330Asp

NM_000687.4 is the current MANE transcript, version dated in the NCBI nucleotide record as replacing NM_000687.3 on 23 November 2018. A published case uses c.982T>G, p.Tyr328Asp, together with p.Tyr143Cys (Science.gov summary of the 2015 report). No page opened in this pass defined p.Tyr328Cys or assigned it an rs id.

The local designation Y328C is therefore not the same molecular allele as Y328D. It is left unchanged. It is not unambiguous.

## CBS 844ins68

Status: **partially verified.**

ClinVar RCV000624930.1, `https://www.ncbi.nlm.nih.gov/clinvar/RCV000624930.1/`, last evaluated 27 June 2016:

- Preferred name NM_000071.2:c.832_833ins68
- GRCh38 chr21:43063074–43063075
- GRCh37 chr21:44483184–44483185
- No rs id in that record

The NCBI gene page for CBS, accessed the same day, lists the current isoform-1 transcript as NM_000071.3 and the genomic RefSeqGene as NG_008938.1. The insertion was not re-mapped onto NM_000071.3.

The historical name 844ins68 is the older cDNA count. Sperandeo and colleagues, Journal of Biological Chemistry, describe it as a 68 bp duplication of the intron 7 / exon 8 junction, often carrying the deficiency variant T833C in the upstream copy, with the insertion spliced out of the mature mRNA so that a normal transcript can be produced. `https://doi.org/10.1074/jbc.m208107200`. That paper separates the insertion, which is a polymorphism, from T833C, which is a deficiency variant when it is retained.

The inserted sequence itself was not copied. The local name is unambiguous as this historical insertion only when the source is the 68 bp exon 8 duplication. It is not unambiguous as a current HGVS string until the transcript version is fixed, because the opened ClinVar name is on NM_000071.2 and the current gene record is NM_000071.3.
