# 40. rs variant and transcript audit

Accessed 23 November 2026.

Source for every row below: dbSNP RefSNP report, current build 157, released 3 September 2024. Alleles are the forward-strand alleles printed at the top of the page. The URL is `https://www.ncbi.nlm.nih.gov/snp/` plus the rs id. GRCh38.p14 is the assembly of the anchor position. GRCh37 coordinates were not extracted from these pages, so they stay unresolved.

A second transcript is listed only when it changes the consequence or the c. number. Many pages contain further transcripts. “Verified” here means the row was read. It is not a function assignment.

## Pages opened

| rs | Gene and strand | GRCh38.p14 | Forward alleles | Transcript used | Coding or noncoding HGVS | Protein | Disposition |
|---|---|---|---|---|---|---|---|
| rs762551 | CYP1A2, plus | chr15:74749576 | C>A, C>G | NM_000761.5 | c.-9-154C>A, and C>G. Intron | none | partially verified. Local “-163C>A” is an older number |
| rs1048943 | CYP1A1 | chr15:74720644 | T>A, T>C, T>G | NM_000499.5 and NM_001319217.2 | c.1384A>G is p.Ile462Val. Also A>T and A>C | Ile462Val, Phe, Leu | verified for the valine allele. *2C is that allele |
| rs4646903 | CYP1A1 | chr15:74719300 | A>G, A>T | NM_000499.5 | downstream of the transcript. c.* number not filled in the extracted row | none | partially verified |
| rs2228570 | VDR, minus | chr12:47879112 | A>C, A>G, A>T | NM_000376.3 | c.2T>C, c.2T>G, c.2T>A | initiator methionine | partially verified. Other VDR transcripts were not extracted |
| rs1805087 | MTR, plus | chr1:236885200 | A>G | NM_000254.3 | c.2756A>G | Asp codon GAC to Gly. Also NM_001291940.2:c.1535A>G and NM_001291939.1:c.2603A>G | verified. Residue number not copied |
| rs1801394 | MTRR, plus | chr5:7870860 | A>G | NM_002454.3 and NM_024010.4 | c.66A>G | Ile codon ATA to Met. NM_024010.2 uses c.147A>G | verified. Residue number not copied |
| rs1205 | CRP, minus | chr1:159712443 | C>T | NM_000567.3 | c.*1082G>A. Also NM_001329057.2:c.*374G>A and NM_001329058.2:c.*148G>A | none, 3' UTR | verified |
| rs1800562 | HFE, plus | chr6:26092913 | G>A, G>T | NM_000410.4 | c.845G>A and c.845G>T | p.Cys282Tyr and p.Cys282Phe. Same c. numbers on NM_001300749.2 and NM_001384164.1 | verified. C282Y is the A allele |
| rs1799945 | HFE, plus | chr6:26090951 | C>G, C>T | NM_000410.4 | c.187C>G and c.187C>T | p.His63Asp and p.His63Tyr. Several other HFE transcripts place this base in an intron | verified for NM_000410.4. Transcript-dependent |
| rs1799963 | F2, plus | chr11:46739505 | G>A | NM_000506.5 | c.*97G>A. Same on NM_001311257.2 | none, 3' UTR | verified. Local G20210A is an older coordinate |
| rs6025 | F5, minus | chr1:169549811 | C>A, C>G, C>T | NM_000130.5 | c.1601G>A, G>C, G>T | arginine codon to glutamine, proline, or leucine | verified for the three coding alleles. Factor V Leiden is the glutamine allele. Residue number not copied |
| rs1801131 | MTHFR, minus | chr1:11794419 | T>A, T>C, T>G | NM_005957.5 | c.1286A>C, A>G, A>T | glutamate codon to alanine, glycine, or valine | verified. A1298C is the alanine allele. The 1298 number is older than c.1286 |
| rs7041 | GC, minus | chr4:71752617 | A>C, A>G, A>T | NM_000583.4 | c.1296T>G and T>A are p.Asp432Glu. T>C is synonymous | p.Asp432Glu on NP_000574.2. NP_001191236.1 uses p.Asp451Glu | verified. See document 41 |
| rs4588 | GC, minus | chr4:71752606 | G>A, G>C, G>T | NM_000583.4 | c.1307C>A is p.Thr436Lys. Also C>G (Arg) and C>T (Met) | p.Thr436Lys on NP_000574.2. NP_001191236.1 uses residue 455 | verified. See document 41 |

Strand rule used when a paper and dbSNP disagree: dbSNP forward alleles are genomic. If the gene is on the minus strand, the coding letter is the complement of the forward letter.

## Key variants whose pages were not opened

Disposition for each: **unresolved** as an HGVS definition in this pass. An earlier esummary, where one existed, only confirmed that an rs id is on a gene. It did not supply a transcript.

- SOD2: rs4880, and the local G181V without an rs, plus rs2758339, rs5746136, rs7754103
- CAT: rs1001179, rs10836235, rs7943316, and the named indels
- GPX1: rs1050450
- NQO1: rs1800566, rs10517, rs1131341, rs2917670, rs2917677
- IL6: rs1800795, rs1800797, rs1800796, and the other rs ids in the key-variant line
- TNF: rs1800629, rs361525, rs1799724, rs1799964, rs1800630, and the other rs ids in that line
- VDR other than FokI: rs1544410, rs731236, rs7975232, rs11568820, and the annotation-only rs ids
- MTHFD1: rs2236225
- FUT2: rs601338, rs492602, rs602662, and se2, se3, se4, se5
- LPL: rs328, rs320, rs1801177, rs268
- PCSK9: rs11591147, rs505151, rs7552841
- ACTN3: rs1815739
- MCM6: rs4988235
- COMT: rs4680
- FTO: rs9939609
- PPARG: rs1801282
- GSTP1: rs1695, rs1138272
- TP53: rs1042522, rs28934578, rs11540652, rs28934576, rs28934574
- F2 other than rs1799963: rs5896
- HFE other than the two opened rs ids: rs2071303, rs2858996, and S65C
- NLRP3: the protein nicknames and rs ids in the key-variant line, including rs121908146
- CRP other than rs1205: rs1130864, rs1417938, rs3091244, rs3093059, rs2794521, rs1800947
- VKORC1 rs ids other than the already defined rs9923231: rs8050894, rs7294, rs9934438, rs2359612

Additional annotation rs ids that appear only inside pharmacogenomic tables were not opened one by one. Absence from this list is not a claim that they are defined.
