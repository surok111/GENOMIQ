# TIM-55 — External sources, data provenance, and licensing

Status: research record for review. This revision is not accepted, and it does not close the Linear issue. It does not implement an integration, and it is not a legal opinion.

Page readings were taken on 30 November 2026. This revision, dated 1 December 2026, consolidates those readings. It does not add a new retrieval and it does not reopen the official pages.

Labels such as CLEAR, CONDITIONAL, UNCLEAR, RESTRICTED, and NOT REVIEWED are research classifications of text that was on an opened page:

- CLEAR: the opened text explicitly supports the use. Prose in this record says that use “appears permitted.”
- CONDITIONAL: the text allows the use and states conditions.
- UNCLEAR: the opened text does not resolve the question. The question stays unresolved and requires legal review before that use.
- RESTRICTED: the opened text prohibits the use or requires a further agreement.
- NOT REVIEWED: the relevant page was not available or was not opened.

A CLEAR or CONDITIONAL reading is not a determination that a use is lawful, and it is not a finding that every upstream right inside a file has been cleared.

Scope carried forward from TIM-51 through TIM-54, and not changed by this record: germline WES/WGS analysis starts from a VCF, not FASTQ; GRCh37 and GRCh38 stay separate; silent liftover is out of scope; SNVs and small indels are the first supported classes; source facts, derived normalization, external annotation, and patient observations stay distinct. Approving a phenotype vocabulary or a gene-disease curation source does not add fields to that VCF input contract.

Scientific boundaries used throughout this record:

- A VEP consequence is a functional prediction. It is a separate thing from a clinical classification.
- A ClinVar SCV is one submitted assertion. A VCV is ClinVar’s variant-level aggregation. An RCV is ClinVar’s variant-condition aggregation. A GenomIQ interpretation, if one exists, is a fourth record. None of the ClinVar records is a GenomIQ classification.
- A gnomAD frequency is cohort evidence. A frequency does not establish pathogenicity.
- An HPO term is a phenotype vocabulary entry. It does not establish a diagnosis.
- A ClinGen curated statement is that source’s gene or disease curation. It does not replace the variant’s own evidence.
- An HGNC symbol is nomenclature. It does not establish gene-disease validity.
- Availability of a file, a research-use grant, or a tool’s software license does not establish unrestricted commercial redistribution of every dataset bundled with that tool.

Linear TIM-55, “Проверить лицензии и правила использования внешних генетических источников”, remains in Backlog. This file is the source register that issue asks for. The issue was not moved.

## 1. MVP decision

This section is the single product decision. A source is in the MVP only when section 1.1 lists it. The permission register in section 5 is the single license classification, including sources this section excludes or defers. A conditional reading, or a reading that a use appears permitted, does not move a deferred or excluded source into the MVP. A use that section 5 marks unresolved, restricted, or not reviewed is not approved.

### 1.1 Intended sources

| Source | Content the MVP takes | License reading for that content | Boundary |
| --- | --- | --- | --- |
| HGNC | Approved human gene symbols and stable HGNC identifiers, from a dated HGNC download | CC0. Reuse appears permitted. Attribution is recommended, not a condition of the CC0 text that was read. | Nomenclature only |
| Ensembl VEP 116.3 | Functional consequence prediction from the cache-free command in section 4 | Apache 2.0 for the Ensembl-written program. Commercial use of that program appears permitted. Shipping the program is conditional on the Apache notice, license, and modification statements. | The prediction is not a clinical classification. Apache 2.0 does not license caches, plugins, or third-party data. |
| Ensembl gene set used as the GENCODE-equivalent annotation, plus the matching FASTA | The build-matched Ensembl GTF and primary-assembly FASTA named in section 4. GRCh38 uses the release-116 file. GRCh37 uses the version-87 file served from the GRCh37 release-116 archive. | Ensembl states that Ensembl-generated data are available without restriction. EMBL-EBI, whose terms GENCODE points to, expects attribution and states that it adds no further restriction beyond the original data owners. Use of this pair appears permitted for Ensembl-generated annotation. | The two assemblies are not the same gene-set vintage. GENCODE’s own distribution files were not selected. Only a prefix of each GTF was read (section 9), so this is not a finding about every attribute in the files. |
| ClinVar | One archived month of `ClinVarVCVRelease_YYYY-MM.xml.gz` and `ClinVarRCVRelease_YYYY-MM.xml.gz`, read as SCV assertions plus separate VCV and RCV aggregations | The archive is described as freely available. NCBI states that it places no restriction on use or distribution and that it cannot grant unrestricted permission for submitter rights. Attribution is requested when data are copied or distributed. Internal analysis and report display of an attributed submission appear consistent with that text. | A submission stays a ClinVar submission. Redistribution through an API or a shipped copy is unresolved. |
| gnomAD | Primary exome and genome summary frequencies for the same build: a GRCh38 v4 release for GRCh38, and native v2.1.1 for GRCh37 | CC0 for the primary data, as stated on the gnomAD policy page. That use appears permitted, including redistribution of those primary data. Attribution is requested and is not described as a legal condition of CC0. | Frequency is cohort evidence. The v2 liftover-to-GRCh38 files are out of scope. SpliceAI annotations are excluded. The exact v4 patch is pinned at implementation; this record establishes the v4 data set and records v4.1 only as gnomAD’s acknowledgement example and as the Ensembl cache label. |
| HPO | Ontology files used to represent a phenotype | Copyrighted. Use is conditional on acknowledging the consortium, showing the date or version of any file displayed publicly, and leaving content and logical relationships unchanged. The license does not say commercial use is unrestricted. | A term is not a diagnosis. `genes_to_disease` rows that cite OMIM are excluded. Sale, sublicensing, and a modified subset in a paid API are unresolved. |
| ClinGen | Curated gene-disease validity, dosage sensitivity, and clinical actionability, where a gene or disease curation is shown | The terms page dedicates that curated website content to CC0. That use appears permitted. Attribution and the date accessed are requested. | This is not a per-variant classifier. The Variant Curation Interface terms were not opened, so VCI content is excluded. The logo requires prior approval. |

Batch analysis uses pinned local files. Live APIs are optional later lookups for an interactive page: HGNC REST, ClinVar E-utilities, and the gnomAD GraphQL API. E-utilities are limited to 3 requests per second and a service that scripts them must show NCBI’s disclaimer. The gnomAD API is limited to 10 requests per IP address per 60 seconds. A WES or WGS VCF is above that rate, so the API is not the batch frequency source.

### 1.2 Cache rule

VEP’s functional annotation in the MVP is cache-free. The command in section 4 is the only VEP invocation this record recommends. It uses `--offline`, an explicit `--gtf`, and an explicit `--fasta`.

If a cache is ever proposed later, the VEP software version and the cache version have to match. The download page says there is no guarantee that an API version is compatible with a different cache version. A version match does not approve the cache. The default human cache for release 116 is a separate artifact from the Apache-licensed program. It contains third-party data, and each of those sources needs its own terms. No implicit cache on a developer machine, in `$HOME/.vep`, in a container image, or in an installer download is approved. Cache use has to be auditable by the checks in section 4.3.

Omitting `--plugin` does not isolate the cache and does not remove third-party rows from a cache file.

### 1.3 Excluded unless separately approved

- The release-116 default human VEP cache, on GRCh37 and on GRCh38.
- HGMD-PUBLIC content bundled in that cache, and any other HGMD-PUBLIC copy, until a commercial grant or written curator permission is established.
- COSMIC content bundled in that cache, and any other COSMIC copy, until a commercial licence that covers GenomIQ’s use is established.
- Other third-party datasets in that cache whose commercial redistribution is not established: dbSNP, 1000 Genomes, RefSeq snapshots, the regulatory build, SIFT, and PolyPhen-2. Cache-embedded ClinVar and cache-embedded gnomAD are in this group as well. They are not substitutes for the direct ClinVar XML or the direct gnomAD files.
- SpliceAI annotations distributed with gnomAD. gnomAD states that they are under CC BY-NC 4.0 for academic and non-commercial use.
- DECIPHER patient and variant data. Copying requires an agreement that GenomIQ does not have.
- OMIM, until its copyright page has been read and reviewed.
- HPO gene-disease rows that depend on OMIM, including the documented `genes_to_disease.txt` examples.
- VEP plugins that have not been reviewed, and their dependencies.
- ClinGen VCI content, because those terms were not opened.
- UCSC downloads and NCBI Gene as standalone products. Their license pages were not opened. A UCSC track is not assumed to be reusable.

Leaving an output flag off is not approval of the dataset that flag would have printed. The rows remain excluded.

### 1.4 Deferred, and not part of this MVP set

- MANE, as a later GRCh38 transcript anchor. The page states no separate license. Redistribution is unresolved. A GRCh37 mapping of MANE is not a basis for moving a patient variant between builds.
- A direct RefSeq transcript set, or VEP `--refseq` / `--merged`. NCBI’s molecular-data policy is the use statement that was found. Redistribution is unresolved. RefSeq is not taken from the default cache.
- A VEP container image as a redistributed artifact. Its base image and bundled libraries were not inventoried. An image that installs the default cache does not make that cache approved.

## 2. How the readings were made

TIM-51, TIM-52, TIM-53, and TIM-54 were read. No parser, schema, dependency, or dataset was added. The cache was not downloaded, and VEP was not installed.

Each URL listed in the appendix was opened. Where a page linked to the text that answers a licensing question, that linked official page was opened too. Redirects and inaccessible pages are recorded. Text that was not on an opened page is not treated as a license term.

The questions scored for each source are availability, use in an analysis, commercial use, local storage, redistribution, display in a customer report, attribution, and modification. Historical copies are a provenance requirement in section 6, not a separate license grant.

## 3. Evidence by source

### 3.1 HGNC

Pages: https://www.genenames.org/about/license/ (reached from the older `hgnc.genenames.org` license URL), https://www.genenames.org/about/, and https://www.genenames.org/.

