from __future__ import annotations

import unittest
from dataclasses import FrozenInstanceError
from uuid import uuid4

from variant_model import (
    Diagnostic,
    DiagnosticScope,
    DiagnosticSeverity,
    GenotypeCall,
    HeaderFieldDefinition,
    HeaderFieldKind,
    ModelValidationError,
    NumberKind,
    NumberSpec,
    RecordStatus,
    SampleCall,
    SourceArtifact,
    SourceVariantRecord,
    ValueState,
    VCFFieldValue,
    VCFHeader,
)


def header(*, samples: tuple[str, ...] = ("S1",), definitions=()) -> VCFHeader:
    columns = (
        "#CHROM", "POS", "ID", "REF", "ALT", "QUAL", "FILTER", "INFO",
        *(("FORMAT", *samples) if samples else ()),
    )
    return VCFHeader(
        fileformat="VCFv4.5",
        raw_lines=(b"##fileformat=VCFv4.5\n", ("\t".join(columns) + "\n").encode()),
        columns=columns,
        sample_ids=samples,
        definitions=tuple(definitions),
    )


class NumberSpecTests(unittest.TestCase):
    def test_fixed_and_symbolic_cardinalities(self):
        self.assertEqual(NumberSpec.from_token("2").expected_count(alt_count=3), 2)
        self.assertEqual(NumberSpec.from_token("A").expected_count(alt_count=3), 3)
        self.assertEqual(NumberSpec.from_token("R").expected_count(alt_count=3), 4)
        self.assertIsNone(NumberSpec.from_token(".").expected_count(alt_count=3))

    def test_genotype_cardinality_depends_on_ploidy(self):
        number_g = NumberSpec.from_token("G")
        self.assertEqual(number_g.kind, NumberKind.G)
        self.assertEqual(number_g.expected_count(alt_count=2, ploidy=2), 6)
        self.assertEqual(number_g.expected_count(alt_count=2, ploidy=1), 3)
        self.assertIsNone(number_g.expected_count(alt_count=2))

    def test_unknown_number_token_is_retained(self):
        spec = NumberSpec.from_token("future")
        self.assertEqual(spec.kind, NumberKind.UNKNOWN)
        self.assertEqual(spec.raw, "future")

    def test_direct_number_spec_construction_cannot_disagree_with_raw_token(self):
        with self.assertRaisesRegex(ModelValidationError, "number_symbolic_token_mismatch"):
            NumberSpec("A", NumberKind.R)
        with self.assertRaisesRegex(ModelValidationError, "number_unknown_token_is_recognized"):
            NumberSpec("G", NumberKind.UNKNOWN)


    def test_vcf_45_number_extensions_are_recognized_but_uninterpreted(self):
        for token in ("LA", "LR", "LG", "P", "M"):
            with self.subTest(token=token):
                spec = NumberSpec.from_token(token)
                self.assertEqual(spec.kind, NumberKind(token))
                self.assertEqual(spec.raw, token)
                self.assertIsNone(spec.expected_count(alt_count=2, ploidy=2))

    def test_vcf_45_base_modification_value_can_be_preserved_uninterpreted(self):
        value = VCFFieldValue(
            "MOD_C", "raw-modification-token", ValueState.UNSUPPORTED,
        )
        self.assertEqual(value.raw_value, "raw-modification-token")
        self.assertIsNone(value.typed_value)
        self.assertEqual(value.state, ValueState.UNSUPPORTED)

    def test_number_g_cardinality_uses_combinatorial_ploidy(self):
        spec = NumberSpec.from_token("G")
        self.assertEqual(spec.expected_count(alt_count=2, ploidy=3), 10)
        self.assertEqual(spec.expected_count(alt_count=4, ploidy=1), 5)

    def test_variable_cardinality_is_not_guessed(self):
        spec = NumberSpec.from_token(".")
        self.assertEqual(spec.kind, NumberKind.VARIABLE)
        self.assertIsNone(spec.expected_count(alt_count=4, ploidy=2))

    def test_number_g_requires_known_positive_ploidy(self):
        spec = NumberSpec.from_token("G")
        with self.assertRaisesRegex(ModelValidationError, "ploidy_must_be_integer_gte_1"):
            spec.expected_count(alt_count=2, ploidy=0)


