"""Записывает синтетический корпус VCF TIM-52 и манифест контрольных сумм.

Каждый файл выдуман: это не геном пациента, не публичный исследовательский
геном и не лабораторная выдача. Повторный запуск переписывает те же байты,
поэтому SHA-256 не меняется.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STREAMING_RECORDS = 2000


def _vcf(version: str, meta: list[str], samples: list[str], rows: list[str]) -> str:
    """Собрать текст VCF: строка fileformat, мета-строки, заголовок колонок и записи.

    Колонки FORMAT и образцов добавляются только если список samples не пустой.
    В конец всегда ставится перевод строки, чтобы файл заканчивался пустой строкой.
    """
    header = [f"##fileformat=VCFv{version}", *meta]
    columns = ["#CHROM", "POS", "ID", "REF", "ALT", "QUAL", "FILTER", "INFO"]
    if samples:
        columns.extend(["FORMAT", *samples])
    lines = header + ["\t".join(columns), *rows, ""]
    return "\n".join(lines)


def _row(
    chrom: str,
    pos: int,
    ref: str,
    alt: str,
    *,
    rsid: str = ".",
    qual: str = "50",
    filt: str = "PASS",
    info: str = ".",
    fmt: str | None = "GT",
    sample: str | None = "0/1",
) -> str:
    """Собрать одну запись VCF из восьми обязательных полей, через таб.

    FORMAT и вызов образца дописываются, только если fmt задан. sample=None
    оставляет поле образца пустым, а не подставляет генотип.
    """
    fields = [chrom, str(pos), rsid, ref, alt, qual, filt, info]
    if fmt is not None:
        fields.append(fmt)
        fields.append("" if sample is None else sample)
    return "\t".join(fields)


CASES: list[dict] = [
    {
        "name": "01_grch38_snv_v42.vcf",
        "role": "positive",
        "vcf_version": "4.2",
        "build": "GRCh38",
        "caller_style": "single-sample GATK-like",
        "expected": "Accept. Normalize and annotate the heterozygous SNV. Preserve GT 0/1.",
        "body": _vcf(
            "4.2",
            [
                "##reference=GRCh38",
                "##contig=<ID=chr1,length=248956422,assembly=GRCh38>",
                "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">",
            ],
            ["SAMPLE1"],
            [_row("chr1", 100000, "A", "G", rsid="rs0", sample="0/1")],
        ),
    },
    {
        "name": "02_grch37_indel_v43.vcf",
        "role": "positive",
        "vcf_version": "4.3",
        "build": "GRCh37",
        "caller_style": "single-sample DeepVariant-like",
        "expected": "Accept. Normalize the small deletion against GRCh37. Do not liftover to GRCh38.",
        "body": _vcf(
            "4.3",
            [
                "##reference=GRCh37",
                "##contig=<ID=1,length=249250621,assembly=GRCh37>",
                "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">",
            ],
            ["SAMPLE1"],
            [_row("1", 200000, "AT", "A", sample="0/1")],
        ),
    },
    {
        "name": "03_missing_qual_filter_info_v44.vcf",
        "role": "edge",
        "vcf_version": "4.4",
        "build": "GRCh38",
        "caller_style": "minimal header",
        "expected": "Accept the SNV. Keep QUAL, FILTER, and INFO as missing. Do not invent PASS or a score.",
        "body": _vcf(
            "4.4",
            [
                "##reference=GRCh38",
                "##contig=<ID=chr1,length=248956422,assembly=GRCh38>",
                "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">",
            ],
            ["SAMPLE1"],
            [_row("chr1", 300000, "C", "T", qual=".", filt=".", info=".", sample="1/1")],
        ),
    },
    {
        "name": "04_missing_gt_v45.vcf",
        "role": "edge",
        "vcf_version": "4.5",
        "build": "GRCh38",
        "caller_style": "sites-only",
        "expected": "Preserve the site. Block zygosity, inheritance, and GT filters. Do not infer 0/0 or 0/1.",
        "body": _vcf(
            "4.5",
            [
                "##reference=GRCh38",
                "##contig=<ID=chr2,length=242193529,assembly=GRCh38>",
            ],
            [],
            [_row("chr2", 400000, "G", "A", fmt=None, sample=None)],
        ),
    },
    {
        "name": "05_partial_genotype_metrics_v42.vcf",
        "role": "edge",
        "vcf_version": "4.2",
        "build": "GRCh38",
        "caller_style": "GT present, DP GQ absent",
        "expected": "Accept. GT is usable. DP and GQ stay missing and cannot be filtered on.",
        "body": _vcf(
            "4.2",
            [
                "##reference=GRCh38",
                "##contig=<ID=chr1,length=248956422,assembly=GRCh38>",
                "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">",
            ],
            ["SAMPLE1"],
            [_row("chr1", 500000, "A", "C", sample="0/1")],
        ),
    },
    {
        "name": "06_multiallelic_v42.vcf",
        "role": "edge",
        "vcf_version": "4.2",
        "build": "GRCh38",
        "caller_style": "multiallelic site",
        "expected": "Preserve one source record. Represent ALT G and ALT T separately. Do not collapse them.",
        "body": _vcf(
            "4.2",
            [
                "##reference=GRCh38",
                "##contig=<ID=chr1,length=248956422,assembly=GRCh38>",
                "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">",
            ],
            ["SAMPLE1"],
            [_row("chr1", 600000, "A", "G,T", sample="1/2")],
        ),
    },
    {
        "name": "07_phased_v42.vcf",
        "role": "positive",
        "vcf_version": "4.2",
        "build": "GRCh38",
        "caller_style": "phased genotype",
        "expected": "Accept and keep phase. The genotype is 0|1, not an unphased 0/1.",
        "body": _vcf(
            "4.2",
            [
                "##reference=GRCh38",
                "##contig=<ID=chr1,length=248956422,assembly=GRCh38>",
                "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">",
            ],
            ["SAMPLE1"],
            [_row("chr1", 700000, "A", "G", sample="0|1")],
        ),
    },
    {
        "name": "08_unphased_v42.vcf",
        "role": "positive",
        "vcf_version": "4.2",
        "build": "GRCh38",
        "caller_style": "unphased genotype",
        "expected": "Accept. Keep the genotype unphased. Do not invent a phase set.",
        "body": _vcf(
            "4.2",
            [
                "##reference=GRCh38",
                "##contig=<ID=chr1,length=248956422,assembly=GRCh38>",
                "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">",
            ],
            ["SAMPLE1"],
            [_row("chr1", 800000, "A", "G", sample="0/1")],
        ),
    },
    {
        "name": "09_unnormalized_indel_v42.vcf",
        "role": "edge",
        "vcf_version": "4.2",
        "build": "GRCh38",
        "caller_style": "right-padded indel",
        "expected": "Preserve the original alleles and record a left-alignment candidate. Do not drop the source record.",
        "body": _vcf(
            "4.2",
            [
                "##reference=GRCh38",
                "##contig=<ID=chr1,length=248956422,assembly=GRCh38>",
                "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">",
            ],
            ["SAMPLE1"],
            [_row("chr1", 900000, "GAC", "G", sample="0/1")],
        ),
    },
    {
        "name": "10_duplicate_records_v42.vcf",
        "role": "edge",
        "vcf_version": "4.2",
        "build": "GRCh38",
        "caller_style": "duplicated site",
        "expected": "Preserve both rows. Emit a duplicate-record finding. Do not silently keep only the first.",
        "body": _vcf(
            "4.2",
            [
                "##reference=GRCh38",
                "##contig=<ID=chr1,length=248956422,assembly=GRCh38>",
                "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">",
            ],
            ["SAMPLE1"],
            [
                _row("chr1", 110000, "A", "G", sample="0/1"),
                _row("chr1", 110000, "A", "G", sample="0/1"),
            ],
        ),
    },
    {
        "name": "11_symbolic_sv_v42.vcf",
        "role": "edge",
        "vcf_version": "4.2",
        "build": "GRCh38",
        "caller_style": "symbolic ALT",
        "expected": "Ingest and preserve. Mark symbolic SV unsupported. Do not normalize as a small indel.",
        "body": _vcf(
            "4.2",
            [
                "##reference=GRCh38",
                "##contig=<ID=chr1,length=248956422,assembly=GRCh38>",
                "##ALT=<ID=DEL,Description=\"Deletion\">",
                "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">",
            ],
            ["SAMPLE1"],
            [_row("chr1", 120000, "N", "<DEL>", info="SVTYPE=DEL;END=120500", sample="0/1")],
        ),
    },
    {
        "name": "12_cnv_v44.vcf",
        "role": "edge",
        "vcf_version": "4.4",
        "build": "GRCh38",
        "caller_style": "copy-number symbolic allele",
        "expected": "Ingest and preserve. Mark CNV unsupported. Do not annotate CN as an SNV.",
        "body": _vcf(
            "4.4",
            [
                "##reference=GRCh38",
                "##contig=<ID=chr1,length=248956422,assembly=GRCh38>",
                "##ALT=<ID=DUP,Description=\"Duplication\">",
                "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">",
                "##FORMAT=<ID=CN,Number=1,Type=Integer,Description=\"Copy number\">",
            ],
            ["SAMPLE1"],
            [_row("chr1", 130000, "N", "<DUP>", info="SVTYPE=DUP;END=140000", fmt="GT:CN", sample="0/1:3")],
        ),
    },
    {
        "name": "13_mtdna_v42.vcf",
        "role": "edge",
        "vcf_version": "4.2",
        "build": "GRCh38",
        "caller_style": "mitochondrial site",
        "expected": "Ingest and preserve. Keep off the nuclear SNV path. Do not liftover or reinterpret as chr1.",
        "body": _vcf(
            "4.2",
            [
                "##reference=GRCh38",
                "##contig=<ID=chrM,length=16569,assembly=GRCh38>",
                "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">",
            ],
            ["SAMPLE1"],
            [_row("chrM", 1500, "A", "G", sample="1/1")],
        ),
    },
    {
        "name": "14_repeat_expansion_v42.vcf",
        "role": "edge",
        "vcf_version": "4.2",
        "build": "GRCh38",
        "caller_style": "repeat expansion symbolic allele",
        "expected": "Ingest and preserve. Mark repeat expansion unsupported.",
        "body": _vcf(
            "4.2",
            [
                "##reference=GRCh38",
                "##contig=<ID=chr1,length=248956422,assembly=GRCh38>",
                "##ALT=<ID=STR,Description=\"Short tandem repeat\">",
                "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">",
            ],
            ["SAMPLE1"],
            [_row("chr1", 150000, "GCA", "<STR12>", info="SVTYPE=STR", sample="0/1")],
        ),
    },
    {
        "name": "15_complex_mnv_v42.vcf",
        "role": "edge",
        "vcf_version": "4.2",
        "build": "GRCh38",
        "caller_style": "multi-nucleotide substitution",
        "expected": "Ingest and preserve. Do not silently split the MNV into two SNVs.",
        "body": _vcf(
            "4.2",
            [
                "##reference=GRCh38",
                "##contig=<ID=chr1,length=248956422,assembly=GRCh38>",
                "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">",
            ],
            ["SAMPLE1"],
            [_row("chr1", 160000, "AC", "GT", sample="0/1")],
        ),
    },
    {
        "name": "16_gvcf_non_ref_v42.vcf",
        "role": "negative",
        "vcf_version": "4.2",
        "build": "GRCh38",
        "caller_style": "gVCF reference block",
        "expected": "Reject for MVP analysis. Preserve bytes only with status rejected-for-mvp. Do not treat the block as a called SNV.",
        "body": _vcf(
            "4.2",
            [
                "##reference=GRCh38",
                "##contig=<ID=chr1,length=248956422,assembly=GRCh38>",
                "##ALT=<ID=NON_REF,Description=\"Non-reference\">",
                "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">",
            ],
            ["SAMPLE1"],
            [_row("chr1", 170000, "A", "<NON_REF>", info="END=180000", sample="0/0")],
        ),
    },
    {
        "name": "17_multisample_v42.vcf",
        "role": "negative",
        "vcf_version": "4.2",
        "build": "GRCh38",
        "caller_style": "two-sample VCF",
        "expected": "Reject. Do not choose SAMPLE1 or SAMPLE2 silently.",
        "body": _vcf(
            "4.2",
            [
                "##reference=GRCh38",
                "##contig=<ID=chr1,length=248956422,assembly=GRCh38>",
                "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">",
            ],
            ["SAMPLE1", "SAMPLE2"],
            ["\t".join(["chr1", "180000", ".", "A", "G", "40", "PASS", ".", "GT", "0/1", "0/0"])],
        ),
    },
    {
        "name": "18_missing_build_v42.vcf",
        "role": "negative",
        "vcf_version": "4.2",
        "build": None,
        "caller_style": "no assembly metadata",
        "expected": "Preserve the file and block normalization, annotation, and frequency lookup until a build is declared.",
        "body": _vcf(
            "4.2",
            ["##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">"],
            ["SAMPLE1"],
            [_row("chr1", 190000, "A", "G", sample="0/1")],
        ),
    },
    {
        "name": "19_malformed_columns.vcf",
        "role": "negative",
        "vcf_version": "4.2",
        "build": "GRCh38",
        "caller_style": "broken record",
        "expected": "Reject the broken record with line context. Do not invent REF or ALT.",
        "body": "\n".join(
            [
                "##fileformat=VCFv4.2",
                "##reference=GRCh38",
                "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tSAMPLE1",
                "chr1\t200000\t.\tA",
                "",
            ]
        ),
    },
    {
        "name": "20_not_a_vcf.bcf",
        "role": "negative",
        "vcf_version": None,
        "build": None,
        "caller_style": "BCF name without a BCF payload",
        "expected": "Reject. BCF is out of MVP even when the payload is real BCF.",
        "body": "this is not a BCF payload\n",
    },
    {
        "name": "21_family.ped",
        "role": "negative",
        "vcf_version": None,
        "build": None,
        "caller_style": "pedigree sidecar",
        "expected": "Out of scope. Do not compute inheritance or segregation from this file.",
        "body": "\n".join(
            [
                "#FAM\tIND\tPAT\tMAT\tSEX\tPHENO",
                "FAM1\tSAMPLE1\t0\t0\t1\t2",
                "",
            ]
        ),
    },
]


def _streaming_case() -> dict:
    """Собрать большой положительный кейс: STREAMING_RECORDS однотипных SNV на chr1.

    Позиции идут подряд от 1_000_000. Файл нужен, чтобы парсер читал поток,
    а не держал весь VCF в памяти. Байты стабильны между запусками.
    """
    meta = [
        "##reference=GRCh38",
        "##contig=<ID=chr1,length=248956422,assembly=GRCh38>",
        "##FORMAT=<ID=GT,Number=1,Type=String,Description=\"Genotype\">",
    ]
    rows = [
        _row("chr1", 1_000_000 + index, "A", "G", sample="0/1")
        for index in range(STREAMING_RECORDS)
    ]
    return {
        "name": "90_streaming_grch38_v42.vcf",
        "role": "positive",
        "vcf_version": "4.2",
        "build": "GRCh38",
        "caller_style": "synthetic stream of SNVs",
        "expected": (
            f"Accept while streaming {STREAMING_RECORDS} records. "
            "Do not require the whole file in memory."
        ),
        "body": _vcf("4.2", meta, ["SAMPLE1"], rows),
    }


def main() -> None:
    """Записать все кейсы на диск и пересобрать MANIFEST.json.

    Для каждого файла считает SHA-256 и размер, затем сохраняет роль, версию
    VCF, сборку и ожидаемое поведение парсера. Повторный запуск даёт те же байты.
    """
    cases = [*CASES, _streaming_case()]
    manifest_files = []
    for case in cases:
        path = ROOT / case["name"]
        payload = case["body"].encode("utf-8")
        path.write_bytes(payload)
        digest = hashlib.sha256(payload).hexdigest()
        manifest_files.append(
            {
                "path": f"tests/fixtures/wes_wgs/{case['name']}",
                "sha256": digest,
                "bytes": len(payload),
                "legal_status": "synthetic; no patient, research-genome, or laboratory sample",
                "source": "tests/fixtures/wes_wgs/build_corpus.py",
                "role": case["role"],
                "vcf_version": case["vcf_version"],
                "build": case["build"],
                "caller_style": case["caller_style"],
                "expected_parser_behavior": case["expected"],
            }
        )
    manifest = {
        "issue": "TIM-52",
        "corpus": "synthetic-wes-wgs-vcf",
        "legal_status": "synthetic only; no PHI and no identifiable genome",
        "files": manifest_files,
    }
    (ROOT / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(f"wrote {len(manifest_files)} files")
    for item in manifest_files:
        print(item["sha256"], item["bytes"], item["path"])


if __name__ == "__main__":
    main()