The license page says all data are released under CC0 and that any form of reuse is permitted. Attribution is not mandatory. HGNC recommends it for services and products and cites “Genenames.org: the HGNC and PGNC resources in 2026”. The about page says anyone may use the HGNC data and that no restrictions are imposed on access or use. It requests a reference to the HUGO Gene Nomenclature Committee at the University of Cambridge. The footer states that HGNC data are under CC0. Downloads, an archive, and a REST service are linked. A site notice says download files, including the archive, are in a public Google Storage bucket.

Approved symbols cover human loci, including protein-coding genes, ncRNA genes, and pseudogenes. This review covers HGNC human data. PGNC and VGNC are separate projects and were not reviewed.

The symbol on an analysis is stored with the HGNC identifier and the file date, because symbols change. The GTF-only VEP path does not emit `SYMBOL` or `HGNC_ID`. The HGNC download is the source for those values. It does not fill VEP columns.

### 3.2 Ensembl data and VEP software

Pages: the Ensembl content disclaimer, the Ensembl software-license page (Apache License 2.0), the VEP download page on the June 2026 archive, https://github.com/Ensembl/ensembl-vep, and the releases page. The latest listed release was `release/116.3`, published 2026-10-09T14:05:18Z. The download page describes version 116 as June 2026.

Ensembl states that it imposes no restrictions on access to or use of the data it provides, and that Ensembl data generated by members of the project are available without restriction. It also states that some data and software in the distribution may be subject to third-party constraints, and that users are solely responsible for complying with those restrictions. EMBL-EBI gives no warranty.

The GENCODE FAQ says the annotation merges Ensembl-Havana manual annotation and Ensembl genebuild and is essentially identical to the Ensembl annotation, with coinciding releases. GENCODE’s terms link is the EMBL-EBI terms of use, revised 14 October 2026. Those terms place no additional restrictions on use or redistribution beyond the original data owners, and they expect attribution. “Essentially identical” describes the annotation. It does not make a GENCODE file and an Ensembl file the same object. Section 4.2 records which file was selected.

VEP project code is Apache 2.0. That license grants commercial use, modification, and distribution of the software, with conditions: pass on the license, mark modified files, and retain attribution and NOTICE text when the software is redistributed. On the pages read, Apache 2.0 covers the Ensembl-written software. It does not cover caches, third-party data, or plugins.

The download page recommends Docker or Singularity because of dependency installation, image `ensemblorg/ensembl-vep`. It says the installer downloads cache and FASTA version 116 unless another cache version is forced, and that an API version is not guaranteed to be compatible with a different cache version. `--cache --offline` can run a pinned cache without a live Ensembl connection. That is an operational fact about caches. It is not a finding that the default human cache is free of third-party data. Plugins are installed separately. Plugin licenses were not opened. The container’s base image and bundled dependencies were not inventoried.

VEP output used here is a predicted consequence on a named transcript file. It is not a clinical classification, and it is not a carrier for HGMD, COSMIC, ClinVar, or gnomAD.

### 3.3 ClinVar

Pages: “Accessing and using data in ClinVar” (last updated 2024-06-04), “How to access ClinVar data” (2026-02-11), “What is ClinVar?” (2026-04-29), the ClinVar home page, “Review status in ClinVar” (2024-04-18), and “NCBI Website and Data Usage Policies and Disclaimers”. The FTP primer (2024-01-28) and the XML directory README (2 September 2025) were opened for the file model.

ClinVar is a public archive of submitted reports. NIH does not independently verify the submitted information. The information is not intended for direct diagnostic use or medical decision-making without review by a genetics professional. ClinVar neither curates submitted content nor modifies classifications independent of an explicit submission. The archive is described as freely available. When data are copied or distributed, ClinVar asks for attribution, with PMID 29165669 given as an example. Submitters are acknowledged individually. That attribution sentence is a request. This record does not rewrite it as a clause that forbids use when the request is missed. GenomIQ still attributes every displayed submission.

NCBI’s general molecular-data policy says NCBI places no restrictions on the use or distribution of the data and does not accept data when a submitter requested reuse restrictions. The same policy says NCBI cannot provide unrestricted permission, because a submitter may claim intellectual-property rights and no rights are transferred to NCBI. That disclaimer limits what NCBI’s “no restrictions” sentence can settle. It is why redistribution of ClinVar through a GenomIQ API, or shipping the XML, remains unresolved.

The maintenance page separates four products. The comprehensive XML at https://ftp.ncbi.nlm.nih.gov/pub/clinvar/xml/ is the complete public data set. It updates weekly, and only the release on the first Thursday of the month is archived. Weekly XML is removed at the next monthly release. The VCF under `vcf_GRCh37/` and `vcf_GRCh38/` is partial, monthly, and limited to short variants in ClinVar and dbSNP. The monthly TSV files are summaries of variants or genes. The daily TSV files are disease names and gene-disease relationships. The XML is the MVP file. The VCF and the TSV files do not replace it.

The primer and the README split the archived month into two files. ClinVar archives each submitted classification as an SCV, aggregates by variant as a VCV, and aggregates by variant-condition as an RCV. The dated filenames are `ClinVarVCVRelease_YYYY-MM.xml.gz` and `ClinVarRCVRelease_YYYY-MM.xml.gz` in `xml/RCV_release/`. Each has a sibling `.md5`. The `00-latest` names are symbolic links to the newest file. They are not the pin. The January 2024 XML is the format named by the primer and the 2025 README. The old `ClinVarVariationRelease` and `ClinVarFullRelease` paths were described as being phased out. They are not the pin.

The MVP uses both dated files from the same month. The model is:

- An SCV accession plus its SCV version is one submitted assertion version. One assertion record is stored for that version.
- The same SCV can appear in the VCV XML and in the RCV XML. Both appearances attach to that one assertion. A second assertion is not created because the accession was read from a second file.
- A VCV and an RCV stay distinct aggregations. In the VCV file a `VariationArchive` is the variant-level aggregation and each submitted record inside it is a `ClinicalAssertion`. In the RCV file a `ClinVarSet` contains one `ReferenceClinVarAssertion` for the variant-condition aggregation, and each SCV is a `ClinVarAssertion`. The primer says data aggregated by the variant-condition pair can be accessed only in the RCV XML. One aggregate is not reconstructed by splitting the other.
- The SCV keeps its link to the VCV accession when it is present in the VCV file, and to the RCV accession when it is present in the RCV file. Each file keeps its own filename, archive month, and `.md5`.
- The submitter’s classification and the submitted evidence stay on the SCV. In the VCV file that evidence includes `ObservedIn`. In the RCV file it is the `ClinVarAssertion`. An aggregate classification does not replace the submitter-level evidence.
- Aggregate review status, including conflicting classifications, remains ClinVar’s status of the aggregation. Practice guideline, expert panel, criteria provided with multiple submitters and no conflicts, conflicting classifications, single submitter, and no assertion criteria are statuses of that aggregation. Stars on the website display that status. FTP carries the text status.
- A report names which record it is showing. The wording identifies a ClinVar submission or a ClinVar aggregation.

The VCF is limited, on the primer’s wording, to simple alleles shorter than 10 kb with precise endpoints, and it is not a haplotype or a genotype. The primer labels the directories GRCh37/hg19 and GRCh38/hg38. GenomIQ does not store `hg19` or `hg38` as build tokens. A variant missing from that VCF has no row in that partial file. That absence is not evidence that ClinVar has no assertion. The monthly XML is the source for GRCh37 and GRCh38 coordinates carried in that XML. Those coordinates stay distinct.

Direct ClinVar and cache-embedded ClinVar are different sources. The release-116 default cache lists ClinVar 2025-09 on GRCh38 and ClinVar 2023-06 on GRCh37. Those Ensembl snapshots are not the monthly XML, and the two assemblies do not carry the same ClinVar month. A hit or a miss in one source is not stored as the result of the other. The MVP reads ClinVar from the monthly XML only.

E-utilities can retrieve a versioned VCV or RCV. They are a lookup path, not the archive pin.

### 3.4 gnomAD

Pages: https://gnomad.broadinstitute.org/policies, the gnomAD home page, and https://gnomad.broadinstitute.org/data.

The policy page says all data are released openly and publicly, and that there are no restrictions or embargoes on publication of results derived from gnomAD data. Users agree not to attempt reidentification. Primary data from the gnomAD exomes and genomes are released under CC0. The page says CC0 data can be used for any purpose without legally having to give attribution. Attribution, a link, and a version statement are requested. The example acknowledgement is “This tool includes data from the gnomAD v4.1 release.” The name “gnomAD” and the logo are trademarked. The policy asks that the name not be incorporated into a tool name and that the logo not be used without permission.

The same page says some annotations have restrictions. SpliceAI annotations are provided, as gnomAD states it, with permission under CC BY-NC 4.0 for academic and non-commercial use. The CC BY-NC deed itself was not opened. The non-commercial restriction recorded here is gnomAD’s statement. A separate commercial SpliceAI licence was not reviewed. SpliceAI annotations are excluded. At implementation, the selected file has to be shown not to contain that track. This record does not claim a particular cloud object has already been inspected.

The home page says the v4 data set is GRCh38, from disease-specific and population studies of people described as of diverse ancestries. The data page says v4 is mapped to GRCh38, v3.1.2 genomes are GRCh38, v2.1.1 is mapped to GRCh37/hg19, and a separate v2.1.1 product is lifted over from GRCh37 to GRCh38. Downloads are on Google Cloud Public Datasets and the Registry of Open Data on AWS. The browser API suits a small number of queries. Bulk files suit larger use.

GenomIQ stores GRCh37 and GRCh38 as distinct builds and does not accept `hg19` or `hg38` as build tokens. gnomAD’s label “GRCh37/hg19” does not change that rule. A GRCh37 analysis may use the native v2.1.1 sites. A GRCh38 analysis may use a v4 release. The liftover files are a coordinate conversion and are outside the current no-liftover rule. The pages do not define a frequency threshold as pathogenicity. Ancestry labels describe the studied cohorts.

The release-116 cache labels gnomAD exomes and genomes v4.1 on both assemblies. The cache page says gnomAD is not an accessioning body, so a gnomAD variant that has not been accessioned is absent, and it gives v4.1 as an example of frequencies that remain absent until a dbSNP release includes them. Cache gnomAD is not the primary file, and the GRCh37 cache label is not native v2.1.1. The MVP frequency source is the build-matched primary file. Allele count, allele number, and the filters that file documents are what an analysis stores.

