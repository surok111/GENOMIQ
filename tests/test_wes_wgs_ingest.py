"""TIM-56 streaming VCF ingestion against the TIM-53 contract and TIM-54 schema."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from wes_wgs_ingest.classify import classify_token
from wes_wgs_ingest.model import IngestError
from wes_wgs_ingest.parse import inspect_vcf, resolve_build
from wes_wgs_ingest.persist import ingest_vcf
from wes_wgs_ingest.reference import (
    RegisteredContig,
    RegisteredReference,
    compare_ref,
    mismatch_blocks_file,
    reference_gate,
)

FIXTURES = ROOT / "tests" / "fixtures" / "wes_wgs"


# Достаёт коды находок из результата разбора.
def _codes(result) -> list[str]:
    return result.codes()


# Проверяет, что структурный разбор ещё не готов к анализу: нормализация не запускалась.
def _assert_not_ready(test: unittest.TestCase, result, structural: str) -> None:
    test.assertEqual(result.structural_outcome, structural)
    test.assertFalse(result.analysis_ready)
    test.assertEqual(result.normalization_status, "not_run")
    test.assertFalse(result.reference_checked)
    test.assertEqual(result.normalized_allele_count, 0)
    test.assertTrue(result.source_identity_matches)
    if structural == "REJECTED":
        test.assertEqual(result.file_outcome, "REJECTED")
        return
    if result.declared_build:
        test.assertEqual(result.file_outcome, "BLOCKED")
        test.assertEqual(result.reference_status, "not_configured")
        test.assertIn("VCF_REFERENCE_NOT_CONFIGURED", _codes(result))
        return
    test.assertEqual(result.file_outcome, structural)
    test.assertEqual(result.reference_status, "not_applicable")
    test.assertNotIn("VCF_REFERENCE_NOT_CONFIGURED", _codes(result))


# Пишет временный VCF и возвращает путь. Файл сам не удаляется.
def _write(text: str) -> Path:
    handle = tempfile.NamedTemporaryFile("w", suffix=".vcf", delete=False, encoding="utf-8", newline="")
    handle.write(text)
    handle.close()
    return Path(handle.name)


# Собирает минимальный однообразцовый VCF нужной версии вокруг переданных строк.
def _sample(body: str, *, version: str = "4.2", meta: str = "##reference=GRCh38\n") -> str:
    return (
        f"##fileformat=VCFv{version}\n"
        f"{meta}"
        '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">\n'
        "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS\n"
        f"{body}"
    )


class CorpusTests(unittest.TestCase):
    # Прогоняет принятые файлы корпуса и сверяет структурный исход, сборку и версию VCF.
    def test_accepted_structural_fixtures(self) -> None:
        expected = {
            "01_grch38_snv_v42.vcf": ("ACCEPTED", "GRCh38", "4.2"),
            "02_grch37_indel_v43.vcf": ("ACCEPTED", "GRCh37", "4.3"),
            "03_missing_qual_filter_info_v44.vcf": ("ACCEPTED", "GRCh38", "4.4"),
            "05_partial_genotype_metrics_v42.vcf": ("ACCEPTED", "GRCh38", "4.2"),
            "06_multiallelic_v42.vcf": ("ACCEPTED", "GRCh38", "4.2"),
            "07_phased_v42.vcf": ("ACCEPTED", "GRCh38", "4.2"),
            "08_unphased_v42.vcf": ("ACCEPTED", "GRCh38", "4.2"),
            "09_unnormalized_indel_v42.vcf": ("ACCEPTED", "GRCh38", "4.2"),
            "10_duplicate_records_v42.vcf": ("ACCEPTED", "GRCh38", "4.2"),
            "90_streaming_grch38_v42.vcf": ("ACCEPTED", "GRCh38", "4.2"),
        }
        for name, (outcome, build, version) in expected.items():
            with self.subTest(name=name):
                result = inspect_vcf(FIXTURES / name, germline="true")
                _assert_not_ready(self, result, outcome)
                self.assertEqual(result.declared_build, build)
                self.assertEqual(result.vcf_version, version)

    # Фикстура 01: гетерозиготный SNV остаётся 0/1, аллель G помечен как пригодный snv.
    def test_single_sample_snv_keeps_gt(self) -> None:
        result = inspect_vcf(FIXTURES / "01_grch38_snv_v42.vcf", germline="true")
        record = result.records[0]
        self.assertEqual(record.alleles[0].token, "G")
        self.assertEqual(record.alleles[0].alt_index, 1)
        self.assertEqual(record.alleles[0].state, "USABLE")
        self.assertEqual(record.alleles[0].primary_class, "snv")
        self.assertEqual(record.genotype_text, "0/1")
        self.assertEqual(record.genotype_state, "PRESENT")

    # Фикстура 02: делеция AT>A на GRCh37 не переносится на другую сборку.
    def test_grch37_small_deletion_is_not_lifted(self) -> None:
        result = inspect_vcf(FIXTURES / "02_grch37_indel_v43.vcf", germline="true")
        allele = result.records[0].alleles[0]
        self.assertEqual(allele.token, "A")
        self.assertEqual(allele.primary_class, "small_indel")
        self.assertEqual(result.declared_build, "GRCh37")
        self.assertNotIn("VCF_LIFTOVER_FORBIDDEN", _codes(result))

    # Фикстура 03: пустые QUAL, FILTER и INFO остаются точкой, генотип 1/1 сохраняется.
    def test_missing_qual_filter_info_stay_dot(self) -> None:
        record = inspect_vcf(FIXTURES / "03_missing_qual_filter_info_v44.vcf").records[0]
        self.assertEqual(record.qual_text, ".")
        self.assertEqual(record.filter_text, ".")
        self.assertEqual(record.info_text, ".")
        self.assertEqual(record.genotype_text, "1/1")

    # Фикстура 04: файл без образца не получает выдуманный GT и остаётся sites-only.
    def test_sites_only_is_not_assessed(self) -> None:
        result = inspect_vcf(FIXTURES / "04_missing_gt_v45.vcf", germline="true")
        _assert_not_ready(self, result, "ACCEPTED_WITH_WARNINGS")
        self.assertIn("VCF_SITES_ONLY", _codes(result))
        self.assertNotIn("REC_GT_MISSING", _codes(result))
        record = result.records[0]
        self.assertEqual(record.gt_key_disposition, "sites_only")
        self.assertEqual(record.genotype_state, "NOT_ASSESSED")
        self.assertIsNone(record.genotype_text)
        self.assertIsNone(record.format_text)
        self.assertIsNone(record.sample_text)
        self.assertEqual(record.alleles[0].token, "A")
        self.assertEqual(record.alleles[0].state, "USABLE")

    # Фикстура 06: ALT G и T остаются двумя аллелями, исходная строка не схлопывается.
    def test_multiallelic_alleles_are_independent(self) -> None:
        result = inspect_vcf(FIXTURES / "06_multiallelic_v42.vcf")
        alleles = result.records[0].alleles
        self.assertEqual([(item.alt_index, item.token, item.state) for item in alleles], [
            (1, "G", "USABLE"),
            (2, "T", "USABLE"),
        ])
        self.assertEqual(result.records[0].alt_text, "G,T")
        self.assertNotIn("REC_ALLELE_DECOMPOSED", _codes(result))
        self.assertEqual(result.records[0].genotype_text, "1/2")

    # Фикстуры 07 и 08: фазированный 0|1 и нефазированный 0/1 не подменяются друг другом.
    def test_phase_is_preserved(self) -> None:
        phased = inspect_vcf(FIXTURES / "07_phased_v42.vcf").records[0]
        unphased = inspect_vcf(FIXTURES / "08_unphased_v42.vcf").records[0]
        self.assertEqual(phased.genotype_text, "0|1")
        self.assertEqual(unphased.genotype_text, "0/1")
        self.assertNotIn("PS", phased.format_text or "")

    # Фикстура 09: аллели GAC>G сохраняются как в файле и не выравниваются заново.
    def test_padded_indel_is_not_rewritten(self) -> None:
        record = inspect_vcf(FIXTURES / "09_unnormalized_indel_v42.vcf").records[0]
        self.assertEqual(record.ref_text, "GAC")
        self.assertEqual(record.alleles[0].token, "G")
        self.assertEqual(record.alleles[0].primary_class, "small_indel")

    # Фикстура 10: две одинаковые строки остаются в разборе и помечаются как один источник.
    def test_identical_lines_stay_accepted(self) -> None:
        result = inspect_vcf(FIXTURES / "10_duplicate_records_v42.vcf")
        _assert_not_ready(self, result, "ACCEPTED")
        self.assertEqual(_codes(result).count("REC_IDENTICAL_SOURCE"), 2)
        self.assertNotIn("REC_REPEATED_CALL", _codes(result))
        self.assertNotIn("REC_DUPLICATE", _codes(result))
        self.assertEqual(len(result.records), 2)

    # Фикстуры 11, 12, 14 и 15: SV, CNV, повтор и MNV сохраняются и не сводятся к SNV.
    def test_unsupported_alleles_are_preserved(self) -> None:
        symbolic = inspect_vcf(FIXTURES / "11_symbolic_sv_v42.vcf")
        _assert_not_ready(self, symbolic, "ACCEPTED_WITH_WARNINGS")
        allele = symbolic.records[0].alleles[0]
        self.assertEqual(allele.token, "<DEL>")
        self.assertEqual(allele.state, "UNSUPPORTED")
        self.assertEqual(allele.reasons, ("symbolic", "structural_variant"))
        self.assertIn("REC_UNSUPPORTED", _codes(symbolic))
        self.assertIn("REC_GT_CALLS_UNSUPPORTED", _codes(symbolic))
        self.assertNotIn("VCF_GVCF_UNSUPPORTED", _codes(symbolic))

        cnv = inspect_vcf(FIXTURES / "12_cnv_v44.vcf")
        self.assertEqual(cnv.records[0].alleles[0].token, "<DUP>")
        self.assertEqual(cnv.records[0].alleles[0].state, "UNSUPPORTED")
        self.assertIn("cnv", cnv.records[0].alleles[0].reasons)
        self.assertIn("cnv", cnv.records[0].attributes)

        repeat = inspect_vcf(FIXTURES / "14_repeat_expansion_v42.vcf")
        self.assertEqual(repeat.records[0].alleles[0].token, "<STR12>")
        self.assertIn("repeat_expansion", repeat.records[0].alleles[0].reasons)
        self.assertEqual(repeat.records[0].alleles[0].state, "UNSUPPORTED")

        complex_allele = inspect_vcf(FIXTURES / "15_complex_mnv_v42.vcf")
        self.assertEqual(complex_allele.records[0].ref_text, "AC")
        self.assertEqual(complex_allele.records[0].alleles[0].token, "GT")
        self.assertEqual(complex_allele.records[0].alleles[0].primary_class, "complex")
        self.assertEqual(len(complex_allele.records[0].alleles), 1)

    # Фикстура 13: chrM разбирается как SNV и не переносится на ядерный контиг.
    def test_chr_m_is_not_inferred_as_mitochondrial(self) -> None:
        result = inspect_vcf(FIXTURES / "13_mtdna_v42.vcf", germline="true")
        self.assertNotIn("REC_CONTIG_MITO", _codes(result))
        self.assertEqual(result.records[0].alleles[0].primary_class, "snv")
        self.assertEqual(result.records[0].alleles[0].state, "USABLE")
        self.assertEqual(result.records[0].chrom, "chrM")

    # Отрицательные файлы корпуса отклоняются своим кодом и не помечаются как не-герминальные.
    def test_rejected_fixtures(self) -> None:
        cases = {
            "16_gvcf_non_ref_v42.vcf": "VCF_GVCF_UNSUPPORTED",
            "19_malformed_columns.vcf": "REC_COLUMNS",
            "20_not_a_vcf.bcf": "VCF_BCF_UNSUPPORTED",
            "21_family.ped": "VCF_PEDIGREE_UNSUPPORTED",
        }
        for name, code in cases.items():
            with self.subTest(name=name):
                result = inspect_vcf(FIXTURES / name, germline="true")
                self.assertEqual(result.file_outcome, "REJECTED")
                self.assertIn(code, _codes(result))
                self.assertNotIn("VCF_NOT_GERMLINE", _codes(result))

    # Фикстура 18: нет сборки — файл блокируется, запись и аллель при этом сохраняются.
    def test_missing_build_blocks_without_rejecting(self) -> None:
        result = inspect_vcf(FIXTURES / "18_missing_build_v42.vcf", germline="true")
        _assert_not_ready(self, result, "BLOCKED")
        self.assertIn("VCF_BUILD_MISSING", _codes(result))
        self.assertIsNone(result.declared_build)
        self.assertEqual(result.records[0].alleles[0].state, "USABLE")
        self.assertEqual(result.records[0].ref_text, "A")

    # Фикстура 17: оба образца и исходная строка сохраняются без интерпретации.
    def test_multisample_is_preserved_without_selecting_a_sample(self) -> None:
        result = inspect_vcf(FIXTURES / "17_multisample_v42.vcf")
        self.assertEqual(result.file_outcome, "BLOCKED")
        self.assertTrue(result.preservation_only)
        self.assertEqual(result.sample_count, 2)
        self.assertEqual(result.parsed_records, 0)
        self.assertEqual(result.source_record_count, 1)
        self.assertEqual(len(result.records), 1)
        self.assertEqual(result.records[0].retention, "unparsed")
        self.assertEqual(result.records[0].record_state, "NOT_ASSESSED")
        self.assertEqual(result.records[0].retained_line.split("\t")[-2:], ["0/1", "0/0"])
        self.assertIn("VCF_MULTISAMPLE", _codes(result))

    def test_preservation_only_still_checks_row_column_shape(self) -> None:
        path = _write(
            "##fileformat=VCFv4.2\n"
            "##reference=GRCh38\n"
            "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1\tS2\n"
            "chr1\t100\t.\tA\tG\t.\tPASS\t.\tGT\t0/1\n"
        )
        result = inspect_vcf(path)
        self.assertTrue(result.preservation_only)
        self.assertEqual(result.source_record_count, 1)
        self.assertEqual(result.parsed_records, 0)
        self.assertEqual(result.records[0].retention, "unparsed")
        self.assertEqual(result.records[0].record_state, "INVALID")
        self.assertIn("REC_COLUMNS", _codes(result))

    # Фикстура 19: оборванная строка остаётся неразобранной, REF и ALT не дописываются.
    def test_malformed_line_invents_no_allele(self) -> None:
        result = inspect_vcf(FIXTURES / "19_malformed_columns.vcf")
        self.assertEqual(result.parsed_records, 0)
        self.assertEqual(result.records[0].retention, "unparsed")
        self.assertEqual(result.records[0].alleles, ())
        self.assertIsNone(result.records[0].alt_text)
        self.assertEqual(result.records[0].retained_line, "chr1\t200000\t.\tA")


class EdgeTests(unittest.TestCase):
    def test_missing_gt_is_not_reference(self) -> None:
        path = _write(_sample("chr1\t100\t.\tC\tA\t.\t.\t.\tGT\t.\n"))
        result = inspect_vcf(path)
        record = result.records[0]
        self.assertEqual(record.genotype_text, ".")
        self.assertEqual(record.genotype_state, "MISSING")
        self.assertNotEqual(record.genotype_text, "0/0")
        self.assertIn("REC_GT_MISSING", _codes(result))
        self.assertEqual(record.alleles[0].state, "USABLE")

    def test_duplicated_gt_selects_neither_copy(self) -> None:
        path = _write(_sample("chr1\t100\t.\tC\tA\t.\t.\t.\tGT:GT\t0/1:1/1\n"))
        result = inspect_vcf(path)
        record = result.records[0]
        self.assertEqual(record.gt_key_disposition, "duplicated")
        self.assertEqual(record.genotype_state, "INVALID")
        self.assertIsNone(record.genotype_text)
        self.assertEqual(record.sample_text, "0/1:1/1")
        self.assertIn("REC_FIELD_TYPE", _codes(result))
        self.assertNotIn("REC_GT_MISSING", _codes(result))
        self.assertEqual(record.alleles[0].state, "USABLE")

    def test_empty_required_fields_stay_empty(self) -> None:
        path = _write(_sample("\t\t.\t\tA\t.\t.\t.\tGT\t0/1\n"))
        result = inspect_vcf(path)
        record = result.records[0]
        self.assertEqual(record.chrom, "")
        self.assertEqual(record.pos_text, "")
        self.assertEqual(record.ref_text, "")
        self.assertEqual(record.record_state, "INVALID")
        self.assertEqual(_codes(result).count("REC_FIELD_TYPE"), 3)
        self.assertNotEqual(record.chrom, ".")

    def test_whole_field_alt_dot_has_no_allele(self) -> None:
        path = _write(_sample("chr1\t100\t.\tA\t.\t50\tPASS\t.\tGT\t0/0\n"))
        result = inspect_vcf(path)
        record = result.records[0]
        self.assertEqual(record.alt_text, ".")
        self.assertEqual(record.alleles, ())
        self.assertIn("REC_NO_ALTERNATE", _codes(result))
        self.assertNotIn("REC_ALLELE_INVALID", _codes(result))
        self.assertEqual(record.genotype_text, "0/0")
        _assert_not_ready(self, result, "ACCEPTED_WITH_WARNINGS")

    def test_empty_alt_token_is_invalid_and_not_stored_as_dot(self) -> None:
        path = _write(_sample("chr1\t100\t.\tA\tG,\t50\tPASS\t.\tGT\t0/1\n"))
        result = inspect_vcf(path)
        self.assertEqual(result.records[0].alt_text, "G,")
        stored = [item for item in result.records[0].alleles if item.storable]
        empty = [item for item in result.records[0].alleles if not item.storable]
        self.assertEqual([(item.alt_index, item.token) for item in stored], [(1, "G")])
        self.assertEqual(empty[0].alt_index, 2)
        self.assertEqual(empty[0].token, "")
        self.assertEqual(empty[0].state, "INVALID")
        self.assertIn("REC_ALLELE_INVALID", _codes(result))
        self.assertNotIn("REC_NO_ALTERNATE", _codes(result))

    def test_alt_indexes_follow_the_vcf_order(self) -> None:
        path = _write(_sample("chr1\t100\t.\tC\tA,G\t50\tPASS\t.\tGT\t1/2\n"))
        alleles = inspect_vcf(path).records[0].alleles
        self.assertEqual([(item.alt_index, item.token) for item in alleles], [(1, "A"), (2, "G")])

    # На фикстурах 01 и 18 проверяет, что отсутствие или ложность germline блокирует или отклоняет файл.
    def test_germline_gates(self) -> None:
        path = FIXTURES / "01_grch38_snv_v42.vcf"
        absent = inspect_vcf(path, germline="absent")
        self.assertEqual(absent.file_outcome, "BLOCKED")
        self.assertIn("VCF_GERMLINE_NOT_DECLARED", _codes(absent))
        rejected = inspect_vcf(path, germline="false")
        self.assertEqual(rejected.file_outcome, "REJECTED")
        self.assertIn("VCF_NOT_GERMLINE", _codes(rejected))
        both = inspect_vcf(FIXTURES / "18_missing_build_v42.vcf", germline="absent")
        self.assertEqual(both.file_outcome, "BLOCKED")
        self.assertIn("VCF_GERMLINE_NOT_DECLARED", _codes(both))
        self.assertIn("VCF_BUILD_MISSING", _codes(both))

    def test_supplied_germline_text_other_than_the_two_exact_strings_is_malformed(self) -> None:
        path = _write(_sample("chr1\t100\t.\tA\tG\t.\t.\t.\tGT\t0/1\n"))
        absent = inspect_vcf(path, germline="absent")
        exact_true = inspect_vcf(path, germline="germline=true")
        token_true = inspect_vcf(path, germline="true")
        exact_false = inspect_vcf(path, germline="germline=false")
        self.assertEqual(absent.contract_version, "1.9")
        self.assertEqual(absent.germline, "absent")
        self.assertEqual(absent.structural_outcome, "BLOCKED")
        self.assertIn("VCF_GERMLINE_NOT_DECLARED", _codes(absent))
        self.assertNotIn("VCF_GERMLINE_MALFORMED", _codes(absent))
        self.assertEqual(exact_true.germline, "true")
        self.assertEqual(token_true.germline, "true")
        self.assertEqual(exact_true.structural_outcome, "ACCEPTED")
        self.assertEqual(token_true.structural_outcome, "ACCEPTED")
        self.assertNotIn("VCF_GERMLINE_MALFORMED", _codes(exact_true))
        self.assertEqual(exact_false.germline, "false")
        self.assertEqual(exact_false.structural_outcome, "REJECTED")
        self.assertIn("VCF_NOT_GERMLINE", _codes(exact_false))
        self.assertNotIn("VCF_GERMLINE_MALFORMED", _codes(exact_false))
        for supplied in ("germline=True", "germline=TRUE", "", "germline=", "yes"):
            malformed = inspect_vcf(path, germline=supplied)
            self.assertEqual(malformed.germline, "malformed", supplied)
            self.assertEqual(malformed.structural_outcome, "BLOCKED", supplied)
            self.assertIn("VCF_GERMLINE_MALFORMED", _codes(malformed))
            self.assertNotIn("VCF_GERMLINE_NOT_DECLARED", _codes(malformed))
            self.assertNotIn("VCF_NOT_GERMLINE", _codes(malformed))
            retained = [
                item.value
                for item in malformed.findings
                if item.code == "VCF_GERMLINE_MALFORMED"
            ]
            self.assertEqual(retained, [supplied])
        not_vcf = inspect_vcf(_write("not a vcf\n"), germline="germline=TRUE")
        self.assertEqual(not_vcf.structural_outcome, "REJECTED")
        self.assertEqual(not_vcf.germline, "malformed")
        self.assertNotIn("VCF_GERMLINE_MALFORMED", _codes(not_vcf))

    def test_build_tokens(self) -> None:
        self.assertEqual(resolve_build(["hg19"], False), (None, "VCF_BUILD_NOT_CONFIRMED"))
        self.assertEqual(resolve_build(["GRCh38", "GRCh37"], False), (None, "VCF_BUILD_AMBIGUOUS"))
        self.assertEqual(resolve_build(["GRCh38", "hg38"], False), (None, "VCF_BUILD_AMBIGUOUS"))
        self.assertEqual(resolve_build([], False), (None, "VCF_BUILD_MISSING"))
        self.assertEqual(resolve_build(["GRCh38", "GRCh38"], False)[0], "GRCh38")
        alias = inspect_vcf(_write(_sample("chr1\t100\t.\tA\tG\t.\t.\t.\tGT\t0/1\n", meta="##reference=hg19\n")))
        self.assertEqual(alias.file_outcome, "BLOCKED")
        self.assertIn("VCF_BUILD_NOT_CONFIRMED", _codes(alias))
        self.assertIsNone(alias.declared_build)

    def test_locator_does_not_confirm_or_conflict(self) -> None:
        text = _sample(
            "chr1\t100\t.\tA\tG\t.\t.\t.\tGT\t0/1\n",
            meta="##reference=file:///refs/GRCh38.fa\n##contig=<ID=chr1,assembly=GRCh38>\n",
        )
        result = inspect_vcf(_write(text))
        self.assertEqual(result.declared_build, "GRCh38")
        _assert_not_ready(self, result, "ACCEPTED")

    def test_assembly_line_is_not_a_build(self) -> None:
        text = _sample("chr1\t100\t.\tA\tG\t.\t.\t.\tGT\t0/1\n", meta="##assembly=GRCh38\n")
        result = inspect_vcf(_write(text))
        self.assertEqual(result.file_outcome, "BLOCKED")
        self.assertIn("VCF_BUILD_MISSING", _codes(result))

    def test_bom_and_version_and_formats(self) -> None:
        bom = _write("")
        bom.write_bytes(b"\xef\xbb\xbf##fileformat=VCFv4.2\n")
        self.assertIn("VCF_FILEFORMAT_MISSING", _codes(inspect_vcf(bom)))
        old = inspect_vcf(_write(
            "##fileformat=VCFv4.1\n##reference=GRCh38\n"
            "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n"
            "chr1\t1\t.\tA\tG\t.\tPASS\t.\n"
        ))
        self.assertEqual(old.file_outcome, "BLOCKED")
        self.assertTrue(old.preservation_only)
        self.assertEqual(old.sample_count, 0)
        self.assertEqual(old.parsed_records, 0)
        self.assertEqual(old.records[0].retention, "unparsed")
        self.assertIn("VCF_VERSION_UNSUPPORTED", _codes(old))
        self.assertEqual(inspect_vcf(_write("##fileformat=VCFv4.5\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\nchr1\t1\t.\tA\tG\t.\t.\t.\n")).vcf_version, "4.5")

    def test_indel_length_boundary(self) -> None:
        short = classify_token("A" + "C" * 50, "A", 1)
        long = classify_token("A" + "C" * 51, "A", 1)
        self.assertEqual(short.primary, "small_indel")
        self.assertEqual(long.primary, "long_indel")
        self.assertEqual(classify_token("AC", "GTG", 1).primary, "complex")
        self.assertEqual(classify_token("A", "A", 1).primary, "invalid")
        self.assertEqual(classify_token("A", "*", 1).reasons, ("spanning_deletion",))
        self.assertEqual(classify_token("A", "<*>", 1).primary, "gvcf")
        self.assertEqual(classify_token("A", "<FOO>", 1).reasons, ("symbolic",))

    def test_ref_mismatch_rule_is_not_applied_without_a_reference(self) -> None:
        none = compare_ref(chrom="chr1", pos_text="1", ref="A", alt="G", registry=None, line_number=1)
        self.assertEqual(none.findings, ())
        registry = RegisteredReference(
            "GRCh38",
            {"chr1": RegisteredContig(length=4, sequence="ACGT", mitochondrial=False)},
        )
        match = compare_ref(chrom="chr1", pos_text="1", ref="A", alt="G", registry=registry, line_number=2)
        self.assertFalse(match.mismatched)
        mismatch = compare_ref(chrom="chr1", pos_text="1", ref="T", alt="G", registry=registry, line_number=3)
        self.assertEqual(mismatch.findings[0].code, "REC_REF_MISMATCH")
        self.assertTrue(mismatch_blocks_file(1, 1))
        self.assertFalse(mismatch_blocks_file(0, 0))
        self.assertFalse(mismatch_blocks_file(2, 1))
        overhang = compare_ref(chrom="chr1", pos_text="4", ref="TT", alt="A", registry=registry, line_number=4)
        self.assertEqual(overhang.findings[0].code, "REC_REF_INTERVAL_OUT_OF_RANGE")
        self.assertFalse(any(item.code == "REC_REF_MISMATCH" for item in overhang.findings))
        mito = RegisteredReference(
            "GRCh38",
            {"chrM": RegisteredContig(length=3, sequence="AAA", mitochondrial=True)},
        )
        marked = compare_ref(chrom="chrM", pos_text="1", ref="A", alt="G", registry=mito, line_number=5)
        self.assertEqual(marked.findings[0].code, "REC_CONTIG_MITO")
        gate = reference_gate("GRCh38", None)
        assert gate is not None
        self.assertEqual(gate.code, "VCF_REFERENCE_NOT_CONFIGURED")
        inspected = inspect_vcf(FIXTURES / "01_grch38_snv_v42.vcf")
        self.assertFalse(inspected.reference_checked)
        self.assertNotIn("REC_REF_MISMATCH", _codes(inspected))

    def test_conflict_and_repeated_call(self) -> None:
        conflict = _sample(
            "chr1\t100\t.\tA\tG\t50\tPASS\t.\tGT\t0/1\n"
            "chr1\t100\t.\tA\tT\t50\tPASS\t.\tGT\t0/1\n"
        )
        result = inspect_vcf(_write(conflict))
        self.assertEqual(_codes(result).count("REC_CONFLICT"), 2)
        self.assertEqual(result.records[0].record_state, "UNKNOWN")
        self.assertEqual(result.records[0].alleles[0].state, "NOT_ASSESSED")
        self.assertEqual(result.records[1].alleles[0].token, "T")
        repeated = _sample(
            "chr1\t100\trs1\tA\tG\t50\tPASS\t.\tGT\t0/1\n"
            "chr1\t100\trs2\tA\tG\t10\tPASS\t.\tGT\t0/1\n"
        )
        again = inspect_vcf(_write(repeated))
        self.assertIn("REC_REPEATED_CALL", _codes(again))
        self.assertNotIn("REC_CONFLICT", _codes(again))
        self.assertEqual(again.records[0].alleles[0].state, "USABLE")
        _assert_not_ready(self, again, "ACCEPTED_WITH_WARNINGS")

    def test_mixed_valid_and_invalid_records_do_not_reject_the_file(self) -> None:
        text = _sample(
            "chr1\t100\t.\tA\tG\t.\t.\t.\tGT\t0/1\n"
            "chr1\t200\n"
        ).replace("\tS\n", "\tPatientSecretName\n")
        result = inspect_vcf(_write(text))
        _assert_not_ready(self, result, "ACCEPTED_WITH_WARNINGS")
        self.assertIn("REC_COLUMNS", _codes(result))
        self.assertEqual(result.records[0].record_state, "USABLE")
        self.assertEqual(result.records[1].retention, "unparsed")
        self.assertEqual(result.records[1].record_state, "INVALID")
        messages = " ".join(item.message for item in result.findings)
        self.assertNotIn("PatientSecretName", messages)
        self.assertNotIn("chr1\t100", messages)

    def test_bytes_that_change_between_passes_are_not_a_completed_import(self) -> None:
        path = _write(_sample("chr1\t100\t.\tA\tG\t.\t.\t.\tGT\t0/1\n"))

        def mutate(target: Path) -> None:
            target.write_bytes(target.read_bytes() + b"\nchr1\t200\t.\tA\tT\t.\t.\t.\tGT\t0/1\n")

        result = inspect_vcf(path, identity_hook=mutate)
        self.assertFalse(result.source_identity_matches)
        self.assertIsNone(result.file_outcome)
        self.assertFalse(result.complete)
        self.assertFalse(result.analysis_ready)
        self.assertIn("INGEST_SOURCE_CHANGED", _codes(result))
        self.assertNotIn("0/1", " ".join(item.message for item in result.findings))


class GrammarTests(unittest.TestCase):
    def test_genotype_order_and_breakends(self) -> None:
        cases = [
            ("4.2", "G", "0|1/2", "REC_GT_INVALID", "INVALID"),
            ("4.4", "G,T", "0|1/2", "REC_GT_PLOIDY_UNSUPPORTED", "PRESENT"),
            ("4.4", "G", "/0/1", "REC_GT_PHASE_UNSUPPORTED", "PRESENT"),
            ("4.2", "G", "1", "REC_GT_PLOIDY_UNSUPPORTED", "PRESENT"),
            ("4.2", "G", "0/.", "REC_GT_MISSING", "MISSING"),
            ("4.2", "G", "0/2", "REC_GT_INVALID", "INVALID"),
        ]
        for version, alt, gt, code, state in cases:
            with self.subTest(gt=gt, version=version):
                path = _write(_sample(f"chr1\t100\t.\tA\t{alt}\t.\t.\t.\tGT\t{gt}\n", version=version))
                result = inspect_vcf(path)
                self.assertIn(code, _codes(result))
                self.assertEqual(result.records[0].genotype_state, state)
                self.assertEqual(result.records[0].genotype_text, gt)
                self.assertNotEqual(result.records[0].genotype_text, "0/0")
        not_first = inspect_vcf(_write(_sample("chr1\t100\t.\tA\tG\t.\t.\t.\tDP:GT\t10:0/1\n")))
        self.assertEqual(not_first.records[0].genotype_text, "0/1")
        self.assertIn("REC_FIELD_TYPE", _codes(not_first))
        self.assertFalse(not_first.records[0].mvp_diploid)
        self.assertEqual(classify_token("A", "G.", 1).primary, "breakend")
        self.assertEqual(classify_token("A", "G[chr2:100", 1).primary, "invalid")
        sibling = inspect_vcf(_write(_sample("chr1\t100\t.\tA\tG,<DEL>\t.\t.\t.\tGT\t0/1\n")))
        self.assertEqual(sibling.records[0].alleles[0].state, "USABLE")
        self.assertEqual(sibling.records[0].alleles[1].state, "UNSUPPORTED")
        self.assertNotIn("REC_GT_CALLS_UNSUPPORTED", _codes(sibling))
        called = inspect_vcf(_write(_sample("chr1\t100\t.\tA\tG,<DEL>\t.\t.\t.\tGT\t1/2\n")))
        self.assertIn("REC_GT_CALLS_UNSUPPORTED", _codes(called))
        self.assertEqual(called.records[0].alleles[0].state, "USABLE")

    def test_crlf_and_gzip_text(self) -> None:
        import gzip

        text = _sample("chr1\t100\t.\tA\tG\t.\t.\t.\tGT\t0/1\n").replace("\n", "\r\n")
        plain = inspect_vcf(_write(text))
        _assert_not_ready(self, plain, "ACCEPTED")
        self.assertEqual(plain.records[0].genotype_text, "0/1")
        gz_path = Path(tempfile.gettempdir()) / "tim56-text.vcf.gz"
        with gzip.open(gz_path, "wb") as handle:
            handle.write(_sample("chr1\t100\t.\tA\tC\t.\t.\t.\tGT\t0/1\n").encode("utf-8"))
        gzipped = inspect_vcf(gz_path)
        _assert_not_ready(self, gzipped, "ACCEPTED")
        self.assertEqual(gzipped.records[0].alleles[0].token, "C")
        gz_path.unlink(missing_ok=True)


class StreamingTests(unittest.TestCase):
    # Фикстура 90: 2000 записей читаются потоком, файл целиком в память не запрашивается.
    def test_reader_never_asks_for_the_whole_file(self) -> None:
        package = ROOT / "src" / "wes_wgs_ingest"
        for path in package.glob("*.py"):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("readlines(", text, path.name)
            self.assertNotIn(".read()", text, path.name)
            self.assertNotIn("list(file", text, path.name)
        result = inspect_vcf(FIXTURES / "90_streaming_grch38_v42.vcf", retain_records=False)
        self.assertEqual(result.parsed_records, 2000)
        self.assertEqual(result.records, ())
        self.assertEqual(result.reader_notes["unbounded_reads"], 0)
        self.assertLessEqual(result.reader_notes["max_request"], 65536)
        _assert_not_ready(self, result, "ACCEPTED")

    def test_generated_stream_stays_bounded(self) -> None:
        path = Path(tempfile.gettempdir()) / "tim56-stream.vcf"
        count = 40000
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write("##fileformat=VCFv4.2\n##reference=GRCh38\n")
            handle.write('##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">\n')
            handle.write("#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS\n")
            for index in range(count):
                handle.write(f"chr1\t{1000000 + index}\t.\tA\tG\t.\t.\t.\tGT\t0/1\n")
        size = path.stat().st_size
        self.assertGreater(size, 1_000_000)
        result = inspect_vcf(path, retain_records=False)
        self.assertEqual(result.parsed_records, count)
        self.assertEqual(result.records, ())
        _assert_not_ready(self, result, "ACCEPTED")
        self.assertLess(result.max_buffer, 256 * 1024)
        self.assertLess(result.max_buffer, size)
        self.assertEqual(result.reader_notes["unbounded_reads"], 0)
        path.unlink(missing_ok=True)


class UrlGuardTests(unittest.TestCase):
    def test_ingestion_refuses_the_wrong_database(self) -> None:
        with self.assertRaises(IngestError) as postgres:
            ingest_vcf("unused.vcf", germline="true", database_url="postgresql://db.example/postgres")
        self.assertEqual(postgres.exception.code, "INGEST_DATABASE_URL")
        with self.assertRaises(IngestError) as sqlite:
            ingest_vcf("unused.vcf", germline="true", database_url="sqlite:///gateway.db")
        self.assertEqual(sqlite.exception.code, "INGEST_DATABASE_URL")
        with self.assertRaises(IngestError) as empty:
            ingest_vcf("unused.vcf", germline="true", database_url="")
        self.assertEqual(empty.exception.code, "INGEST_DATABASE_URL")


class PersistTests(unittest.TestCase):
    def test_round_trip_on_disposable_database(self) -> None:
        try:
            from tests.postgres_isolation import TestDatabaseNotConfigured, test_database_url
            from tests.test_wes_wgs_schema import _recreate_database, _replace_database
        except Exception as exc:  # pragma: no cover - import guard
            self.skipTest(str(exc))
        try:
            source = test_database_url()
        except TestDatabaseNotConfigured as exc:
            self.skipTest(str(exc))
        name = "genomiq_wes_wgs_ingest"
        _recreate_database(source, name)
        url = _replace_database(source, name)
        from dbconfig import database_identity
        from wes_wgs_schema.migrate import head_version, status
        import psycopg

        identity = database_identity(url)
        self.assertNotEqual(identity[1], "5432")
        self.assertEqual(identity[2], name)
        self.assertNotEqual(identity[2], "postgres")

        path = FIXTURES / "06_multiallelic_v42.vcf"
        first = ingest_vcf(path, germline="true", database_url=url)
        _assert_not_ready(self, first, "ACCEPTED")
        self.assertFalse(first.reused_artifact)
        self.assertIsNotNone(first.source_extraction_id)
        self.assertIsNotNone(first.parser_execution_id)

        def interpretations(conn, result):
            return conn.execute(
                """
                SELECT allele.alt_index, allele.alt_token, i.allele_state, record.alt_text
                FROM wes_wgs.parser_allele_interpretation AS i
                JOIN wes_wgs.source_allele AS allele
                  ON allele.source_allele_id = i.source_allele_id
                JOIN wes_wgs.source_record AS record
                  ON record.source_record_id = allele.source_record_id
                WHERE i.parser_execution_id = %s
                ORDER BY allele.alt_index
                """,
                (result.parser_execution_id,),
            ).fetchall()

        with psycopg.connect(url) as conn:
            self.assertEqual(status(conn)["current"], head_version())
            pointers = conn.execute(
                """
                SELECT germline_assertion, contract_version, selected_source_extraction_id::text,
                       latest_parser_execution_id::text, current_evaluation_id, file_outcome
                FROM wes_wgs.analysis WHERE analysis_id = %s
                """,
                (first.analysis_id,),
            ).fetchone()
            self.assertEqual(pointers, (
                "true", "1.9", first.source_extraction_id, first.parser_execution_id, None, None,
            ))
            self.assertEqual(
                interpretations(conn, first), [(1, "G", "USABLE", "G,T"), (2, "T", "USABLE", "G,T")]
            )
            state = conn.execute(
                """
                SELECT i.record_state, i.genotype_text, e.execution_status
                FROM wes_wgs.parser_record_interpretation AS i
                JOIN wes_wgs.parser_execution AS e USING (parser_execution_id)
                WHERE i.parser_execution_id = %s
                """,
                (first.parser_execution_id,),
            ).fetchone()
            self.assertEqual(state, ("USABLE", "1/2", "completed"))
            column_names = conn.execute(
                """
                SELECT column_name FROM information_schema.columns
                WHERE table_schema = 'wes_wgs'
                  AND table_name IN ('source_artifact', 'source_record', 'source_allele')
                  AND column_name IN ('payload', 'record_state', 'allele_state', 'genotype_text')
                """
            ).fetchall()
            self.assertEqual(column_names, [])
            with self.assertRaises(psycopg.Error):
                with conn.transaction():
                    conn.execute(
                        "UPDATE wes_wgs.source_artifact SET byte_size = byte_size WHERE source_artifact_id = %s",
                        (first.source_artifact_id,),
                    )

        again = ingest_vcf(path, germline="true", database_url=url)
        rejected = ingest_vcf(path, germline="false", database_url=url)
        self.assertTrue(again.reused_artifact)
        self.assertTrue(rejected.reused_artifact)
        self.assertEqual(again.file_outcome, "BLOCKED")
        self.assertEqual(rejected.file_outcome, "REJECTED")
        self.assertEqual(
            {first.source_artifact_id, again.source_artifact_id, rejected.source_artifact_id},
            {first.source_artifact_id},
        )
        self.assertEqual(
            {first.source_extraction_id, again.source_extraction_id, rejected.source_extraction_id},
            {first.source_extraction_id},
        )
        self.assertEqual(len({first.analysis_id, again.analysis_id, rejected.analysis_id}), 3)
        self.assertEqual(len({first.parser_execution_id, again.parser_execution_id, rejected.parser_execution_id}), 3)
        with psycopg.connect(url) as conn:
            self.assertEqual(
                interpretations(conn, first), [(1, "G", "USABLE", "G,T"), (2, "T", "USABLE", "G,T")]
            )
            self.assertEqual(conn.execute(
                "SELECT count(*) FROM wes_wgs.source_record WHERE source_artifact_id = %s",
                (first.source_artifact_id,),
            ).fetchone()[0], 1)
            self.assertEqual(conn.execute(
                "SELECT count(*) FROM wes_wgs.analysis_source WHERE source_artifact_id = %s",
                (first.source_artifact_id,),
            ).fetchone()[0], 3)
            self.assertEqual(conn.execute(
                "SELECT germline_assertion FROM wes_wgs.analysis WHERE analysis_id = %s",
                (rejected.analysis_id,),
            ).fetchone()[0], "false")

        partial = _write(_sample(
            "chr1\t100\t.\tA\tG\t.\t.\t.\tGT\t0/1\n"
            "chr1\t200\t.\tA\tC\t.\t.\t.\tGT\t0/1\n"
        ))
        self.addCleanup(partial.unlink, missing_ok=True)

        def fail(_count: int) -> None:
            raise RuntimeError("batch failed")

        with self.assertRaises(IngestError) as interrupted:
            ingest_vcf(partial, germline="true", database_url=url, batch_size=1,
                       cleanup_on_interrupt=False, on_batch=fail)
        self.assertEqual(interrupted.exception.code, "INGEST_INTERRUPTED")
        self.assertNotIn("0/1", interrupted.exception.message)
        with psycopg.connect(url) as conn:
            failed_id, artifact_id = conn.execute(
                """
                SELECT source_extraction_id::text, source_artifact_id::text
                FROM wes_wgs.source_extraction WHERE extraction_status = 'failed'
                """
            ).fetchone()
            self.assertEqual(conn.execute(
                "SELECT count(*) FROM wes_wgs.source_record WHERE source_extraction_id = %s",
                (failed_id,),
            ).fetchone()[0], 1)
            self.assertEqual(conn.execute(
                "SELECT count(*) FROM wes_wgs.parser_execution WHERE source_extraction_id = %s",
                (failed_id,),
            ).fetchone()[0], 0)
            self.assertEqual(conn.execute(
                "SELECT count(*) FROM wes_wgs.analysis_source WHERE source_artifact_id = %s",
                (artifact_id,),
            ).fetchone()[0], 0)

        recovered = ingest_vcf(partial, germline="true", database_url=url, batch_size=1)
        _assert_not_ready(self, recovered, "ACCEPTED")
        self.assertTrue(recovered.reused_artifact)
        self.assertEqual(recovered.source_artifact_id, artifact_id)
        self.assertNotEqual(recovered.source_extraction_id, failed_id)
        with psycopg.connect(url) as conn:
            self.assertEqual(conn.execute(
                "SELECT extraction_status FROM wes_wgs.source_extraction WHERE source_extraction_id = %s",
                (failed_id,),
            ).fetchone()[0], "failed")
            self.assertEqual(conn.execute(
                "SELECT count(*) FROM wes_wgs.parser_record_interpretation WHERE parser_execution_id = %s",
                (recovered.parser_execution_id,),
            ).fetchone()[0], 2)
            self.assertEqual(conn.execute(
                "SELECT count(*) FROM wes_wgs.parser_allele_interpretation WHERE parser_execution_id = %s AND allele_state = 'USABLE'",
                (recovered.parser_execution_id,),
            ).fetchone()[0], 2)

        cleaned = _write(_sample("chr1\t300\t.\tA\tN\t.\t.\t.\tGT\t0/1\n"))
        self.addCleanup(cleaned.unlink, missing_ok=True)
        with psycopg.connect(url) as conn:
            before = conn.execute("SELECT count(*) FROM wes_wgs.source_artifact").fetchone()[0]
        with self.assertRaises(IngestError) as removed:
            ingest_vcf(cleaned, germline="true", database_url=url, batch_size=1, on_batch=fail)
        self.assertEqual(removed.exception.code, "INGEST_INTERRUPTED")
        with psycopg.connect(url) as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM wes_wgs.source_artifact").fetchone()[0], before)
        restored = ingest_vcf(cleaned, germline="true", database_url=url)
        _assert_not_ready(self, restored, "ACCEPTED")
        self.assertFalse(restored.reused_artifact)

        def mutate(target: Path) -> None:
            target.write_bytes(target.read_bytes() + b"\n")

        changed = _write(_sample("chr1\t400\t.\tA\tG\t.\t.\t.\tGT\t0/1\n"))
        self.addCleanup(changed.unlink, missing_ok=True)
        with psycopg.connect(url) as conn:
            before = conn.execute("SELECT count(*) FROM wes_wgs.source_artifact").fetchone()[0]
        with self.assertRaises(IngestError) as moved:
            ingest_vcf(changed, germline="true", database_url=url, identity_hook=mutate)
        self.assertEqual(moved.exception.code, "INGEST_SOURCE_CHANGED")
        self.assertNotIn("Patient", moved.exception.message)
        with psycopg.connect(url) as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM wes_wgs.source_artifact").fetchone()[0], before)
            # Structural ingestion never adopts an evaluation or produces a
            # normalized variant, observation, or clinical outcome.
            self.assertEqual(conn.execute(
                "SELECT count(*) FROM wes_wgs.analysis WHERE file_outcome IS NOT NULL OR current_evaluation_id IS NOT NULL"
            ).fetchone()[0], 0)
            for table in (
                "normalized_variant", "normalization_link", "observation",
                "analysis_acceptance_evaluation", "adoption_request",
            ):
                self.assertEqual(conn.execute(f"SELECT count(*) FROM wes_wgs.{table}").fetchone()[0], 0)

        # Early rejection has durable provenance but never a fabricated
        # extraction or parser execution. Header-only VCF has a sealed empty
        # extraction and a completed parser execution.
        invalid = _write("this is not a VCF\n")
        self.addCleanup(invalid.unlink, missing_ok=True)
        with self.assertRaises(IngestError) as unsupported:
            ingest_vcf(invalid, germline="true", database_url=url)
        self.assertEqual(unsupported.exception.code, "INGEST_UNSUPPORTED_REJECTION")
        wrong_type = invalid.with_suffix(".bam")
        wrong_type.write_bytes(invalid.read_bytes())
        self.addCleanup(wrong_type.unlink, missing_ok=True)
        invalid_result = ingest_vcf(wrong_type, germline="true", database_url=url)
        self.assertEqual(invalid_result.file_outcome, "REJECTED")
        self.assertIsNotNone(invalid_result.file_level_rejection_id)
        self.assertIsNone(invalid_result.source_extraction_id)
        self.assertIsNone(invalid_result.parser_execution_id)
        empty = _write(_sample(""))
        self.addCleanup(empty.unlink, missing_ok=True)
        empty_result = ingest_vcf(empty, germline="true", database_url=url)
        self.assertEqual(empty_result.file_outcome, "REJECTED")
        self.assertIsNotNone(empty_result.source_extraction_id)
        self.assertIsNotNone(empty_result.parser_execution_id)

        # Preservation-only imports keep the original header and complete data
        # lines, but never choose a sample or create allele interpretations.
        multisample = _write(
            "##fileformat=VCFv4.2\n"
            "##reference=GRCh38\n"
            '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">\n'
            "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS1\tS2\n"
            "chr1\t500\t.\tA\tG\t.\tPASS\t.\tGT\t0/1\t0/0\n"
        )
        self.addCleanup(multisample.unlink, missing_ok=True)
        preserved = ingest_vcf(multisample, germline="true", database_url=url)
        self.assertEqual(preserved.file_outcome, "BLOCKED")
        self.assertTrue(preserved.preservation_only)
        self.assertEqual(preserved.sample_count, 2)
        self.assertEqual(preserved.parsed_records, 0)
        self.assertEqual(preserved.source_record_count, 1)
        with psycopg.connect(url) as conn:
            headers = conn.execute(
                "SELECT line_number, line_text FROM wes_wgs.source_header_line "
                "WHERE source_extraction_id = %s ORDER BY line_number",
                (preserved.source_extraction_id,),
            ).fetchall()
            self.assertEqual(headers[-1][1].split("\t")[-2:], ["S1", "S2"])
            raw_rows = conn.execute(
                "SELECT retention, retained_line, record_state FROM wes_wgs.source_record "
                "WHERE source_extraction_id = %s ORDER BY line_number",
                (preserved.source_extraction_id,),
            ).fetchall()
            self.assertEqual(raw_rows, [(
                "unparsed", "chr1\t500\t.\tA\tG\t.\tPASS\t.\tGT\t0/1\t0/0",
                "NOT_ASSESSED",
            )])
            execution_shape = conn.execute(
                "SELECT header_shape, build_result FROM wes_wgs.parser_execution "
                "WHERE parser_execution_id = %s",
                (preserved.parser_execution_id,),
            ).fetchone()
            self.assertEqual(execution_shape, ("unassessed", "confirmed"))
            disposition = conn.execute(
                "SELECT structural_disposition, record_state FROM wes_wgs.parser_record_interpretation "
                "WHERE parser_execution_id = %s",
                (preserved.parser_execution_id,),
            ).fetchone()
            self.assertEqual(disposition, ("unparsed", "NOT_ASSESSED"))

        malformed_multi = _write(
            "##fileformat=VCFv4.2\\n"
            "##reference=GRCh38\\n"
            '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">\\n'
            "#CHROM\\tPOS\\tID\\tREF\\tALT\\tQUAL\\tFILTER\\tINFO\\tFORMAT\\tS1\\tS2\\n"
            "chr1\\t510\\t.\\tA\\tG\\t.\\tPASS\\t.\\tGT\\t0/1\\n"
        )
        self.addCleanup(malformed_multi.unlink, missing_ok=True)
        malformed_result = ingest_vcf(malformed_multi, germline="true", database_url=url)
        self.assertEqual(malformed_result.file_outcome, "REJECTED")
        self.assertTrue(malformed_result.preservation_only)
        self.assertEqual(malformed_result.source_record_count, 1)
        with psycopg.connect(url) as conn:
            raw_state = conn.execute(
                "SELECT retention, record_state FROM wes_wgs.source_record "
                "WHERE source_extraction_id = %s",
                (malformed_result.source_extraction_id,),
            ).fetchone()
            self.assertEqual(raw_state, ("unparsed", "INVALID"))
            interpreted_state = conn.execute(
                "SELECT structural_disposition, record_state FROM wes_wgs.parser_record_interpretation "
                "WHERE parser_execution_id = %s",
                (malformed_result.parser_execution_id,),
            ).fetchone()
            self.assertEqual(interpreted_state, ("unparsed", "INVALID"))

        legacy = _write(
            "##fileformat=VCFv4.1\n##reference=GRCh38\n"
            "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n"
            "chr1\t600\t.\tC\tT\t.\tPASS\t.\n"
        )
        self.addCleanup(legacy.unlink, missing_ok=True)
        legacy_result = ingest_vcf(legacy, germline="true", database_url=url)
        self.assertEqual(legacy_result.file_outcome, "BLOCKED")
        self.assertTrue(legacy_result.preservation_only)
        self.assertEqual(legacy_result.source_record_count, 1)
        with psycopg.connect(url) as conn:
            artifact_version = conn.execute(
                "SELECT vcf_version FROM wes_wgs.source_artifact WHERE source_artifact_id = %s",
                (legacy_result.source_artifact_id,),
            ).fetchone()
            self.assertEqual(artifact_version, ("4.1",))
            legacy_row = conn.execute(
                "SELECT retention, retained_line FROM wes_wgs.source_record "
                "WHERE source_extraction_id = %s",
                (legacy_result.source_extraction_id,),
            ).fetchone()
            self.assertEqual(legacy_row, ("unparsed", "chr1\t600\t.\tC\tT\t.\tPASS\t."))
        with psycopg.connect(url) as conn:
            for result, code in (
                (invalid_result, "VCF_NOT_VCF"), (empty_result, "VCF_NO_DATA_RECORDS"),
            ):
                self.assertEqual(conn.execute(
                    "SELECT rejection_code FROM wes_wgs.file_level_rejection WHERE file_level_rejection_id = %s",
                    (result.file_level_rejection_id,),
                ).fetchone(), (code,))


if __name__ == "__main__":
    unittest.main()
