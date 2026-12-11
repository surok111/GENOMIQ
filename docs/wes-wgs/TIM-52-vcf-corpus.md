# TIM-52 — synthetic VCF corpus

No laboratory VCF, consented research genome, or patient file was present in the repository at audit time. This corpus is entirely synthetic. It is safe to keep in the repo and it contains no PHI.

Regenerate it with:

```text
.venv\Scripts\python.exe tests\fixtures\wes_wgs\build_corpus.py
```

The script is deterministic. Checksums, byte sizes, build, VCF version, legal status, and the expected future-parser behavior are in `tests/fixtures/wes_wgs/MANIFEST.json`.

`90_streaming_grch38_v42.vcf` is 2,000 SNVs (72,207 bytes). That is the committed streaming fixture. It is not a production-sized WES or WGS file. Raise `STREAMING_RECORDS` in the builder when a larger local stream is needed. Do not commit a generated patient-scale file.

## Expected parser behavior

Behavior below is the contract for the parser that does not exist yet. It follows `docs/wes-wgs/TIM-51-mvp-input-matrix.md`.

| File | Role | Build | Version | Expected behavior |
| --- | --- | --- | --- | --- |
| `01_grch38_snv_v42.vcf` | positive | GRCh38 | 4.2 | Normalize and annotate the heterozygous SNV. Keep GT `0/1`. |
| `02_grch37_indel_v43.vcf` | positive | GRCh37 | 4.3 | Normalize the small deletion on GRCh37. Do not liftover. |
| `03_missing_qual_filter_info_v44.vcf` | edge | GRCh38 | 4.4 | Accept. QUAL, FILTER, and INFO stay missing. |
| `04_missing_gt_v45.vcf` | edge | GRCh38 | 4.5 | Preserve the site. Block every action that needs GT. |
| `05_partial_genotype_metrics_v42.vcf` | edge | GRCh38 | 4.2 | GT is usable. DP and GQ stay missing. |
| `06_multiallelic_v42.vcf` | edge | GRCh38 | 4.2 | Keep both ALT alleles tied to one source record. |
| `07_phased_v42.vcf` | positive | GRCh38 | 4.2 | Keep phased `0\|1`. |
| `08_unphased_v42.vcf` | positive | GRCh38 | 4.2 | Keep unphased `0/1`. Do not invent a phase set. |
| `09_unnormalized_indel_v42.vcf` | edge | GRCh38 | 4.2 | Preserve the padded indel and record a left-alignment candidate. |
| `10_duplicate_records_v42.vcf` | edge | GRCh38 | 4.2 | Preserve both rows and report the duplicate. |
| `11_symbolic_sv_v42.vcf` | edge | GRCh38 | 4.2 | Preserve. Symbolic SV is unsupported. |
| `12_cnv_v44.vcf` | edge | GRCh38 | 4.4 | Preserve. CNV is unsupported. |
| `13_mtdna_v42.vcf` | edge | GRCh38 | 4.2 | Preserve `chrM` off the nuclear path. |
| `14_repeat_expansion_v42.vcf` | edge | GRCh38 | 4.2 | Preserve. Repeat expansion is unsupported. |
| `15_complex_mnv_v42.vcf` | edge | GRCh38 | 4.2 | Preserve the MNV. Do not split it into SNVs. |
| `16_gvcf_non_ref_v42.vcf` | negative | GRCh38 | 4.2 | Reject for MVP analysis. |
| `17_multisample_v42.vcf` | negative | GRCh38 | 4.2 | Reject. Do not pick a sample. |
| `18_missing_build_v42.vcf` | negative | none | 4.2 | Preserve and block normalization until a build is declared. |
| `19_malformed_columns.vcf` | negative | GRCh38 | 4.2 | Reject the broken record with line context. |
| `20_not_a_vcf.bcf` | negative | none | none | Reject. BCF is out of MVP. |
| `21_family.ped` | negative | none | none | Out of scope. No inheritance call. |
| `90_streaming_grch38_v42.vcf` | positive | GRCh38 | 4.2 | Stream 2,000 SNVs without loading the whole file as one string. |

Caller-style labels in the manifest are labels for the fixture shape. They are not outputs of GATK, DeepVariant, or any laboratory pipeline.