gnomAD exact production file/release: NOT YET PINNED. The opened gnomAD pages establish the v4 data set for GRCh38 and native v2.1.1 for GRCh37. They do not name the cloud object or the patch. v4.1 appears as the acknowledgement example. The release-116 cache label v4.1 is an Ensembl bundle label, not the GenomIQ frequency pin. The patch and the object checksum are recorded at pin time.

### 3.5 HPO

The requested GitHub license URLs redirected to https://hpo.jax.org/. The license page is https://hpo.jax.org/license. Documentation at https://obophenotype.github.io/human-phenotype-ontology/ showed release `v2026-09-01` in the header. The `genes_to_disease.txt` page was opened.

The license says its restrictions apply to all files the HPO project provides. Vocabularies, annotation files, tools, and documentation are freely available. The HPO is copyrighted so that vocabulary changes are made by HPO developers. Anyone may download and use the files under three conditions: the consortium is acknowledged and cited; any HPO file displayed publicly includes the date and/or version of that file; neither the content nor the logical relationships may be altered. Additions go through the issue tracker. The page says users should add: “This service/product uses the Human Phenotype Ontology (version information). Find out more at http://www.human-phenotype-ontology.org”. It requests the logo as well. “Should” is the page’s wording for that sentence. Acknowledgement, citation, and the public date or version are conditions. The logo request is a request.

The license does not use the word “commercial”. “Freely available” is tied to the three conditions. A commercial service that displays unmodified HPO terms, shows the version, and acknowledges the consortium is the use those conditions describe. That use remains conditional. The page does not address selling the files, sublicensing them, or serving a modified subset through a paid API. Those distribution forms are unresolved. The license does not say the copyright holder has cleared every upstream source inside an annotation file.

`genes_to_disease.txt` is the disease-to-gene mapping used to create `phenotype.hpoa`. The documented example rows cite OMIM identifiers and an NCBI `mim2gene_medgen` source. That file is not the ontology. OMIM’s terms were not readable, so gene-disease rows that carry OMIM identifiers stay excluded.

HPO in the MVP is the ontology used when GenomIQ represents a phenotype. Phenotype capture remains outside the VCF input contract.

### 3.6 ClinGen

https://clinicalgenome.org/tools/clingen-website/terms-of-use/ returned “Not Found”. The terms that the site links were opened: https://clinicalgenome.org/docs/terms-of-use/.

Curated content on the ClinGen website, with gene-disease validity, dosage sensitivity, and clinical actionability given as examples, is released under CC0 1.0. ClinGen requests attribution and the date accessed. The logo cannot be used without prior approval of the ClinGen Steering Committee. The page names separate Variant Curation Interface terms. Those terms were not opened.

The intended MVP content is the named curated website content, stored with the access date, where a gene or disease curation is shown. VCI content is excluded until its terms are read. ClinGen curation does not replace per-variant evidence and is not required to compute a VEP consequence.

### 3.7 MANE and RefSeq

MANE: https://www.ncbi.nlm.nih.gov/refseq/MANE/, last updated 2026-03-09. MANE Select is one representative transcript per locus. MANE Plus Clinical adds transcripts used to report pathogenic or likely pathogenic variants that MANE Select does not cover. A MANE Select transcript is a matched RefSeq and Ensembl/GENCODE pair and exactly matches the GRCh38 reference sequence, on that page’s wording. Mappings to GRCh37.p13 and T2T-CHM13v2.0 are described as available, which is a different statement from the GRCh38 match. A figure caption refers to release v1.5. Bulk files are provided by FTP. The page cites Morales et al., Nature, 2022, DOI 10.1038/s41586-022-04558-8. It states no separate license. NCBI-hosted files fall under the NCBI policy already opened. Ensembl/GENCODE content remains under the Ensembl disclaimer. Commercial redistribution is unresolved. MANE is deferred. It is not required for the cache-free consequence.

RefSeq: https://www.ncbi.nlm.nih.gov/refseq/. The page announced RefSeq release 238 on 13 November 2026 and did not print a separate license. The NCBI molecular-data policy is the use statement: no NCBI restriction, and no unrestricted permission for submitter claims. A RefSeq citation page exists and was not opened. VEP’s RefSeq and merged caches are separate downloads selected with `--refseq` or `--merged`. They are not the MVP path. RefSeq is deferred.

### 3.8 DECIPHER, OMIM, and sources not reviewed

DECIPHER: https://www.deciphergenomics.org/about/data-sharing, site title v11.43. Bulk genomic coordinates and phenotypes for research require a Data Access Agreement. Browser display requires a Data Display Agreement. Applications go to contact@deciphergenomics.org. The page says patient and variant data must not be copied from the website. Copying, local storage, redistribution, report display, and an API are restricted without an agreement. DECIPHER is excluded. Whether a future agreement would allow a commercial service is unknown.

OMIM: https://www.omim.org/help/copyright stayed on a Cloudflare interstitial. The copyright terms were not visible. NCBI’s policy page links to that URL and names OMIM as material that may be protected by copyright. That NCBI sentence is not the OMIM license. OMIM is not reviewed and is excluded. An HPO row that cites an OMIM identifier does not clear OMIM.

NCBI Gene and UCSC were not opened as license pages. They are not reviewed. UCSC files often have per-track restrictions, so a UCSC download is not assumed to be reusable. dbSNP was not given its own license page. The NCBI policy opened for ClinVar is the use statement recorded for it: no NCBI reuse restriction, and no unrestricted permission for submitter claims. That reading does not approve a standalone dbSNP dump. Redistribution of a dbSNP extract is unresolved. An identifier that arrives inside the approved ClinVar XML can be stored as an identifier on that ClinVar record.

SIFT: https://sift.bii.a-star.edu.sg/ returned HTTP 502. The license was not read. PolyPhen-2: http://genetics.bwh.harvard.edu/pph2/ and the HTTPS equivalent did not load. Ensembl’s protein-function page says Ensembl ran SIFT 6.2.1 against UniRef90 release 2014_11, and PolyPhen-2 version 2.2.3, release 405c, with UniProtKB UniRef100 release 2013_10 and DSSP and PDB snapshots from 22 November 2013. That page does not state either license. The GRCh37 cache versions, SIFT 5.2.2 and PolyPhen-2 2.2.2, are not described there. Both predictors are unresolved and excluded.

## 4. VEP cache and the cache-free profile

### 4.1 Why the default human cache is not approved

The annotation-source page on the June 2026 archive says its table is the contents of the default human cache files in release 116. The cache file itself was not downloaded. This table is the documentation inventory, not a byte-level listing of an inspected tarball. Contents that the page does not list were not reviewed. Unlisted contents are not approved.

| Source | GRCh38 cache | GRCh37 cache |
| --- | --- | --- |
| Ensembl database version | 116 | 116 |
| Genome assembly | GRCh38.p14 | GRCh37.p13 |
| MANE | v1.5 | n/a |
| GENCODE | 50 | 19 |
| RefSeq | GCF_000001405.40-RS_2025_08 | GCF_000001405.25-RS_2024_09 |
| Regulatory build | 1.0 | 1.0 |
| PolyPhen-2 | 2.2.3 | 2.2.2 |
| SIFT | 6.2.1 | 5.2.2 |
| dbSNP | 156 | 156 |
| COSMIC | 102 | 98 |
| HGMD-PUBLIC | 2020.4 | 2020.4 |
| ClinVar | 2025-09 | 2023-06 |
| 1000 Genomes | Phase 3 (remapped) | Phase 3 |
| gnomAD exomes | v4.1 | v4.1 |
| gnomAD genomes | v4.1 | v4.1 |

Release 116 on both assemblies is not one third-party snapshot. PolyPhen-2, SIFT, COSMIC, ClinVar, GENCODE, RefSeq, and MANE differ by assembly in this table. 1000 Genomes is Phase 3 on GRCh37 and Phase 3 remapped on GRCh38. The remapped GRCh38 track is a coordinate conversion and stays outside the no-liftover rule. gnomAD is labeled v4.1 on both assemblies, which still is not the native GRCh37 v2.1.1 file, and the cache page says those frequencies are limited to accessioned variants. Two analyses that both report “VEP 116” are not on the same bundled snapshot when their assemblies differ. The cache page says the cache stores transcript location, sequence, exons, and other attributes; gene, protein, and HGNC identifiers; locations, alleles, and frequencies of existing variants; regulatory regions; and SIFT and PolyPhen-2 predictions and scores. It does not store HGVS names. “Existing variants” means variants loaded from accessioning resources. The page names dbSNP, COSMIC, and HGMD-PUBLIC as those resources.

The options page says `--sift`, `--polyphen`, `--check_existing`, `--af`, `--af_gnomade`, and `--af_gnomadg` are not used by default. `--check_existing` emits co-located variants. The human database contains HGMD and COSMIC variants whose alleles are not publicly available. Those variants are included when `--check_existing` is on, and `--exclude_null_alleles` leaves them out of that lookup. Leaving the flags off stops the output. It does not remove the rows from the cache file. No option on the cache page describes a default human cache without these third-party sets. `--offline` accepts a cache or a GFF/GTF file. Passing `--offline` with `--cache` is a cached run.

Per-dataset reading of the bundle. “Not approved” applies to MVP storage and to shipping. Individual terms differ, and those differences are the ones legal review has to keep.