class VCFFieldValueInvariantTests(unittest.TestCase):
    def test_observed_count_must_match_typed_tuple_length(self):
        with self.assertRaisesRegex(
            ModelValidationError, "observed_count_must_match_typed_tuple_length"
        ):
            VCFFieldValue(
                "AD", "10,5,2", ValueState.PRESENT, (10, 5, 2), observed_count=2,
            )

    def test_observed_count_can_be_omitted_for_typed_tuple(self):
        value = VCFFieldValue("AD", "10,5,2", ValueState.PRESENT, (10, 5, 2))
        self.assertEqual(value.typed_value, (10, 5, 2))


class DiagnosticInvariantTests(unittest.TestCase):
    def test_optional_diagnostic_text_fields_must_be_strings(self):
        with self.assertRaisesRegex(ModelValidationError, "diagnostic_sample_id_required"):
            Diagnostic(
                "BAD_SAMPLE", DiagnosticSeverity.ERROR, DiagnosticScope.SAMPLE,
                "Invalid sample", sample_id="",
            )
        with self.assertRaisesRegex(ModelValidationError, "diagnostic_raw_value_must_be_string"):
            Diagnostic(
                "BAD_RAW", DiagnosticSeverity.ERROR, DiagnosticScope.FIELD,
                "Invalid raw value", raw_value=7,
            )
        with self.assertRaisesRegex(ModelValidationError, "diagnostic_processing_impact_must_be_string"):
            Diagnostic(
                "BAD_IMPACT", DiagnosticSeverity.ERROR, DiagnosticScope.FIELD,
                "Invalid impact", processing_impact=7,
            )


class HeaderFieldDefinitionTests(unittest.TestCase):
    def test_header_definition_rejects_invalid_nested_and_optional_types(self):
        with self.assertRaisesRegex(ModelValidationError, "header_number_must_be_number_spec"):
            HeaderFieldDefinition(HeaderFieldKind.INFO, "AF", b"INFO_AF", number="A")
        with self.assertRaisesRegex(ModelValidationError, "header_type_token_must_be_string"):
            HeaderFieldDefinition(HeaderFieldKind.INFO, "AF", b"INFO_AF", type_token=1)
        with self.assertRaisesRegex(ModelValidationError, "header_description_must_be_string"):
            HeaderFieldDefinition(HeaderFieldKind.INFO, "AF", b"INFO_AF", description=1)


class GenotypeCallTests(unittest.TestCase):
    def test_diploid_unphased_call(self):
        call = GenotypeCall("S1", "0/2", (0, 2), ("/",))
        self.assertEqual(call.ploidy, 2)
        self.assertIs(call.phased, False)

    def test_phased_call_preserves_original_separator(self):
        call = GenotypeCall("S1", "1|2", (1, 2), ("|",), phase_set="17")
        self.assertIs(call.phased, True)
        self.assertEqual(call.phase_set, "17")

    def test_partial_missing_call_is_not_reference(self):
        call = GenotypeCall("S1", "./1", (None, 1), ("/",))
        self.assertEqual(call.allele_indices, (None, 1))
        self.assertEqual(call.raw_gt, "./1")

    def test_haploid_missing_call(self):
        call = GenotypeCall("S1", ".", (None,), ())
        self.assertEqual(call.ploidy, 1)

    def test_mixed_phase_separators_are_preserved(self):
        call = GenotypeCall("S1", "0|1/2", (0, 1, 2), ("|", "/"))
        self.assertIsNone(call.phased)
        self.assertEqual(call.separators, ("|", "/"))

    def test_raw_and_typed_gt_must_agree(self):
        with self.assertRaisesRegex(ModelValidationError, "gt_raw_and_parsed_values_disagree"):
            GenotypeCall("S1", "0/1", (0, 2), ("/",))

    def test_gt_index_out_of_original_alt_range_is_diagnostic(self):
        call = GenotypeCall("S1", "0/3", (0, 3), ("/",))
        findings = call.validate_alt_count(2)
        self.assertEqual(findings[0].code, "GT_ALLELE_INDEX_OUT_OF_RANGE")
        self.assertEqual(findings[0].scope, DiagnosticScope.SAMPLE)
        self.assertEqual(findings[0].severity, DiagnosticSeverity.ERROR)


