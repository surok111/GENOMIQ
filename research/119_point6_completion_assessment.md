# 119. Point 6 completion assessment

Accessed 23 November 2026. Point 6 is a discovery audit. It does not implement a catalog, a rule, or a clinical recommendation.

No file under `data/`, `src/`, `reports/`, `gateway/`, or `tests/` was modified. The parser, the knowledge base, the database, and the interpreter were not changed. The only new files are research documents 110 through 119.

## 1. Genetic domains currently represented

Twelve source files, 12 parser groups, 44 gene records, 163 numbered sections, 203 phenotype-class records, and 567 literature-association rows. `LCT` is an alias on MCM6, not a 45th gene.

The represented clinical use is a pharmacogenetic lookup for a subset of those genes, plus association essays. The genes with a CPIC guideline record and a local record are CYP2C9, CYP2C19, CYP2D6, SLCO1B1, DPYD, HLA-B, TPMT, VKORC1, NAT2, and COMT. COMT is stored as a nutrigenetic discussion, not as an opioid rule. Document 57 found 41 phenotype records computable, 15 conditional, and 116 unsupported. Representation is not completeness.

Narrative Mendelian mentions exist for HFE, PCSK9, TP53, LPL, VDR, AHCY, F2, and F5. They are not gene–disease records. X-linked inheritance, mitochondrial DNA, repeat expansions, somatic interpretation, and polygenic scores are absent.

## 2. Major missing domains

- The rest of the CPIC guideline genes that the 23 November 2026 catalog names and the local files do not contain, especially NUDT15, HLA-A, ABCG2, CYP4F2, G6PD, RYR1, CACNA1S, MT-RNR1, CYP3A5, CYP2B6, UGT1A1, CFTR, and BCHE as an FDA section 1 gene.
- Germline cancer predisposition. Group 8 is not that domain. TP53 is a symbol collision.
- Cardiomyopathy, channelopathy, aortopathy, and familial hypercholesterolemia beyond PCSK9 prose. LDLR and APOB are absent.
- Hemoglobinopathies, hemophilia, and GBA1. F2 and F5 deficiency relationships are absent even though the thrombosis-risk alleles are present.
- Actionable inborn errors on the ACMG SF v3.3 list.
- HLA as a typing system, mtDNA analysis, and structural-variant interpretation.
- Somatic oncology, which is missing on purpose until a different product exists.

ClinGen’s statistics page, read 23 November 2026, reported 3,739 gene–disease validity curations and 2,338 Definitive classifications. That volume is not a to-do list. Most of it was not reviewed gene by gene.

## 3. New high-priority gene candidates

Tier 1 as partners, not as essays: NUDT15, HLA-A, ABCG2, CYP4F2, plus the variant rs12777823.

Tier 2 after their tables or allele lists are in hand: G6PD, RYR1, CACNA1S, MT-RNR1 for m.1555A>G only, CYP3A5, UGT1A1 as separate drug relationships, and BCHE for succinylcholine and mivacurium.

Not new genes, but high-priority relationships on genes that exist: the FDA APOE ε4/ε4 antibody statements, the HFE p.C282Y homozygote limit, and the refusal to read TP53 as Li-Fraumeni.

The ACMG SF v3.3 list (Lee et al., Genetics in Medicine, 23 June 2025; 84 genes) is the candidate set for a later disease extension. It is Tier 3 until that scope is chosen, except where a gene is already Tier 1 or 2 for a drug-safety reason.

## 4. Existing genes with important knowledge gaps

No gene is complete across identity, transcript, alleles, function, phenotype, disease, drugs, inheritance, penetrance, frequency, assay, provenance, conflict, and limitations. The failures that change a result are:

- CYP2C9 *2/*2 classified locally as poor metabolizer.
- CYP2C19 rapid and ultrarapid merged.
- CYP2D6 copy number, hybrids, *41, and *4 numbering.
- SLCO1B1 reduced to rs4149056 and the wrong function word.
- DPYD activity conflicts and an unstated site list behind a normal score.
- TPMT doses that assume NUDT15.
- NAT2 legacy names and a “normal” class CPIC does not use.
- VKORC1 treated as if it were a single-gene phenotype.
- HLA negatives without resolution or HLA-A.
- APOE phase and the wrong ε2 base call.
- HFE heterozygote wording and no transcript rule.
- MTHFR used in local thrombosis language that ACMG 2013 rejects.
- TP53, PCSK9, F2, and F5 disease words that do not match the relationships later sources specify.
- GSTM1 and GSTT1 null without an assay definition.

The association genes (detoxification, inflammation, nutrigenetics) are unstructured literature. Their gap is evidence class, not a missing star allele.

## 5. Missing allele and variant definitions

Genome build, transcript policy, phase, suballeles, and breakpoints are absent as fields for the whole knowledge base.

Blocking definitions already named in documents 30 and 46 remain open: CYP2C19 *38, CYP2C9 *3’s two function columns and the extra warfarin alleles, SLCO1B1 *5 versus *15 versus *14, CYP2D6 structural alleles and integer copy number, NAT2 cores, DPYD HapB3 activity, TPMT *3A phase and uncertain *9/*12, HLA sequences, UGT1A1 as a TA repeat if that gene is added, and GBA1 versus GBAP1 if that gene is added. PharmVar was not accessible. Nothing was invented to fill it.

## 6. Missing gene–disease relationships

HFE hemochromatosis is ClinGen Definitive and, for secondary findings, only p.C282Y homozygotes on NM_000410.3. PCSK9 hypercholesterolemia is Definitive and direction-specific. TP53 Li-Fraumeni is an ACMG relationship the local row does not implement. F2 and F5 each have a definitive deficiency relationship distinct from the local thrombosis alleles. BRCA2 cancer risk and Fanconi anemia, Lynch genes versus refuted breast-cancer claims, MUTYH only when biallelic, APOB hypobetalipoproteinemia versus familial hypercholesterolemia, RYR1 anesthesia versus myopathy, and GBA1 Gaucher versus Parkinson are the splits that have to be stored as separate relationships.

Disputed long-QT genes, monoallelic MUTYH cancer risk, RUNX1, GCK, SLC4A1, and ADA2 are missing on purpose.

## 7. Missing pharmacogenomic relationships

Partners and joint tables: TPMT with NUDT15, HLA-B*15:02 with HLA-A*31:01, SLCO1B1 with ABCG2 and CYP2C9 for specific statins, CYP2C9 with VKORC1 and optional CYP4F2, HLA-B then CYP2C9 for phenytoin, CYP2D6 with CYP2C19 for amitriptyline at the doses the 2016 update actually tabled.

Drug-specific gaps on genes that may be new or old: activation versus inactivation; FDA section 1 versus section 3; UGT1A1 actions that differ for belinostat, irinotecan, and sacituzumab; tamoxifen left in section 3 unless a CPIC table is re-opened; pantoprazole dose advice limited to children in the FDA row that was read.

DPWG 2026 thiopurine recommendations were read at summary level and conflict with the CPIC bands already quoted locally. They were not merged.

## 8. Missing multi-gene relationships

The joint rules above are not stored. Refused combinations stay refused: F2 plus F5 as a score, folate genes plus thrombosis, GSTM1 plus GSTT1 as a phenotype, CYP3A4 or HMGCR with statins, HLA-A with phenytoin, and any parser-group co-membership.

Disease “panels” are alternative monogenic causes or zygosity rules, not scores. Lynch genes, the FH trio, and HBA1 with HBA2 are the patterns that look like panels and are not sums. HBA1 and HBA2 are a real joint genotype because of deletions. That relationship is assay-limited.

## 9. Assay limitations

A targeted pharmacogenetic panel supports only its allele list. Exome and genome SNV calls do not define CYP2D6, HLA type, PMS2, GBA1, alpha-globin deletion genotypes, the F8 intron 22 inversion, repeat expansions, or MT-RNR1. VKORC1 rs9923231 and DPYD HapB3 are easy to miss if the interval is coding-only. A VCF with no alternate allele is not a negative. TTN secondary findings, if ever reported, are truncating variants only. Somatic variant fractions are a different assay. Document 117 states the metadata a result needs before a normal, a negative, or a *1 is allowed.

## 10. Prioritized roadmap

Tier 1: evidence class, correction of the known wrong phenotype classes, allele definitions from a source that can be opened, not-tested partners, metabolizer direction, assay scope, MTHFR claim removal, and visible CPIC–DPWG conflicts.

Tier 2: the four partner records, then G6PD, RYR1, CACNA1S, MT-RNR1 m.1555A>G, CYP3A5, drug-split UGT1A1, BCHE, and the APOE antibody statements, each only after the unread table or allele list is actually retrieved. Familial hypercholesterolemia and hemoglobin genes are Tier 2 only inside an explicit disease-interpretation scope, and only with copy-number methods.

Tier 3: the remainder of ACMG SF v3.3, hemophilia, GBA1, PAH, CFTR disease interpretation, and repeat expansions after a source is opened.

Tier 4: unread CPIC titles, disputed gene–disease pairs, nutrigenetic expansion, polygenic scores, and somatic catalogs.

No numerical score was used. Document 118 is the full placement.

## 11. Sources and access limits

Directly inspected this pass:

- Repository baseline and research documents 22, 24, 27, 30, 46, 57, 67–69, 81, 91, 100, 106, and 109, plus the CPIC guideline and gene JSON and the FDA table snapshot already stored under `research/sources/` from 23 November 2026.
- ACMG SF v3.3 full text, PMC12318660, Lee et al., Genetics in Medicine 2025;27(8):101454. Table 1, the new-gene notes, and the genes not added.
- ClinGen summary statistics page, 23 November 2026 update stamp.
- ClinGen gene–disease validity download opened from the file whose header date is 19 November 2026. Rows cited in documents 111 and 114 were read. Matched rows were not found for CFTR, SMN1, SERPINA1, or for SCN5A long QT or Brugada. That is a hole in the extract that was searched, not a negative classification. This pass did not count every row in the file. The statistics page read on 23 November 2026 reported 3,739 curations, so the opened file is not treated as the entire live database.
- KNMP pharmacogenetics page, fetched this pass, last updated 23 April 2026, for the list of background PDFs only.
- DPWG thiopurine guideline, Coenen et al., European Journal of Human Genetics 2026;34:152–160. Abstract and introduction.
- DPWG UGT1A1–sacituzumab govitecan risk analysis, including the 27 January 2025 decision rows and the monitoring rationale.

Not inspected, and not treated as empty:

- PharmVar (earlier HTTP 401).
- The KNMP recommendation spreadsheet.
- CPIC drug tables for G6PD, CFTR-ivacaftor variants, atazanavir, methadone, opioids beyond prior CYP2D6 work, beta blockers, and the SSRI genes other than the joint amitriptyline table already extracted in document 68.
- gnomAD, OMIM pages, GeneReviews pages other than the HFE use already in document 69, NCCN, and EMHG malignant-hyperthermia variant lists.
- ClinVar and ClinGen variant-pathogenicity downloads. The statistics page gives counts only.
- EMA and non-FDA labels.
- A line-by-line reread of all 567 literature rows and all 12 source files. This pass used the prior inventories rather than re-deriving them.

Primary sources are the CPIC catalog extract, the FDA table, the ACMG paper, the ClinGen download, and the DPWG texts that were opened. Prior research documents are secondary for anything they only cite, and primary for what they quote from a paper this project already read. Search snippets were used to find URLs. Classifications in the research documents come from the opened texts and tables, not from the snippets.

## 12. Production integrity

Confirmed: no production code, parser, database, source file in `data/`, generated knowledge JSON, test, or report was changed. Documents 110–119 are research records. They are not a knowledge base and not an instruction to report a secondary finding or to change a dose.