| Bundled dataset | What the opened terms support | MVP |
| --- | --- | --- |
| Ensembl transcript models inside the cache | Ensembl-generated data appear permitted. The same models are taken from the GTF instead. | Not used. The GTF is the annotation file. |
| Regulatory build 1.0 | External inputs were not itemized. Redistribution is unresolved. | Excluded |
| GENCODE 50 / 19 inside the cache | The FAQ describes the coincident Ensembl gene set. The cache copy is not the selected file. | Not used |
| MANE v1.5, GRCh38 only | No separate license on the MANE page. Redistribution unresolved. Absent from the GRCh37 cache. | Deferred, and not taken from the cache |
| RefSeq GCF snapshots | NCBI policy. A RefSeq or merged cache is a separate install. Redistribution unresolved. | Deferred, and not taken from the cache |
| dbSNP 156 | No dbSNP license page was opened. NCBI policy applies. Redistribution of an extract is unresolved. | Excluded |
| ClinVar 2025-09 / 2023-06 | Ensembl’s bundled snapshots, not the monthly XML, and not the same month on both assemblies. | Excluded. Direct XML is the source. |
| gnomAD labeled v4.1 / v4.1 | Not the gnomAD release. Accessioned variants only. The GRCh37 label is not native v2.1.1. | Excluded. Direct files are the source. |
| 1000 Genomes Phase 3 | IGSR: available without embargo after the final publication; use should be cited; rights vary within datasets. The disclaimer does not say “commercial” and does not grant a named commercial-redistribution right. | Excluded. The GRCh38 value is remapped. |
| COSMIC 102 / 98 | https://www.cosmickb.org/licensing/ (reached from the older Sanger URL). Free for research and development inside a not-for-profit organisation. A commercial licence is required for a commercial product or service, patient services or clinical reporting, and for-profit research and development, including public-facing product information. All users register. | Excluded. Whether Ensembl’s inclusion satisfies that commercial-licence duty is unresolved. |
| HGMD-PUBLIC 2020.4 | https://www.hgmd.cf.ac.uk/docs/disclaimer.html. The public site index was in maintenance; the disclaimer loaded. Web use of the public version is free for non-commercial users. Registration is limited to an academic or non-profit email. Public entries are those made available three years after inclusion. Users and developers may not make HGMD data publicly available without written permission from the curators. The disclaimer does not contain a bulk-file licence for commercial local storage. | Excluded. Commercial possession of the bundled copy is unresolved. Public republication is restricted on the disclaimer. |
| SIFT 6.2.1 / 5.2.2 | License not read. | Excluded. Unresolved. |
| PolyPhen-2 2.2.3 / 2.2.2 | License not read. | Excluded. Unresolved. |

The Ensembl data-sources page has no license text. Its human counts match the GRCh38 cache versions for ClinVar 09/2025, COSMIC 102, HGMD-PUBLIC 2020.4, and dbSNP 156. That page does not clear the third-party terms.

A shipped cache, or an API response that returns these rows, redistributes the bundled data. The reviewed HGMD disclaimer forbids making HGMD data publicly available without written permission. The reviewed COSMIC terms require a commercial licence before the commercial uses they list. Neither page grants that use to a downstream holder of the Ensembl cache. Whether some other agreement changes that duty is unresolved. Until a specific cache has been cleared source by source, the MVP does not store or ship the default human cache.

### 4.2 Selected annotation and FASTA

The chosen execution mode uses Ensembl’s GTF for the assembly under analysis, together with the primary-assembly FASTA from the same archive. The Ensembl GTF README for release 116 says the human and mouse GTF files are equivalent to the GENCODE gene set. GENCODE’s own GTF releases were reviewed and were not selected. One family is used for both assemblies. The files are not mixed, and the gene-set vintage is not the same. A GRCh38 consequence and a GRCh37 consequence are both Ensembl transcript consequences. They are not the same annotation date.

| Candidate | What the opened pages establish | Decision |
| --- | --- | --- |
| Ensembl release-116 GTF, GRCh38. `Homo_sapiens.GRCh38.116.gtf.gz` | Listed with `.chr.`, `.chr_patch_hapl_scaff.`, and `.abinitio.` files, plus `CHECKSUMS`. The README says chromosome names have no `chr` prefix and that sequence is transcribed from the assembly. VEP has been tested on GFF generated by Ensembl. | Selected for GRCh38 |
| Ensembl GRCh37 archive under release 116. `Homo_sapiens.GRCh37.87.gtf.gz` | The directory is the release-116 GRCh37 archive. The filename version is 87, not 116. A header request on 30 November 2026 returned Last-Modified Mon, 20 Mar 2017. | Selected for GRCh37. It is the gene set distributed with that archive, not a release-116 genebuild. |
| GENCODE 50, GRCh38.p14 | Comprehensive, basic, chromosome-only, and primary-assembly files exist. Optional `hgnc_id` and MANE tags are documented. | Not selected. It is the coincident GENCODE set, not the Ensembl file, and VEP’s documented test set is Ensembl-generated GFF. |
| GENCODE 50 mapped to GRCh37 | The comprehensive file is GRCh38 annotation mapped with `gencode-backmap`. | Excluded. It is a mapping between assemblies. |
| GENCODE 19, GRCh37.p13 | An older GRCh37.p13 set. The genome FASTA on that page includes patches and haplotypes. | Not selected. It is not the file in the Ensembl GRCh37 release-116 archive. |

Selected files:

- GRCh38: https://ftp.ensembl.org/pub/release-116/gtf/homo_sapiens/Homo_sapiens.GRCh38.116.gtf.gz
- GRCh37: https://ftp.ensembl.org/pub/grch37/release-116/gtf/homo_sapiens/Homo_sapiens.GRCh37.87.gtf.gz

VEP accepts GFF or GTF. The selected format is GTF because that is the Ensembl gene-set dump, and VEP documents the entities it extracts: gene, transcript, exon, CDS, and stop_codon, linked by `gene_id` and `transcript_id`, with biotype from `biotype`, `transcript_biotype`, or `transcript_type`. The `.chr.gtf.gz` and `.chr_patch_hapl_scaff.gtf.gz` files are different products. The README that was read does not define those suffixes. They are not the MVP files. The `.abinitio.gtf.gz` file is ab initio prediction and is not the gene set.

The Ensembl GTF README documents `gene_id`, `transcript_id`, `exon_id`, and `protein_id`, with versions, and describes `gene_name` as the official symbol. It does not document an HGNC identifier attribute, and its tag list does not name MANE. GENCODE documents an optional `hgnc_id` attribute and `MANE_Select` and `MANE_Plus_Clinical` tags. An attribute in the GTF is not, by itself, a VEP output field. Section 4.4 is the documentation reading of which values a GTF-only run is claimed to expose. Section 9 records the 1 December 2026 prefix inspection. The full GTF files were not downloaded.

Preparation, from the VEP annotation-source page: sort by chromosome and start, record header pragmas before any header strip, bgzip, and `tabix -p gff`. VEP does not use header lines. The pragmas `genome-build`, `genome-version`, and `genome-build-accession` are recorded first.

Sequence names. The release-116 and GRCh37-archive GTF READMEs define `seqname` as a chromosome or scaffold name without a `chr` prefix. Section 9 records the prefixes actually read. The VCF input contract retains the original `CHROM` spelling, and without a registered alias `chr1` and `1` are different keys. This record does not add that alias. Whether GenomIQ registers `1` and `chr1` as one contig is a future implementation decision. A synonyms file from `$HOME/.vep` is not the remedy. A whole-file seqname census was not done, because the full FASTA and GTF files were not downloaded.

VEP’s FASTA section says the preferred human file is the unmasked primary-assembly FASTA. Masked files, those with `_rm` or `_sm` in the name, are not used. The DNA README in each assembly directory defines primary assembly as toplevel sequence excluding haplotypes and patches, and toplevel as chromosomes plus unassembled regions plus N-padded haplotypes and patches. The MVP uses primary assembly. An NCBI FASTA, a GENCODE genome FASTA, or the other assembly’s FASTA is not a substitute. The FASTA and the GTF come from the same archive.

| Assembly | FASTA | Accession printed in that directory’s README | GTF it matches |
| --- | --- | --- | --- |
| GRCh38 | https://ftp.ensembl.org/pub/release-116/fasta/homo_sapiens/dna/Homo_sapiens.GRCh38.dna.primary_assembly.fa.gz | GenBank GCA_000001405.29 | `Homo_sapiens.GRCh38.116.gtf.gz` |
| GRCh37 | https://ftp.ensembl.org/pub/grch37/release-116/fasta/homo_sapiens/dna/Homo_sapiens.GRCh37.dna.primary_assembly.fa.gz | GenBank GCA_000001405.14 | `Homo_sapiens.GRCh37.87.gtf.gz` |

The cache contents table calls these assemblies GRCh38.p14 and GRCh37.p13. The GTF pragmas read on 1 December 2026 state the same patch levels themselves: `GRCh38.p14` with `GCA_000001405.29`, and `GRCh37.p13` with `NCBI:GCA_000001405.14`. Those pragma values are file headers, not an inference from the cache table. The two pairs are not the same annotation set. Section 9 records the dates and the chromosome-1 lengths.

Both FASTA URLs returned HTTP 200 to a header request on 30 November 2026. The GRCh38 Last-Modified was Mon, 23 Mar 2026. The GRCh37 Last-Modified was Fri, 27 Nov 2015. Those dates confirm that the release-116 GRCh37 directory is still serving an older FASTA. They are not the checksum.

VEP builds a FASTA index the first time a given file is used. Bio::DB::HTS reads bgzip, so the FTP gzip is decompressed and recompressed with bgzip before use. Bio::DB::Fasta reads only an uncompressed file. The index is a local preparation artifact. The recorded checksum covers the FTP gzip and the bgzip that VEP opened. The checksum is taken from the directory `CHECKSUMS` file at pin time. It is not copied into this research record.

`--check_ref` compares the supplied reference allele with the FASTA, on the minimized allele, and skips lines that do not match. It is off by default. With `--dont_skip`, a mismatch is written as `CHECK_REF` instead of being dropped. The MVP uses both flags so a REF that disagrees with the pinned FASTA remains visible. `--lookup_ref` would overwrite the supplied allele and is not used. This check does not replace the input contract’s own REF rules.

### 4.3 Command and cache isolation

The annotation-source page’s cache-free example is `./vep -i input.vcf --gff data.gff.gz --fasta genome.fa.gz`. That example does not pass `--offline`. `--offline` is not the default. Without it, VEP can still use a database or a cache. The options page says `--offline` makes no database connections and requires a cache or a GFF/GTF. The documented example of default options is `./vep --cache -i input.txt -o output.txt`. Adding `--cache` beside a GTF also annotates transcripts from the cache. The MVP command does not do that.