class SampleCallInvariantTests(unittest.TestCase):
    def test_present_gt_field_must_match_genotype_projection(self):
        with self.assertRaisesRegex(
            ModelValidationError, "sample_gt_raw_value_must_match_genotype"
        ):
            SampleCall(
                "S1",
                "0/1:12",
                format_values=(
                    VCFFieldValue("GT", "0/1", ValueState.PRESENT, "0/1"),
                    VCFFieldValue("DP", "12", ValueState.PRESENT, 12),
                ),
                genotype=GenotypeCall("S1", "1/1", (1, 1), ("/",)),
            )

    def test_matching_gt_field_and_genotype_projection_are_accepted(self):
        sample = SampleCall(
            "S1",
            "0/1:12",
            format_values=(
                VCFFieldValue("GT", "0/1", ValueState.PRESENT, "0/1"),
                VCFFieldValue("DP", "12", ValueState.PRESENT, 12),
            ),
            genotype=GenotypeCall("S1", "0/1", (0, 1), ("/",)),
        )
        self.assertEqual(sample.genotype.raw_gt, "0/1")


class VariantAlleleInvariantTests(unittest.TestCase):
    def test_optional_allele_class_must_be_text_when_present(self):
        with self.assertRaisesRegex(ModelValidationError, "allele_class_must_be_string_or_none"):
            from variant_model import VariantAllele
            VariantAllele(uuid4(), 1, "C", allele_class=7)