Recommended command, one assembly per run:

```text
vep --offline --species homo_sapiens --assembly GRCh38 \
  --gtf Homo_sapiens.GRCh38.116.gtf.gz \
  --fasta Homo_sapiens.GRCh38.dna.primary_assembly.fa.gz \
  --check_ref --dont_skip \
  -i input.vcf -o output.txt
```

The GRCh37 run sets `--assembly GRCh37` and points `--gtf` and `--fasta` at the GRCh37 files above. `--hgvs` is optional. In offline mode it requires the same `--fasta` and writes versioned HGVS on Ensembl identifiers. It is not required for the consequence terms.

Flags and inputs that this command does not include:

- `--cache`, `--refseq`, `--merged`, `--database`, `--plugin`, `--config`, `--dir`, `--dir_cache`, `--everything`, and `--custom` pointed at a cache-derived track. `--everything` switches on a block of output flags, including `--sift`, `--polyphen`, `--symbol`, `--domains`, `--mane`, and the `--af*` flags.
- The default human cache files, including `homo_sapiens_vep_116_GRCh38.tar.gz` and the GRCh37 cache.
- `--check_existing`, `--af`, `--af_1kg`, `--af_gnomade`, `--af_gnomadg`, `--sift`, and `--polyphen`.
- A synonyms file taken from `$HOME/.vep`.

`--fasta` is passed explicitly. The annotation-source page says a FASTA installed by the VEP installer is detected automatically under `--offline`. The installer is also how the cache is installed. Automatic detection is not the MVP path.

Omitting `--cache` on the command line and preventing cache activation are different controls. The options page documents four places a cache setting can come from:

- The command line. `--cache` enables the cache. Omission does not cancel a cache setting that arrived from a file or an environment variable. Precedence runs from a `VEP_` environment variable, which a configuration file overrides, to the command line, which overrides the same option in a configuration file.
- The implicit configuration file `$HOME/.vep/vep.ini`. This file is read implicitly. `--dir` moves the directory from which it is read. Options in `vep.ini` are overridden by `--config`, and those are overridden by the same option on the command line.
- Environment variables whose names start with `VEP_`. Documented examples include `VEP_CACHE=1`, which enables the cache, and `VEP_INPUT`. An unset command-line flag leaves the variable in force.
- The default cache directory. `--dir` and `--dir_cache` both default to `$HOME/.vep/`. By default, VEP searches for caches in `$HOME/.vep`.

`--plugin` is not one of those four controls. Leaving it off, or not installing plugins, excludes unreviewed plugins. It does not establish that a cache was closed.

Isolation for a later run. Give the process a dedicated `HOME` that contains no `.vep` directory and no `vep.ini`. Do not pass `--config`, `--dir`, or `--dir_cache`. Remove every environment variable whose name starts with `VEP_` before launch, including `VEP_CACHE`. Do not mount the release-116 human cache, and do not pass a path to a cache tarball or a synonyms file taken from a cache tree. Record the effective configuration: the `HOME` path, the `VEP_` variables present at start, the exact argument vector, and the configuration lines VEP prints under `-v`.

That isolation is the control the documentation supports. It does not, by itself, establish that the run was cache-free. The pages say VEP searches `$HOME/.vep` when a cache is used. They do not say whether a cache file that is present on a default path is opened when `--cache` is absent, `vep.ini` does not set cache, and `VEP_CACHE` is unset. A future controlled execution test has to collect all of the following before a run is recorded as cache-free:

- VEP arguments: the exact argument vector.
- Configuration files: confirmation that the dedicated `HOME` contained no `vep.ini`, and that no `--config` file was passed.
- VEP-related environment variables: the `VEP_` variables present at start.
- Cache directories: the `HOME` path, and confirmation that no cache tarball and no unpacked cache directory was mounted or passed.
- Startup logs: the `-v` log, including the configuration lines and any line that names a cache directory. A cache-using header on the data-formats page contains `## Using cache in ...`.
- Actual opened and input files: evidence of the files the process opened, showing that no cache tarball and no unpacked cache directory was read.

An output file that lacks cache-only columns is not that evidence. This record does not claim the isolated command is cache-free until that test has been run. The runtime record above is what makes cache use auditable.

### 4.4 What this profile can supply

The annotation-source page says a GFF or GTF used as the only gene annotation limits access to auxiliary information that a cache provides. It names gene symbols, transcript identifiers, and protein domains as inaccessible when only a GFF/GTF file is used. Under “GTF format expectations” the same page says VEP extracts CDS, stop_codon, exon, gene, and transcript, links them by `transcript_id` and `gene_id`, and reads a biotype from the biotype attributes or from column 2. Those attributes build the model. The limitation is about auxiliary reference data joined from a cache. It is not a statement that the parser discards the identifiers it uses to build the model, and it is not a statement that every identifier in the GTF is written to the output.

The data-formats page describes the columns. Where that page and the options page do not say the column is filled from the GTF attribute, the row is not an execution result. VEP 116.3 was not executed on 1 December 2026. Section 9 records that attempt. Every output field below stays execution NOT VERIFIED. A GTF attribute, including `gene_name`, `protein_id`, `exon_number`, or `tag "MANE_Select"`, is not a VEP column.

The separate HGNC download supplies gene symbols and HGNC identifiers to GenomIQ. It does not fill `SYMBOL`, `HGNC_ID`, `DOMAINS`, `MANE`, or any other VEP column that this path does not emit.

| Annotation | What the opened VEP pages establish | MVP classification |
| --- | --- | --- |
| Transcript consequences | A GTF plus a FASTA is the documented source for consequence prediction. The default output includes Consequence. | Documented for a GTF plus FASTA. Execution NOT VERIFIED (section 9). |
| Gene ID | The default Gene column is “Ensembl stable ID of affected gene”. The parser links a transcript to a gene by `gene_id`. The formats page does not say Gene is copied from that attribute. | Execution NOT VERIFIED (section 9). |
| Transcript ID | The default Feature column is “Ensembl stable ID of feature”. The parser links an exon to a transcript by `transcript_id`. The limitation’s “transcript identifiers” are the auxiliary cross-references grouped with symbols and domains. | Execution NOT VERIFIED (section 9). |
| Exon identifier | The parser example contains `exon_id`. The formats and options pages do not define an output field for an exon stable ID. | Not a documented VEP output field |
| Exon numbering | `--numbers` adds `EXON` and `INTRON` as “Number/Total” and is off by default. The formats page does not say that number is the GTF `exon_number` attribute. The recommended command does not pass `--numbers`. | Not produced by the recommended command. Execution NOT VERIFIED, including with `--numbers` added (section 9). |
| Protein identifier | `--protein` writes `ENSP` and is off by default. Neither the options page nor the formats page says `--protein` reads the GTF `protein_id`. The recommended command does not pass `--protein`. | Not produced by the recommended command. Execution NOT VERIFIED, including with `--protein` added (section 9). |
| Gene symbol | `--symbol` writes `SYMBOL`, `SYMBOL_SOURCE`, and `HGNC_ID`, and says HGNC symbols are only available in merged and Ensembl caches. The GTF limitation names gene symbols. `gene_name` is not a documented VEP output column. | Not produced from the GTF-only source. HGNC supplies the symbol outside VEP. |
| HGNC identifier | `HGNC_ID` is an output of `--symbol` under the same cache limitation. The Ensembl GTF README does not document an HGNC identifier attribute. | Not produced by VEP in this profile. The HGNC download supplies the identifier outside VEP. |
| Transcript biotype | The parser requires a biotype attribute, or column 2, before it accepts the transcript. `--biotype` writes `BIOTYPE` and is off by default. The options page does not say this writes the GTF biotype when the source is the GTF alone. | Execution NOT VERIFIED. The recommended command does not pass `--biotype`. |
| Protein domains | `--domains` writes `DOMAINS`. The limitation names protein domains as inaccessible from GFF/GTF alone. | Not produced from the GTF-only source |
| MANE Select and MANE Plus Clinical | `--mane` is documented for human GRCh38. The alternative transcript stable ID is documented when the source is `--cache` or `--database`. The Ensembl GTF README tag list does not name MANE. A prefix of the GRCh38 GTF does contain `tag "MANE_Select"` (section 9). The recommended command does not pass `--mane`. | Not an MVP field. The GTF tag is not a demonstrated VEP column. |
| Existing-variant matching, ClinVar, dbSNP, COSMIC, HGMD-PUBLIC, gnomAD frequencies, SIFT, PolyPhen-2, 1000 Genomes, regulatory annotation | These are cache contents or cache flags, or they require a regulatory GFF whose third-party inputs were not itemized. The command does not read them. | Excluded from this profile. ClinVar and gnomAD remain available from their own files, as specified in section 1. |

Avoiding the cache does not clear the licenses of the datasets that were left in the cache. Those questions stay in section 7.

## 5. Permission register

Each source appears once. “Appears permitted” means the opened text explicitly supports that use (CLEAR). It is not a legal conclusion. Local storage for GenomIQ’s own analysis follows the use and commercial-use cells. Redistribution is a separate question: an unresolved redistribution cell does not withdraw a local copy that those use cells support, and it does block shipping the file or serving it through an API. Where commercial possession is itself unresolved, as with the default cache and HGMD-PUBLIC, the file is not approved for storage. The MVP column matches section 1. A permitted or conditional license reading does not add a deferred or excluded source to the MVP.

| Source | MVP | Availability | Use in analysis | Commercial use | Redistribution | Report display | Attribution | Modification | Unresolved |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| HGNC human data | Intended | Public download, archive, and REST | Appears permitted under CC0 | Appears permitted | Appears permitted under CC0 | Appears permitted | Recommended, not a CC0 condition. About page requests the Cambridge attribution. | No modification condition on the pages read | None on the grant. Pin the file at implementation. |
| VEP 116.3 program | Intended | Git tag `release/116.3`; Apache 2.0 | Appears permitted | Appears permitted for the program | Conditional on Apache notices if the program is shipped | The prediction may be shown as a VEP prediction | Apache attribution and NOTICE if the software is shipped | Modified program files must be marked when the software is redistributed | Container and plugin dependency licenses were not reviewed. Apache does not cover the cache. |
| Selected Ensembl GTF and matching primary-assembly FASTA | Intended | The four FTP URLs in section 4.2 | Appears permitted for Ensembl-generated annotation | Appears permitted for that annotation | Appears permitted for Ensembl-generated annotation. EMBL-EBI expects attribution and states that it adds no further restriction beyond the original data owners. Users remain responsible for third-party constraints. | The prediction may be shown with the file and assembly named | Ensembl citation; EMBL-EBI expects attribution | No modification condition was stated for Ensembl-generated data | Whole files were not downloaded. Prefix identity is in section 9. A whole-file sequence-name census and a VEP run remain outstanding. |
| ClinVar monthly VCV and RCV XML | Intended | Public FTP archive | Appears consistent with “freely available” and with NCBI’s “no restrictions” sentence, kept distinct from submitter IP | Same reading. Not a clearance of submitter rights. The archive is not for direct diagnostic use without professional review. | Unresolved. NCBI also says it cannot grant unrestricted permission. | Conditional on identifying the ClinVar submission or aggregation, with accession, review status, submitter, and archive month | Requested (“we ask”) when copying or distributing. PMID 29165669 is the example. GenomIQ attributes every displayed submission. | A submitted classification is stored as submitted. ClinVar says it does not modify classifications independent of a submission. | API exposure and shipping the XML |
| gnomAD primary data, build-matched | Intended | Cloud bulk files. API is rate-limited. | Appears permitted under CC0. Reidentification is outside that grant. | Appears permitted for the primary data | Appears permitted for the primary data under CC0 | Frequency may be shown as cohort evidence | Requested, not a CC0 condition. Name and logo are restricted without permission. | No CC0 modification condition was stated. The no-reidentification agreement still applies. | Confirm the pinned object has no SpliceAI track. Pin the exact v4 release at implementation. |
| gnomAD SpliceAI annotations | Excluded | Present in some gnomAD annotations, on the policy page | Restricted for this product on gnomAD’s CC BY-NC statement | Restricted on that statement | Restricted on that statement | Excluded | Separate from the gnomAD CC0 attribution | A commercial modification right was not reviewed | A commercial SpliceAI licence was not reviewed. The CC BY-NC deed was not opened. |
| HPO ontology | Intended for phenotype representation | Public files | Conditional on the three conditions | Conditional. Not stated as unrestricted. | Conditional for unmodified, versioned, acknowledged files | Conditional on acknowledgement and on showing date or version | Required. The product sentence is what users “should” add. The logo is requested. | Altering content or logical relationships is outside the grant | Sale, sublicense, and a modified paid subset. Upstream rights inside annotation files are not stated. |
| HPO gene-disease rows that cite OMIM | Excluded | Distributed as an HPO file | Unresolved until OMIM is read | Unresolved | Unresolved | Excluded | HPO conditions plus unread OMIM terms | HPO forbids altering logical relationships | OMIM copyright text |
| ClinGen curated website content | Intended where gene or disease curation is shown | Website; CC0 for the named curated content | Appears permitted | Appears permitted | Appears permitted under CC0 for that content | May be shown with the access date | Requested, including the date accessed. Logo requires Steering Committee approval. | No further modification condition was stated for the CC0 content | VCI terms were not opened |
| ClinGen VCI | Excluded | Terms were named and not opened | Not reviewed | Not reviewed | Not reviewed | Excluded | Not reviewed | Not reviewed | The VCI terms |
| MANE files | Deferred | FTP. No separate license on the page. | Conditional on NCBI and Ensembl terms | Conditional | Unresolved | Deferred | Cite Morales et al. 2022 | Not stated as a separate condition | Commercial redistribution. GRCh37 mappings are not a patient-variant liftover. |
| RefSeq | Deferred | FTP. Release 238 was announced on the day of review. | Conditional on the NCBI policy | Conditional | Unresolved | Deferred | Citation page not opened | Not stated as a separate condition | Submitter claims and redistribution |
| Default human VEP cache, release 116 | Not approved | Documented by Ensembl. The file was not downloaded. | Not approved | Not approved. The file mixes sources whose terms do not grant this commercial use with sources whose terms were not read. | Not approved. Requires legal review before a cache is stored or shipped. | Excluded. An Ensembl consequence is shown from the GTF path instead. | Each bundled source would keep its own notice | Not approved | SIFT, PolyPhen-2, dbSNP, 1000 Genomes, regulatory-build inputs, and whether any Ensembl redistribution right flows to a commercial holder of the HGMD-PUBLIC or COSMIC rows. GRCh37 and GRCh38 contents differ. |
| HGMD-PUBLIC 2020.4 | Excluded | In the cache. Disclaimer loaded. Public site index was in maintenance. | The disclaimer’s free web use is for non-commercial users. A commercial analysis is not granted on that page. | Not granted on the page reviewed | Restricted. Public availability requires written curator permission. | Excluded | Citation is requested on the disclaimer | Not granted for republication | Whether commercial possession of the bundled copy is permitted |
| COSMIC 102 (GRCh38) and 98 (GRCh37) | Excluded | In the cache. Licensing page loaded. | Free not-for-profit research is described. Commercial and clinical-reporting uses require a licence. | Restricted without a commercial licence, on the page reviewed | Restricted for a commercial product that makes the data available | Excluded | Registration and a commercial licence | Not granted for the commercial uses the page lists | Whether Ensembl’s inclusion satisfies the commercial-licence duty |
| SIFT scores in the cache | Excluded | Author site returned HTTP 502 | Unresolved | Unresolved | Unresolved | Excluded | Not reviewed | Not reviewed | Commercial use, storage, and redistribution of the precomputed scores |
| PolyPhen-2 scores in the cache | Excluded | Author site did not load | Unresolved | Unresolved | Unresolved | Excluded | Not reviewed | Not reviewed | Same as SIFT |
| dbSNP, standalone or from the cache | Not an MVP source | No separate license page opened | Conditional on the NCBI policy for data NCBI distributes | Conditional | Unresolved | Excluded as a VEP or dump source. An identifier inside the ClinVar XML may be stored on that ClinVar record. | Not separately reviewed | Not stated | Redistribution of an extract |
| 1000 Genomes / IGSR frequencies | Not an MVP source | Disclaimer opened | Conditional on citation | Not prohibited on the page, and not granted as a named commercial right | Unresolved. Rights vary between and within datasets. | Excluded | Citation | Not stated | Commercial redistribution. The GRCh38 cache track is remapped. |
| DECIPHER patient and variant data | Excluded | Agreement required. Copying from the site is prohibited. | Restricted without a DAA or DDA | Restricted | Restricted | Restricted | The agreement would have to provide it | Not granted | Whether a future agreement would allow a commercial service |
| OMIM | Excluded | Copyright page did not load | Not reviewed | Not reviewed | Not reviewed | Excluded | Not reviewed | Not reviewed | The entire grant |
| VEP plugins and their dependencies | Excluded | Licenses not opened | Not reviewed | Not reviewed | Not reviewed | Excluded | Not reviewed | Not reviewed | Each plugin, including any non-commercial model, and its dependencies |
| UCSC and NCBI Gene as standalone products | Not an MVP source | License pages not opened | Not reviewed | Not reviewed | Not reviewed. A UCSC track is not assumed to be reusable. | Excluded | Not reviewed | Not reviewed | Both grants |

## 6. Provenance

Every external source used in an analysis keeps enough metadata to reproduce that interpretation after the upstream source moves. Replacing a file updates the current method. It does not rewrite the previous analysis. An unpinned “latest” lookup is not a provenance record. ClinVar weekly XML is not the archive, `00-latest` moves, gnomAD versions change assembly, and HPO forbids silent edits of the ontology.

Fields for every source, where the source has that object:

- Source name, and whether the row is source data, a tool prediction, or a patient observation.
- Version or release, not only “current”, and the relevant database release when the source distinguishes one.
- Retrieval date.
- Official source URL, and the terms URL that was reviewed for the use being made.
- File name.
- Checksum or hash.
- Genome build when coordinates are involved. GRCh37 and GRCh38 are different records. `hg19` and `hg38` are not stored as build tokens.
- Annotation or resource version, including a transcript or reference-sequence accession and version when a consequence is transcript-relative.
- License or terms revision reviewed, plus the attribution text shown to the user.
- Access path: local dataset or API. An API response still stores the source version returned.

Source-specific fields:

- HGNC: HGNC identifier, symbol used on that analysis, file identifier, and download date.
- VEP: software version pinned to Git tag `release/116.3`; the exact command line; `--offline`, `--gtf`, `--fasta`, `--assembly`, `--check_ref`, `--dont_skip`, and whether `--hgvs` was on. Transcript source: Ensembl, filename, the version in the filename (`116` or `87`), FTP URL, and the `CHECKSUMS` value. GTF header pragmas `genome-build`, `genome-version`, and `genome-build-accession`, captured before header lines are removed. FASTA filename, URL, GenBank assembly accession from the FASTA README, `CHECKSUMS` value, and the checksum of the bgzipped FASTA passed to `--fasta`.
- VEP isolation record: the dedicated `HOME`; confirmation that it contained no `vep.ini`; the `VEP_` variables present at start; the argument vector; the `-v` configuration lines. After the execution test in section 4.3, the startup log and the opened-file evidence are stored too. Until that test, the record does not state that the run was cache-free.
- If a cache is later approved as a specific, reviewed artifact: cache release, assembly, and each bundled source version. GRCh37 and GRCh38 are not interchangeable freshness values. A cache ClinVar version stays a different snapshot from the monthly XML, with its own filename and cache version. The MVP does not write those cache fields, because it does not use the cache.
- ClinVar: SCV accession and SCV version as the submitted-assertion identity. One SCV version remains one assertion when it is present in both XML files. VCV accession and RCV accession are stored on the aggregation in which that version appears, not as a second assertion. Both filenames, the shared archive month `YYYY-MM`, both FTP URLs, the retrieval date, and both `.md5` values are stored. The submitter classification, submitter, review status, and conflict status stay on the SCV. The aggregate classification stays on the VCV or the RCV. A GenomIQ interpretation is not written into these fields. The partial VCF is not this source, and a missing VCF row is not stored as a negative ClinVar result.
- gnomAD: dataset version, assembly, filename, URL, retrieval date, and checksum. GRCh38 v4 and native GRCh37 v2.1.1 stay distinct. The v2 liftover file is not a value of this field. The record states that the pinned file was checked for a SpliceAI track. A file that cannot be separated from SpliceAI is not the MVP frequency source.
- HPO: file name, version or date displayed with the term, URL, retrieval date, and checksum. The public display uses that same version. The gene-disease file is not this record.
- ClinGen: curated content type, access date, source URL, and the identifier of the curation that was shown. VCI content is not this record.
- MANE, if it is added later: the MANE release, and both the RefSeq and Ensembl identifiers of the pair. A GRCh37 coordinate produced by moving the patient variant is not a MANE provenance value under the current no-liftover rule.