class SourceVariantRecordTests(unittest.TestCase):
    def make_record(self, *, samples=("S1",), alt_raw="C,G", alts=("C", "G"), gt="1/2",
                    gt_indices=(1, 2), raw_fields=None, status=RecordStatus.VALID, pos1=101):
        artifact_id = uuid4()
        record_id = uuid4()
        if raw_fields is None:
            raw_fields = ("1", "101", ".", "A", alt_raw, ".", "PASS", ".", "GT", gt)
        sample_calls = tuple(
            SampleCall(sample, gt, genotype=GenotypeCall(sample, gt, gt_indices, ("/",)))
            for sample in samples
        )
        return SourceVariantRecord(
            record_id=record_id,
            artifact_id=artifact_id,
            record_index=1,
            line_number=3,
            raw_line=("\t".join(raw_fields) + "\n").encode(),
            raw_fields=tuple(raw_fields),
            chrom="1",
            pos1=pos1,
            ref="A",
            alt_raw=alt_raw,
            alt_tokens=alts,
            sample_calls=sample_calls,
            status=status,
        )

    def test_source_pos1_is_one_based_and_rejects_zero(self):
        record = self.make_record(pos1=1)
        self.assertEqual(record.pos1, 1)
        with self.assertRaisesRegex(ModelValidationError, "pos1_must_be_integer_gte_1"):
            self.make_record(pos1=0)

    def test_multiallelic_projection_retains_original_one_based_indexes(self):
        record = self.make_record()
        alleles = record.allele_projections()
        self.assertEqual([(a.alt_index, a.alt) for a in alleles], [(1, "C"), (2, "G")])
        self.assertTrue(all(a.record_id == record.record_id for a in alleles))

    def test_gt_indexes_still_refer_to_original_alt_order(self):
        record = self.make_record()
        self.assertEqual(record.sample_calls[0].genotype.allele_indices, (1, 2))
        self.assertEqual([a.alt for a in record.allele_projections()], ["C", "G"])

    def test_out_of_range_gt_is_not_silently_repaired(self):
        record = self.make_record(gt="0/3", gt_indices=(0, 3))
        findings = record.sample_calls[0].genotype.validate_alt_count(len(record.alt_tokens))
        self.assertEqual(findings[0].code, "GT_ALLELE_INDEX_OUT_OF_RANGE")

    def test_header_sample_mismatch_is_diagnostic(self):
        record = self.make_record(samples=("S2",))
        findings = record.validate_against_header(header(samples=("S1",)))
        self.assertIn("HEADER_RECORD_SAMPLE_MISMATCH", {item.code for item in findings})

    def test_column_count_mismatch_is_diagnostic(self):
        record = self.make_record(raw_fields=("1", "101", ".", "A", "C,G", ".", "PASS", "."))
        findings = record.validate_against_header(header(samples=("S1",)))
        self.assertIn("HEADER_RECORD_COLUMN_COUNT_MISMATCH", {item.code for item in findings})

    def test_undeclared_info_and_format_fields_are_visible(self):
        info = VCFFieldValue("NEW_INFO", "x", ValueState.UNSUPPORTED)
        record = self.make_record()
        record = SourceVariantRecord(
            record_id=record.record_id,
            artifact_id=record.artifact_id,
            record_index=record.record_index,
            line_number=record.line_number,
            raw_line=record.raw_line,
            raw_fields=record.raw_fields,
            chrom=record.chrom,
            pos1=record.pos1,
            ref=record.ref,
            alt_raw=record.alt_raw,
            alt_tokens=record.alt_tokens,
            info_values=(info,),
            format_keys=("UNKNOWN_GT",),
            sample_calls=record.sample_calls,
        )
        findings = record.validate_against_header(header())
        codes = {item.code for item in findings}
        self.assertIn("INFO_FIELD_UNDECLARED", codes)
        self.assertIn("FORMAT_FIELD_UNDECLARED", codes)

    def test_reference_block_has_no_allele_projection(self):
        record = self.make_record(alt_raw=".", alts=())
        self.assertEqual(record.allele_projections(), ())

    def test_source_record_is_immutable(self):
        record = self.make_record()
        with self.assertRaises(FrozenInstanceError):
            record.pos1 = 102


    def test_partial_record_does_not_force_all_alt_projections_to_same_status(self):
        record = self.make_record(status=RecordStatus.PARTIAL)
        alleles = record.allele_projections((RecordStatus.VALID, RecordStatus.UNSUPPORTED))
        self.assertEqual([item.state for item in alleles],
                         [RecordStatus.VALID, RecordStatus.UNSUPPORTED])

    def test_alt_projection_states_must_match_alt_count(self):
        record = self.make_record()
        with self.assertRaisesRegex(ModelValidationError, "allele_projection_state_count_mismatch"):
            record.allele_projections((RecordStatus.VALID,))

    def test_alt_tokens_must_preserve_original_order_and_spelling(self):
        with self.assertRaisesRegex(ModelValidationError, "alt_tokens_must_match_original_alt_field"):
            self.make_record(alt_raw="C,G", alts=("G", "C"))

    def test_alt_raw_must_be_text_when_present(self):
        with self.assertRaisesRegex(ModelValidationError, "raw_alt_must_be_string_or_none"):
            SourceVariantRecord(
                record_id=uuid4(), artifact_id=uuid4(), record_index=1, line_number=3,
                raw_line=b"1\\t101\\t.\\tA\\tC\\t.\\tPASS\\t.\\n",
                raw_fields=("1", "101", ".", "A", "C", ".", "PASS", "."),
                alt_raw=7,
            )

    def test_info_number_a_cardinality_is_checked(self):
        definition = HeaderFieldDefinition(
            HeaderFieldKind.INFO, "AF", b'##INFO=<ID=AF,Number=A,Type=Float,Description="freq">',
            NumberSpec.from_token("A"), "Float",
        )
        value = VCFFieldValue("AF", "0.1,0.2", ValueState.PRESENT, (0.1, 0.2), 2)
        record = self.make_record()
        record = SourceVariantRecord(
            record_id=record.record_id, artifact_id=record.artifact_id,
            record_index=record.record_index, line_number=record.line_number,
            raw_line=record.raw_line, raw_fields=record.raw_fields,
            chrom=record.chrom, pos1=record.pos1, ref=record.ref,
            alt_raw=record.alt_raw, alt_tokens=record.alt_tokens,
            info_values=(value,), sample_calls=record.sample_calls,
        )
        findings = record.validate_against_header(header(definitions=(definition,)))
        self.assertNotIn("INFO_CARDINALITY_MISMATCH", {item.code for item in findings})

    def test_format_number_g_cardinality_uses_sample_ploidy(self):
        definition = HeaderFieldDefinition(
            HeaderFieldKind.FORMAT, "PL", b'##FORMAT=<ID=PL,Number=G,Type=Integer,Description="likelihood">',
            NumberSpec.from_token("G"), "Integer",
        )
        record = self.make_record()
        gt = GenotypeCall("S1", "0/1", (0, 1), ("/",))
        values = (VCFFieldValue("PL", "0,1,2,3,4,5", ValueState.PRESENT,
                                (0, 1, 2, 3, 4, 5), 6),)
        sample = SampleCall("S1", "0/1:0,1,2,3,4,5", values, gt)
        record = SourceVariantRecord(
            record_id=record.record_id, artifact_id=record.artifact_id,
            record_index=record.record_index, line_number=record.line_number,
            raw_line=record.raw_line, raw_fields=record.raw_fields,
            chrom=record.chrom, pos1=record.pos1, ref=record.ref,
            alt_raw=record.alt_raw, alt_tokens=record.alt_tokens,
            format_keys=("PL",), sample_calls=(sample,),
        )
        findings = record.validate_against_header(header(definitions=(definition,)))
        self.assertNotIn("FORMAT_CARDINALITY_MISMATCH", {item.code for item in findings})

    def test_format_number_g_cardinality_mismatch_is_diagnostic(self):
        definition = HeaderFieldDefinition(
            HeaderFieldKind.FORMAT, "PL", b'##FORMAT=<ID=PL,Number=G,Type=Integer,Description="likelihood">',
            NumberSpec.from_token("G"), "Integer",
        )
        record = self.make_record()
        gt = GenotypeCall("S1", "0/1", (0, 1), ("/",))
        values = (VCFFieldValue("PL", "0,1,2", ValueState.PRESENT, (0, 1, 2), 3),)
        sample = SampleCall("S1", "0/1:0,1,2", values, gt)
        record = SourceVariantRecord(
            record_id=record.record_id, artifact_id=record.artifact_id,
            record_index=record.record_index, line_number=record.line_number,
            raw_line=record.raw_line, raw_fields=record.raw_fields,
            chrom=record.chrom, pos1=record.pos1, ref=record.ref,
            alt_raw=record.alt_raw, alt_tokens=record.alt_tokens,
            format_keys=("PL",), sample_calls=(sample,),
        )
        findings = record.validate_against_header(header(definitions=(definition,)))
        self.assertIn("FORMAT_CARDINALITY_MISMATCH", {item.code for item in findings})

    def test_sample_format_keys_must_match_record_order(self):
        record = self.make_record()
        sample = SampleCall(
            "S1", "0/1:12",
            format_values=(
                VCFFieldValue("DP", "12", ValueState.PRESENT, 12),
                VCFFieldValue("GT", "0/1", ValueState.PRESENT, "0/1"),
            ),
            genotype=GenotypeCall("S1", "0/1", (0, 1), ("/",)),
        )
        record = SourceVariantRecord(
            record_id=record.record_id, artifact_id=record.artifact_id,
            record_index=record.record_index, line_number=record.line_number,
            raw_line=record.raw_line, raw_fields=record.raw_fields,
            alt_raw=record.alt_raw, alt_tokens=record.alt_tokens,
            format_keys=("GT", "DP"), sample_calls=(sample,),
        )
        findings = record.validate_against_header(header())
        mismatch = next(item for item in findings if item.code == "SAMPLE_FORMAT_KEYS_MISMATCH")
        self.assertEqual(mismatch.sample_id, "S1")
        self.assertEqual(mismatch.raw_value, "0/1:12")

    def test_sample_format_missing_value_is_diagnostic_not_repaired(self):
        record = self.make_record()
        sample = SampleCall("S1", "0/1", format_values=())
        record = SourceVariantRecord(
            record_id=record.record_id, artifact_id=record.artifact_id,
            record_index=record.record_index, line_number=record.line_number,
            raw_line=record.raw_line, raw_fields=record.raw_fields,
            alt_raw=record.alt_raw, alt_tokens=record.alt_tokens,
            format_keys=("GT",), sample_calls=(sample,),
        )
        findings = record.validate_against_header(header())
        self.assertIn("SAMPLE_FORMAT_KEYS_MISMATCH", {item.code for item in findings})
        self.assertEqual(sample.format_values, ())

    def test_format_number_g_without_genotype_ploidy_does_not_guess_cardinality(self):
        definition = HeaderFieldDefinition(
            HeaderFieldKind.FORMAT, "PL", b"FORMAT_PL",
            NumberSpec.from_token("G"), "Integer",
        )
        record = self.make_record()
        value = VCFFieldValue("PL", "0,1,2", ValueState.PRESENT, (0, 1, 2), 3)
        sample = SampleCall("S1", "0,1,2", (value,), genotype=None)
        record = SourceVariantRecord(
            record_id=record.record_id, artifact_id=record.artifact_id,
            record_index=record.record_index, line_number=record.line_number,
            raw_line=record.raw_line, raw_fields=record.raw_fields,
            alt_raw=record.alt_raw, alt_tokens=record.alt_tokens,
            format_keys=("PL",), sample_calls=(sample,),
        )
        findings = record.validate_against_header(header(definitions=(definition,)))
        self.assertNotIn("FORMAT_CARDINALITY_MISMATCH", {item.code for item in findings})
        self.assertEqual(value.raw_value, "0,1,2")
        self.assertEqual(value.observed_count, 3)

    def test_unknown_number_token_remains_uninterpreted_without_cardinality_guess(self):
        definition = HeaderFieldDefinition(
            HeaderFieldKind.INFO, "FUTURE", b'##INFO=<ID=FUTURE,Number=Z,Type=String,Description="future">',
            NumberSpec.from_token("Z"), "String",
        )
        value = VCFFieldValue("FUTURE", "a,b,c", ValueState.PRESENT, ("a", "b", "c"), 3)
        record = self.make_record()
        record = SourceVariantRecord(
            record_id=record.record_id, artifact_id=record.artifact_id,
            record_index=record.record_index, line_number=record.line_number,
            raw_line=record.raw_line, raw_fields=record.raw_fields,
            alt_raw=record.alt_raw, alt_tokens=record.alt_tokens,
            info_values=(value,),
        )
        findings = record.validate_against_header(header(definitions=(definition,)))
        self.assertEqual(definition.number.raw, "Z")
        self.assertEqual(definition.number.kind, NumberKind.UNKNOWN)
        self.assertNotIn("INFO_CARDINALITY_MISMATCH", {item.code for item in findings})
        self.assertEqual(value.raw_value, "a,b,c")
        self.assertEqual(value.typed_value, ("a", "b", "c"))

    def test_number_a_r_and_fixed_cardinality_mismatches_are_diagnostic(self):
        record = self.make_record()
        definitions = (
            HeaderFieldDefinition(HeaderFieldKind.INFO, "A_FIELD", b"A", NumberSpec.from_token("A")),
            HeaderFieldDefinition(HeaderFieldKind.INFO, "R_FIELD", b"R", NumberSpec.from_token("R")),
            HeaderFieldDefinition(HeaderFieldKind.INFO, "FIXED_FIELD", b"2", NumberSpec.from_token("2")),
        )
        values = (
            VCFFieldValue("A_FIELD", "0.1", ValueState.PRESENT, 0.1, 1),
            VCFFieldValue("R_FIELD", "0.1,0.2", ValueState.PRESENT, (0.1, 0.2), 2),
            VCFFieldValue("FIXED_FIELD", "1,2,3", ValueState.PRESENT, (1, 2, 3), 3),
        )
        record = SourceVariantRecord(
            record_id=record.record_id, artifact_id=record.artifact_id,
            record_index=record.record_index, line_number=record.line_number,
            raw_line=record.raw_line, raw_fields=record.raw_fields,
            alt_raw=record.alt_raw, alt_tokens=record.alt_tokens,
            info_values=values,
        )
        findings = record.validate_against_header(header(definitions=definitions))
        mismatches = {item.field_id for item in findings if item.code == "INFO_CARDINALITY_MISMATCH"}
        self.assertEqual(mismatches, {"A_FIELD", "R_FIELD", "FIXED_FIELD"})


    def test_non_present_info_and_format_values_do_not_trigger_cardinality_checks(self):
        record = self.make_record()
        info_definition = HeaderFieldDefinition(
            HeaderFieldKind.INFO, "AF", b"INFO_AF", NumberSpec.from_token("A"),
        )
        format_definition = HeaderFieldDefinition(
            HeaderFieldKind.FORMAT, "DP", b"FORMAT_DP", NumberSpec.from_token("1"),
        )
        info = VCFFieldValue("AF", ".", ValueState.MISSING)
        sample = SampleCall(
            "S1", ".", (VCFFieldValue("DP", None, ValueState.UNKNOWN),),
        )
        record = SourceVariantRecord(
            record_id=record.record_id, artifact_id=record.artifact_id,
            record_index=record.record_index, line_number=record.line_number,
            raw_line=record.raw_line, raw_fields=record.raw_fields,
            alt_raw=record.alt_raw, alt_tokens=record.alt_tokens,
            info_values=(info,), format_keys=("DP",), sample_calls=(sample,),
        )
        findings = record.validate_against_header(
            header(definitions=(info_definition, format_definition)),
        )
        codes = {item.code for item in findings}
        self.assertNotIn("INFO_CARDINALITY_MISMATCH", codes)
        self.assertNotIn("FORMAT_CARDINALITY_MISMATCH", codes)

    def test_ambiguous_info_declarations_are_diagnosed_without_selecting_one(self):
        record = self.make_record()
        definitions = (
            HeaderFieldDefinition(HeaderFieldKind.INFO, "AF", b"INFO_AF_A", NumberSpec.from_token("A")),
            HeaderFieldDefinition(HeaderFieldKind.INFO, "AF", b"INFO_AF_R", NumberSpec.from_token("R")),
        )
        value = VCFFieldValue("AF", "0.1,0.2", ValueState.PRESENT, (0.1, 0.2), 2)
        record = SourceVariantRecord(
            record_id=record.record_id, artifact_id=record.artifact_id,
            record_index=record.record_index, line_number=record.line_number,
            raw_line=record.raw_line, raw_fields=record.raw_fields,
            alt_raw=record.alt_raw, alt_tokens=record.alt_tokens, info_values=(value,),
        )
        findings = record.validate_against_header(header(definitions=definitions))
        ambiguous = [item for item in findings if item.code == "HEADER_INFO_DEFINITION_AMBIGUOUS"]
        self.assertEqual(len(ambiguous), 1)
        self.assertEqual(ambiguous[0].field_id, "AF")
        self.assertFalse(any(item.code == "INFO_CARDINALITY_MISMATCH" for item in findings))

    def test_ambiguous_format_declarations_are_diagnosed_without_selecting_one(self):
        record = self.make_record()
        definitions = (
            HeaderFieldDefinition(HeaderFieldKind.FORMAT, "DP", b"FORMAT_DP_1", NumberSpec.from_token("1")),
            HeaderFieldDefinition(HeaderFieldKind.FORMAT, "DP", b"FORMAT_DP_2", NumberSpec.from_token("2")),
        )
        sample = SampleCall(
            "S1", "12", (VCFFieldValue("DP", "12", ValueState.PRESENT, 12, 1),),
        )
        record = SourceVariantRecord(
            record_id=record.record_id, artifact_id=record.artifact_id,
            record_index=record.record_index, line_number=record.line_number,
            raw_line=record.raw_line, raw_fields=record.raw_fields,
            alt_raw=record.alt_raw, alt_tokens=record.alt_tokens,
            format_keys=("DP",), sample_calls=(sample,),
        )
        findings = record.validate_against_header(header(definitions=definitions))
        ambiguous = [item for item in findings if item.code == "HEADER_FORMAT_DEFINITION_AMBIGUOUS"]
        self.assertEqual(len(ambiguous), 1)
        self.assertEqual(ambiguous[0].sample_id, "S1")
        self.assertFalse(any(item.code == "FORMAT_CARDINALITY_MISMATCH" for item in findings))

    def test_unknown_format_number_is_not_given_invented_cardinality(self):
        record = self.make_record()
        definition = HeaderFieldDefinition(
            HeaderFieldKind.FORMAT, "FUTURE", b"FORMAT_FUTURE",
            NumberSpec.from_token("Z"), "String",
        )
        sample = SampleCall(
            "S1", "a,b,c",
            (VCFFieldValue("FUTURE", "a,b,c", ValueState.PRESENT, ("a", "b", "c"), 3),),
        )
        record = SourceVariantRecord(
            record_id=record.record_id, artifact_id=record.artifact_id,
            record_index=record.record_index, line_number=record.line_number,
            raw_line=record.raw_line, raw_fields=record.raw_fields,
            alt_raw=record.alt_raw, alt_tokens=record.alt_tokens,
            format_keys=("FUTURE",), sample_calls=(sample,),
        )
        findings = record.validate_against_header(header(definitions=(definition,)))
        self.assertNotIn("FORMAT_CARDINALITY_MISMATCH", {item.code for item in findings})
        self.assertEqual(definition.number.raw, "Z")