These fields belong, when they are implemented, in the WES/WGS database. They are not specified here as a schema, and they are not stored in the PGx knowledge base. No schema change is made by this document.

## 7. Unresolved questions that require legal review

Each item below is unresolved. This record does not treat it as permitted. Legal review is required before the named use. Review is not required for this research record to exist, and this list does not authorize the excluded sources in section 1.3.

1. ClinVar. Whether serving the archived assertions through a GenomIQ API, or shipping the XML in a product, is covered by NCBI’s “no restrictions” sentence or left open by the statement that NCBI cannot give unrestricted permission for submitter rights. The sufficiency of customer-facing wording that identifies a star rating and a classification as a submitter assertion, and that identifies a missing VCF row as a property of the partial file, is a product-legal question. The scientific requirement to keep those identities is already set in this record.
2. HGMD-PUBLIC. Whether a commercial organisation may store the 2020.4 copy inside the default VEP cache. What written curator permission would be required before any of those rows are made available outside GenomIQ. The disclaimer’s bar on public availability is a restriction, not an open reading. The possession question is the unresolved part.
3. COSMIC. Whether Ensembl’s inclusion of COSMIC 102 or 98 satisfies the commercial licence, or whether GenomIQ needs its own licence before the cache file is stored. The COSMIC page itself requires a commercial licence for commercial products, clinical reporting, and for-profit research.
4. SIFT and PolyPhen-2. The author sites did not load, and the Ensembl method page does not state their licenses. Commercial use, local storage, and redistribution of the precomputed scores are unresolved. The GRCh37 cache versions were not described on that method page.
5. dbSNP. No separate license page was opened. Redistribution of a dbSNP extract remains unresolved under the NCBI policy’s split between “no restrictions” and “cannot grant unrestricted permission.”
6. 1000 Genomes / IGSR. The disclaimer removes the embargo and asks for citation. It does not name commercial redistribution, and it says rights vary between and within datasets.
7. Default-cache scope. The cache file was not downloaded. Any bundled dataset that was not in the opened contents table is unreviewed. The named third-party rows are not approved even though they are listed.
8. Regulatory build 1.0. Its external inputs were not itemized, so its redistribution is unresolved.
9. VEP plugins. Each plugin’s license, including any non-commercial model, and the licenses of plugin dependencies.
10. VEP container images. Licenses of the base image and bundled libraries. Apache NOTICE handling is a known condition if the VEP program itself is distributed; the container bill of materials is the unresolved part.
11. HPO. Acknowledgement, public version, and unmodified relationships are explicit conditions. Selling the files, sublicensing them, or serving a modified subset in a paid product is not addressed. The license does not say upstream sources inside annotation files were cleared.
12. MANE and RefSeq. No source-specific commercial-redistribution clause was found beyond the NCBI and Ensembl policies.
13. gnomAD. CC0 is the stated grant for primary data. The implementation still has to show that the selected file does not contain the SpliceAI track. A commercial SpliceAI licence, if that predictor is proposed later, was not reviewed.
14. OMIM. The copyright page did not load. The entire grant is unread. HPO rows that point at OMIM do not clear it.
15. ClinGen VCI. Separate terms were named and not opened.
16. DECIPHER. No agreement is in place. Whether a future agreement would allow a commercial service is unknown.
17. Trademarks. No permission is held to put “gnomAD” in a product name, to use the gnomAD logo, or to use the ClinGen logo. Those pages restrict that use. A proposal to use the marks needs the permission they describe.
18. Ensembl third-party flow-down. The content disclaimer says users are responsible for third-party constraints. It does not state that Ensembl’s redistribution of HGMD-PUBLIC, COSMIC, or the other bundled sets grants a commercial organisation the right to store or ship those sets.

## 8. Boundary of this record

This document does not authorize implementation, a database change, a download of the annotation files, installation of VEP, construction of a cache, or a container build. It does not move the Linear issue.

Internal design may use the intended sources in section 1.1 and the command in section 4.3 as the specification to design against. Design of the default human cache waits on the unresolved items in section 7. Shipping any of these files onward waits on the redistribution items in that same section. A run is not described as cache-free until the execution test in section 4.3 has been recorded. The 1 December 2026 attempt is section 9: CACHE-FREE NOT VERIFIED.

Later implementation work, none of it authorized here, is: counsel review of section 7; a second attempt to read the OMIM, SIFT, and PolyPhen-2 pages; a cache-isolation execution test on a machine where VEP 116.3 actually runs; pinning checksums, the chromosome-name decision, and SpliceAI absence at pin time; and a versioned provenance register in the WES/WGS database using section 6. After that annotator exists, MANE, a direct RefSeq set, and any cleared plugin can be considered only by a new licensing pass.

## 9. Technical verification, 1 December 2026

This section records a verification attempt. It does not change the source list, the license classifications, or the cache exclusion. It does not specify an implementation. Three labels are used:

- Verified fact: a byte, header, or release page that was read on this date.
- Intended configuration: the command and files in sections 1 and 4. They remain the specification. They were not executed.
- Unresolved: a check that this attempt could not complete.

The full GTF and FASTA files were not downloaded. Sizes below are HTTP `Content-Length` values. Prefixes are the first 512 KiB of each GTF gzip and the first 256 KiB of each FASTA gzip, decompressed only until the gzip member ended. No `.fai` is published beside either primary-assembly FASTA (HTTP 404). Directory `CHECKSUMS` lines were read and were not recomputed.

### 9.1 VEP 116.3

Result: NOT VERIFIED as runnable in this environment.

The GitHub release tag `release/116.3` returned HTTP 200. It is not a draft or a prerelease. `published_at` is 2026-10-09T14:05:18Z. The release has no uploaded binary assets. The API exposes a source tarball URL only. That tag was not downloaded and not run.

On this machine, `vep`, `perl`, and `docker` were absent from `PATH`. `wsl.exe` is present and reported that Windows Subsystem for Linux is not installed. `%USERPROFILE%\.vep` does not exist. No environment variable whose name starts with `VEP_` was set. Another VEP version was not substituted.

### 9.2 Cache-free execution

Result: CACHE-FREE NOT VERIFIED.

No VEP process was started, so there is no command line, startup log, or list of files a VEP process opened. The absent `--cache` flag is not evidence. The isolation controls in section 4.3 were not exercised by a running process. The local absence of `.vep` and of `VEP_` variables describes this workstation before any run. It does not show what VEP would open.

### 9.3 GRCh38 resources

Identity of the published files: verified from headers and prefixes. Use together by VEP: NOT VERIFIED.

| Object | What was read |
| --- | --- |
| `Homo_sapiens.GRCh38.116.gtf.gz` | HTTP 200. 141,121,632 bytes. Last-Modified Thu, 26 Mar 2026 15:58:03 GMT. URL `https://ftp.ensembl.org/pub/release-116/gtf/homo_sapiens/Homo_sapiens.GRCh38.116.gtf.gz`. |
| GTF pragmas | `#!genome-build GRCh38.p14`, `#!genome-version GRCh38`, `#!genome-date 2013-12`, `#!genome-build-accession GCA_000001405.29`, `#!genebuild-last-updated 2025-11`. |
| `Homo_sapiens.GRCh38.dna.primary_assembly.fa.gz` | HTTP 200. 881,964,081 bytes. Last-Modified Mon, 23 Mar 2026 13:53:05 GMT. The DNA README in that directory states GenBank assembly ID GCA_000001405.29. |
| FASTA first record | `>1 dna:chromosome chromosome:GRCh38:1:1:248956422:1 REF` |

The filename version is 116. The same directory’s GTF README defines that filename field as the Ensembl version from which the data were exported. The genebuild date in the pragma is 2025-11. This is not the GRCh37 pair in section 9.4.

The decompressed GTF prefix contained only seqname `1`, with no `chr` prefix, across 29,103 lines before the partial gzip ended. Feature types in that prefix included gene, transcript, exon, CDS, start_codon, stop_codon, five_prime_utr, and three_prime_utr. Attribute counts in that prefix: `gene_id` present, `gene_name` present, `protein_id` present, `hgnc_id` absent, `tag "MANE_Select"` present (2,461 occurrences), `MANE_Plus_Clinical` absent. The README tag list still does not name MANE. The prefix is chromosome 1 only. It is not a whole-file census. `tag "MANE_Select"` is text in the GTF. It was not shown to appear in VEP output.

### 9.4 GRCh37 resources

Identity of the published files: verified from headers and prefixes. Use together by VEP: NOT VERIFIED.

| Object | What was read |
| --- | --- |
| `Homo_sapiens.GRCh37.87.gtf.gz` | HTTP 200. 42,400,095 bytes. Last-Modified Mon, 20 Mar 2017 17:04:05 GMT. URL `https://ftp.ensembl.org/pub/grch37/release-116/gtf/homo_sapiens/Homo_sapiens.GRCh37.87.gtf.gz`. The GTF README in that directory has the same Last-Modified timestamp and defines the filename version field as the Ensembl version of the export. |
| GTF pragmas | `#!genome-build GRCh37.p13`, `#!genome-version GRCh37`, `#!genome-date 2009-02`, `#!genome-build-accession NCBI:GCA_000001405.14`, `#!genebuild-last-updated 2013-09`. |
| `Homo_sapiens.GRCh37.dna.primary_assembly.fa.gz` | HTTP 200. 869,923,173 bytes. Last-Modified Fri, 27 Nov 2015 19:02:18 GMT. The DNA README in that directory states GenBank assembly ID GCA_000001405.14. |
| FASTA first record | `>1 dna:chromosome chromosome:GRCh37:1:1:249250621:1 REF` |

The decompressed GTF prefix contained only seqname `1`, with no `chr` prefix, across 32,193 lines. `gene_id`, `gene_name`, and `protein_id` were present. `hgnc_id`, `MANE_Select`, and `MANE_Plus_Clinical` were absent from that prefix. The header does not contain the token 87. The filename does, and the README defines that token as the export version.

This pair is not a GRCh38 release-116 annotation set. The genebuild dates are 2013-09 and 2025-11. The accessions are GCA_000001405.14 and GCA_000001405.29. Chromosome 1 in the FASTA headers is 249,250,621 bp on GRCh37 and 248,956,422 bp on GRCh38. The GRCh37 FASTA file date is 2015 and the GTF file date is 2017. The GRCh38 files are dated March 2026.

### 9.5 Output fields

No synthetic VCF was annotated, because VEP did not run. Capabilities below are execution results, not readings of the VEP manual.

| Field | Execution result | Separate observation about the GTF prefix |
| --- | --- | --- |
| Consequence | NOT VERIFIED | Not a GTF column. |
| Gene | NOT VERIFIED | `gene_id` is present in both prefixes. That is not a VEP Gene value. |
| Feature / transcript | NOT VERIFIED | `transcript_id` is present in both prefixes. That is not a VEP Feature value. |
| Biotype | NOT VERIFIED. The intended command does not pass `--biotype`. | `gene_biotype` and `transcript_biotype` are present in the prefixes. |
| Exon number | NOT VERIFIED. The intended command does not pass `--numbers`. | `exon_number` is present in the prefixes. |
| Protein identifier | NOT VERIFIED. The intended command does not pass `--protein`. | `protein_id` is present in both prefixes. |
| HGVS c. | NOT VERIFIED. `--hgvs` was not run. | Not a GTF attribute. |
| HGVS p. | NOT VERIFIED. `--hgvs` was not run. | Not a GTF attribute. |
| HGNC symbol or `HGNC_ID` as a VEP column | NOT VERIFIED, and not claimed from the GTF | `gene_name` is present. `hgnc_id` was absent from both prefixes. `gene_name` is not `HGNC_ID`. |
| MANE as a VEP column | NOT VERIFIED. `--mane` was not run. | GRCh38 prefix contains `tag "MANE_Select"`. GRCh37 prefix did not. A tag in the GTF is not a VEP MANE column. |
| Protein domains | NOT VERIFIED | Not observed as a domain annotation in the prefixes. |

### 9.6 Sequence names

Verified for the records that were read: FASTA sequence token `1` and GTF seqname `1` on both assemblies. The GTF READMEs say chromosome names have no `chr` prefix. The inspected prefixes had no `chr` seqname. A whole-file comparison of every FASTA sequence with every GTF seqname was not done.

A VCF row whose `CHROM` is `1` uses the same token as these sampled reference names. A VCF row whose `CHROM` is `chr1` does not. TIM-53 keeps the original spelling, and without a registered alias those two strings are different keys. No alias was added here. A chromosome-name mapping policy, including mitochondrial `MT` versus `M`, is a future implementation decision.

### 9.7 gnomAD

gnomAD exact production file/release: NOT YET PINNED.

The commitment in section 3.4 is unchanged: a GRCh38 v4 release whose patch is chosen at pin time, and native GRCh37 v2.1.1. The Ensembl cache label gnomAD v4.1 is not that pin.

## Appendix. Pages opened

Required pages and where they landed:

| Requested URL | Final URL | Title |
| --- | --- | --- |
| https://www.ncbi.nlm.nih.gov/clinvar/docs/maintenance_use/ | same | Accessing and using data in ClinVar |
| https://www.ncbi.nlm.nih.gov/clinvar/docs/access/ | same | How to access ClinVar data |
| https://www.ncbi.nlm.nih.gov/clinvar/intro/ | same | What is ClinVar? |
| https://www.ncbi.nlm.nih.gov/clinvar/ | same | ClinVar - Home |
| https://gnomad.broadinstitute.org/policies | same | Policies \| gnomAD |
| https://gnomad.broadinstitute.org/ | same | gnomAD |
| https://www.ensembl.org/about/articles/ensembl-content-disclaimer | same | Use of Ensembl content and data — About Ensembl |
| https://www.ensembl.org/about/articles/software-license | same | Software license — About Ensembl |
| https://www.ensembl.org/info/docs/tools/vep/script/vep_download.html | https://jun2026.archive.ensembl.org/info/docs/tools/vep/script/vep_download.html | Download and install |
| https://github.com/Ensembl/ensembl-vep | same | GitHub - Ensembl/ensembl-vep |
| https://github.com/Ensembl/ensembl-vep/releases | same | Releases · Ensembl/ensembl-vep |
| https://human-phenotype-ontology.github.io/license.html | https://hpo.jax.org/ | Human Phenotype Ontology |
| https://human-phenotype-ontology.github.io/ | https://hpo.jax.org/ | Human Phenotype Ontology |
| https://hgnc.genenames.org/about/license/ | https://www.genenames.org/about/license/ | HGNC License Agreement |
| https://www.genenames.org/about/ | same | About the HGNC |
| https://hgnc.genenames.org/ | https://www.genenames.org/ | Home \| HUGO Gene Nomenclature Committee |

Additional official pages opened because a required page linked them or the licensing question was otherwise unanswered:

- https://www.ncbi.nlm.nih.gov/home/about/policies/
- https://www.ncbi.nlm.nih.gov/clinvar/docs/review_status/
- https://gnomad.broadinstitute.org/data
- https://hpo.jax.org/license
- https://obophenotype.github.io/human-phenotype-ontology/
- https://obophenotype.github.io/human-phenotype-ontology/annotations/genes_to_disease/
- https://www.ncbi.nlm.nih.gov/refseq/MANE/
- https://www.ncbi.nlm.nih.gov/refseq/
- https://www.deciphergenomics.org/about/data-sharing
- https://clinicalgenome.org/docs/terms-of-use/
- https://www.ensembl.org/info/docs/tools/vep/script/vep_cache.html redirected to https://jun2026.archive.ensembl.org/info/docs/tools/vep/script/vep_cache.html — “Annotation sources”.
- https://jun2026.archive.ensembl.org/info/docs/tools/vep/script/vep_options.html — “Running Ensembl VEP”.
- https://jun2026.archive.ensembl.org/info/genome/variation/species/sources_documentation.html — “Data sources”. No license text.
- https://jun2026.archive.ensembl.org/info/genome/variation/prediction/protein_function.html — “Pathogenicity predictions”.
- https://www.hgmd.cf.ac.uk/docs/disclaimer.html — “HGMD® Disclaimer”.
- https://cancer.sanger.ac.uk/cosmic/license redirected to https://www.cosmickb.org/licensing/ — “Licensing”.
- https://www.internationalgenome.org/faq/do-i-need-permission-to-use-igsr-data-in-my-own-scientific-research/
- https://www.internationalgenome.org/IGSR_disclaimer/ — “IGSR Disclaimer | 1000 Genomes”.
- https://www.gencodegenes.org/pages/faq.html — “GENCODE - FAQ”.
- https://www.ebi.ac.uk/about/terms-of-use/ — “Terms of Use | EMBL-EBI”. Last revised 14 October 2026.
- https://jun2026.archive.ensembl.org/info/docs/tools/vep/vep_formats.html — “Data formats”.
- https://ftp.ensembl.org/pub/release-116/gtf/homo_sapiens/ and its README.
- https://ftp.ensembl.org/pub/release-116/fasta/homo_sapiens/dna/README — assembly GCA_000001405.29.
- https://ftp.ensembl.org/pub/grch37/release-116/gtf/homo_sapiens/ — `Homo_sapiens.GRCh37.87.gtf.gz`.
- https://ftp.ensembl.org/pub/grch37/release-116/fasta/homo_sapiens/dna/README — assembly GCA_000001405.14.
- https://www.gencodegenes.org/human/release_50.html — “Human Release 50”.
- https://www.gencodegenes.org/human/release_50lift37.html — “Human Release 50 (mapped to GRCh37)”.
- https://www.gencodegenes.org/human/release_19.html — “Human Release 19”.
- https://www.gencodegenes.org/pages/data_format.html — GENCODE GTF fields, including optional `hgnc_id`.
- https://www.gencodegenes.org/pages/tags.html — `MANE_Select` and `MANE_Plus_Clinical`.
- https://www.ncbi.nlm.nih.gov/clinvar/docs/ftp_primer/ — last updated 2024-01-28.
- https://ftp.ncbi.nlm.nih.gov/pub/clinvar/xml/ — monthly VCV files and `.md5` siblings.
- https://ftp.ncbi.nlm.nih.gov/pub/clinvar/xml/_README — VCV and RCV filenames. Last updated 2 September 2025.

Header checks, not downloads, confirmed HTTP 200 for the two selected GTF files and the two selected primary-assembly FASTA files.

Inaccessible:

- https://www.omim.org/help/copyright remained on a Cloudflare verification page. Its terms were not read.
- https://clinicalgenome.org/tools/clingen-website/terms-of-use/ returned “Not Found”. The terms were read at the URL the ClinGen site actually links.
- https://sift.bii.a-star.edu.sg/ and https://sift.bii.a-star.edu.sg/www/SIFT_help.html returned HTTP 502. The SIFT license was not read.
- http://genetics.bwh.harvard.edu/pph2/dokuwiki/overview and https://genetics.bwh.harvard.edu/pph2/dokuwiki/overview did not load. The PolyPhen-2 license was not read.
- https://www.hgmd.cf.ac.uk/ac/index.php showed “HGMD is currently offline for server maintenance.” The disclaimer page above did load.