class DomainCompositionTests(unittest.TestCase):
    def test_sample_call_rejects_non_domain_format_values(self):
        with self.assertRaisesRegex(ModelValidationError, "sample_format_values_must_be_vcf_field_values"):
            SampleCall("S1", "0/1", format_values=("not-a-field-value",))

    def test_source_record_rejects_non_domain_info_values(self):
        with self.assertRaisesRegex(ModelValidationError, "record_info_values_must_be_vcf_field_values"):
            SourceVariantRecord(
                record_id=uuid4(), artifact_id=uuid4(), record_index=1, line_number=3,
                raw_line=b"1\\t101\\t.\\tA\\tC\\t.\\tPASS\\t.\\n",
                raw_fields=("1", "101", ".", "A", "C", ".", "PASS", "."),
                info_values=("not-a-field-value",),
            )

    def test_source_record_rejects_non_domain_diagnostics(self):
        with self.assertRaisesRegex(ModelValidationError, "record_diagnostics_must_be_diagnostics"):
            SourceVariantRecord(
                record_id=uuid4(), artifact_id=uuid4(), record_index=1, line_number=3,
                raw_line=b"1\\t101\\t.\\tA\\tC\\t.\\tPASS\\t.\\n",
                raw_fields=("1", "101", ".", "A", "C", ".", "PASS", "."),
                diagnostics=("not-a-diagnostic",),
            )


class HeaderAndArtifactTests(unittest.TestCase):
    def test_header_sample_order_is_preserved(self):
        value = header(samples=("tumour", "normal"))
        self.assertEqual(value.sample_ids, ("tumour", "normal"))
        self.assertEqual(value.sample_count, 2)

    def test_header_rejects_reordered_sample_ids(self):
        with self.assertRaisesRegex(ModelValidationError, "sample_ids_must_match_header_column_order"):
            VCFHeader(
                fileformat="VCFv4.5",
                raw_lines=(b"header\n",),
                columns=("#CHROM", "POS", "ID", "REF", "ALT", "QUAL", "FILTER", "INFO", "FORMAT", "A", "B"),
                sample_ids=("B", "A"),
            )

    def test_header_digest_uses_exact_raw_lines(self):
        value = header()
        self.assertEqual(len(value.digest), 64)

    def test_field_zero_is_present_not_missing(self):
        zero = VCFFieldValue("DP", "0", ValueState.PRESENT, 0, observed_count=1)
        missing = VCFFieldValue("DP", ".", ValueState.MISSING)
        unknown = VCFFieldValue("DP", None, ValueState.UNKNOWN)
        self.assertEqual(zero.typed_value, 0)
        self.assertEqual(zero.state, ValueState.PRESENT)
        self.assertEqual(missing.state, ValueState.MISSING)
        self.assertEqual(unknown.state, ValueState.UNKNOWN)

    def test_artifact_requires_sha256_and_preserves_size(self):
        artifact = SourceArtifact(uuid4(), "a" * 64, 0, original_filename="empty.vcf")
        self.assertEqual(artifact.byte_size, 0)
        self.assertEqual(artifact.digest, "a" * 64)
        with self.assertRaisesRegex(ModelValidationError, "artifact_sha256_must_be_lowercase_sha256"):
            SourceArtifact(uuid4(), "not-a-digest", 4)




    def test_format_column_requires_at_least_one_sample(self):
        with self.assertRaisesRegex(ModelValidationError, "vcf_format_column_requires_at_least_one_sample"):
            VCFHeader(
                fileformat="VCFv4.5",
                raw_lines=(b"##fileformat=VCFv4.5\\n",),
                columns=("#CHROM", "POS", "ID", "REF", "ALT", "QUAL", "FILTER", "INFO", "FORMAT"),
                sample_ids=(),
            )

    def test_header_rejects_empty_sample_identifier(self):
        with self.assertRaisesRegex(ModelValidationError, "sample_ids_must_be_nonempty_strings"):
            VCFHeader(
                fileformat="VCFv4.5",
                raw_lines=(b"##fileformat=VCFv4.5\\n",),
                columns=("#CHROM", "POS", "ID", "REF", "ALT", "QUAL", "FILTER", "INFO", "FORMAT", ""),
                sample_ids=("",),
            )

    def test_source_record_requires_vcf_fixed_columns(self):
        with self.assertRaisesRegex(ModelValidationError, "vcf_source_record_requires_eight_fixed_fields"):
            SourceVariantRecord(
                record_id=uuid4(), artifact_id=uuid4(), record_index=1, line_number=3,
                raw_line=b"1\\t101\\t.\\n", raw_fields=("1", "101", "."),
            )

    def test_present_field_requires_preserved_raw_token(self):
        with self.assertRaisesRegex(ModelValidationError, "present_field_requires_raw_value"):
            VCFFieldValue("DP", None, ValueState.PRESENT, 0)

    def test_genotype_rejects_empty_or_non_text_raw_gt(self):
        with self.assertRaisesRegex(ModelValidationError, "raw_gt_must_not_be_empty"):
            GenotypeCall("S1", "", (), ())
        with self.assertRaisesRegex(ModelValidationError, "raw_gt_must_be_string_or_none"):
            GenotypeCall("S1", 1, (1,), ())


if __name__ == "__main__":
    unittest.main()
