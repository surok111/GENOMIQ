"""P4 indexed projection and cardinality tests through the existing parser."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wes_wgs_ingest.parse import ParseSession
from wes_wgs_ingest.projection import (
    FieldState, SlotKind, field_definitions, project_alleles, project_fields,
    project_genotype, require_lossless_projection, snapshot_record,
)

HEADERS = (
    '##INFO=<ID=AF,Number=A,Type=Float,Description="Allele, fraction">',
    '##INFO=<ID=AR,Number=R,Type=Integer,Description="Allele counts">',
    '##INFO=<ID=XX,Number=.,Type=String,Description="Unknown">',
    '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">',
    '##FORMAT=<ID=AD,Number=R,Type=Integer,Description="Depth">',
    '##FORMAT=<ID=PL,Number=G,Type=Integer,Description="Likelihood">',
    '##FORMAT=<ID=GQ,Number=1,Type=Integer,Description="Quality">',
    '##FORMAT=<ID=DP,Number=1,Type=Integer,Description="Depth">',
    '##FORMAT=<ID=PS,Number=1,Type=Integer,Description="Phase set">',
)


def parse_records(rows):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "synthetic.vcf"
        path.write_text("\n".join(("##fileformat=VCFv4.2", "##reference=GRCh38", *HEADERS,
                                   "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS",
                                   *rows, "")), encoding="utf-8")
        session = ParseSession(path, germline="true")
        try:
            list(session.records())
            inspection = session.finish()
            definitions = field_definitions(session.header.field_lines, fixed_scopes={
                ("FORMAT", "DP"): "sample", ("FORMAT", "PS"): "sample",
            })
            return tuple(snapshot_record(r, record_id=f"record{i}", definitions=definitions)
                         for i, r in enumerate(inspection.records, 1))
        finally:
            session.close()


def field_map(view):
    return {(f.namespace, f.name): f for f in project_fields(view)}


class ProjectionTest(unittest.TestCase):
    def test_siblings_phase_and_annotations(self):
        source, = parse_records(("chr1\t2\t.\tA\tC,G\t.\tPASS\tAF=0.1,0.2\tGT:AD:PL:GQ:DP:PS\t1|2:10,4,6:0,1,2,3,4,5:30:20:7",))
        a, b = project_alleles(source)
        self.assertEqual((a.alt_index, b.alt_index), (1, 2))
        self.assertIs(a.source, b.source)
        self.assertEqual(a.genotype.biallelic_display(allow_lossy=True), ("1|.", True))
        self.assertEqual(b.genotype.biallelic_display(allow_lossy=True), (".|1", True))
        self.assertEqual(a.genotype.slots[1].kind, SlotKind.OTHER)
        self.assertEqual(a.genotype.slots[1].original_index, 2)
        with self.assertRaises(ValueError):
            a.genotype.biallelic_display()
        with self.assertRaises(ValueError):
            require_lossless_projection(a)
        fa, fb = field_map(a), field_map(b)
        self.assertEqual(fa["INFO", "AF"].values, ("0.1",))
        self.assertEqual(fb["INFO", "AF"].values, ("0.2",))
        self.assertEqual(fa["FORMAT", "AD"].values, ("10", "4"))
        self.assertEqual(fb["FORMAT", "AD"].values, ("10", "6"))
        self.assertEqual((fb["FORMAT", "AD"].record_id, fb["FORMAT", "AD"].alt_index),
                         (source.record_id, 2))
        self.assertEqual(b.genotype.selected_index, 2)
        for key in ("PL", "GQ", "GT"):
            self.assertEqual(fa["FORMAT", key].state, FieldState.SOURCE_ONLY)
        self.assertEqual(fa["FORMAT", "DP"].values, ("20",))
        self.assertEqual(fa["FORMAT", "PS"].values, ("7",))
        self.assertIn("1|2:10,4,6", source.sample)

    def test_mixed_unsupported_sibling_and_joint_complex(self):
        source, = parse_records(("chr1\t2\t.\tA\tG,<DEL>\t.\tPASS\t.\tGT\t1/2",))
        a, b = project_alleles(source)
        self.assertEqual((a.allele.token, b.allele.token), ("G", "<DEL>"))
        self.assertEqual(b.allele.primary_class, "symbolic")
        self.assertEqual(a.genotype.biallelic_display(allow_lossy=True), ("1/.", True))
        complex_source, = parse_records(("chr1\t2\t.\tAC\tGT\t.\tPASS\t.\tGT\t0/1",))
        self.assertEqual(project_alleles(complex_source)[0].allele.primary_class, "complex")

    def test_ploidy_missing_and_phase_are_preserved(self):
        for text, expected, lossy in (("2", ".", True), ("0/1/.", "0/1/.", False),
                                      ("1/2", "1/.", True), ("|1|2", "|1|.", True)):
            gt = project_genotype(text, 1, 2)
            self.assertEqual(gt.biallelic_display(allow_lossy=True), (expected, lossy))
            self.assertEqual(gt.original, text)
        for text in ("", "1/", "3/0", "01/0", "a", "1//2"):
            with self.assertRaises(ValueError):
                project_genotype(text, 1, 2)

    def test_number_g_cardinality_by_ploidy(self):
        for gt, pl in (("1", "0,1,2"), ("1/2", "0,1,2,3,4,5"),
                       ("0/1/2", "0,1,2,3,4,5,6,7,8,9")):
            source, = parse_records((f"chr1\t2\t.\tA\tC,G\t.\tPASS\t.\tGT:PL\t{gt}:{pl}",))
            field = field_map(project_alleles(source)[0])["FORMAT", "PL"]
            self.assertEqual((field.state, field.reason), (FieldState.SOURCE_ONLY, "JOINT_GENOTYPE_FIELD"))
            self.assertEqual(field.raw, pl)
        source, = parse_records(("chr1\t2\t.\tA\tC,G\t.\tPASS\t.\tGT:PL\t1/2:0,1,2",))
        field = field_map(project_alleles(source)[0])["FORMAT", "PL"]
        self.assertEqual((field.state, field.reason), (FieldState.INVALID, "CARDINALITY_MISMATCH"))

    def test_malformed_unknown_and_fixed_fields(self):
        source, = parse_records(("chr1\t2\t.\tA\tC,G\t.\tPASS\tAF=0.1;XX=x,y;UNDECLARED=q\tGT:AD:DP\t1/2:10,4:20",))
        fields = field_map(project_alleles(source)[0])
        self.assertEqual(fields["INFO", "AF"].state, FieldState.INVALID)
        self.assertEqual(fields["FORMAT", "AD"].state, FieldState.INVALID)
        self.assertEqual(fields["INFO", "XX"].state, FieldState.SOURCE_ONLY)
        self.assertEqual(fields["INFO", "UNDECLARED"].reason, "UNDECLARED_FIELD")
        self.assertEqual(fields["FORMAT", "DP"].values, ("20",))
        self.assertEqual(source.info, "AF=0.1;XX=x,y;UNDECLARED=q")
        with self.assertRaises(ValueError):
            field_definitions((HEADERS[0], HEADERS[0]))
        with self.assertRaises(ValueError):
            field_definitions(('##INFO=<ID=X,Number=A>',))

    def test_overlapping_records_remain_separate_without_phase_inference(self):
        sources = parse_records(("chr1\t2\t.\tAC\tA\t.\tPASS\t.\tGT\t0/1",
                                 "chr1\t3\t.\tC\tG\t.\tPASS\t.\tGT\t0/1"))
        views = [project_alleles(s)[0] for s in sources]
        self.assertNotEqual(views[0].source.record_id, views[1].source.record_id)
        self.assertEqual([v.genotype.original for v in views], ["0/1", "0/1"])
        self.assertEqual([v.genotype.separators for v in views], [("/",), ("/",)])

    def test_invalid_gt_and_unknown_scope(self):
        source, = parse_records(("chr1\t2\t.\tA\tC,G\t.\tPASS\tXX=x\tGT:DP\t3/0:20",))
        view = project_alleles(source)[0]
        self.assertIn("INVALID_GT", view.issues)
        self.assertIsNone(view.genotype)
        self.assertEqual(field_map(view)["INFO", "XX"].state, FieldState.SOURCE_ONLY)

    def test_missing_ploidy_and_lossless_boundary(self):
        source, = parse_records(("chr1\t2\t.\tA\tC,G\t.\tPASS\t.\tGT:PL\t.:0,1,2,3,4,5",))
        view = project_alleles(source)[0]
        self.assertIsNone(view.genotype.ploidy)
        self.assertEqual(field_map(view)["FORMAT", "PL"].reason, "UNKNOWN_PLOIDY")
        source, = parse_records(("chr1\t2\t.\tA\tC\t.\tPASS\t.\tGT:PL:GQ\t0/1:0,1,2:20",))
        require_lossless_projection(project_alleles(source)[0])

    def test_source_spelling_and_unknown_fields_round_trip(self):
        row = "chr1\t2\trs1\tA\tC,<DEL>\t.\tPASS\tAF=0.1,.;XX=a,b\tGT:AD\t1|2:10,4,6"
        source, = parse_records((row,))
        self.assertEqual(source.retained_line, row)
        self.assertEqual(source.alts, ("C", "<DEL>"))
        self.assertEqual(source.definitions[0].raw, HEADERS[0])
        self.assertEqual(parse_records((source.retained_line,))[0], source)
        fields = field_map(project_alleles(source)[1])
        self.assertEqual(fields["INFO", "AF"].values, (".",))
        self.assertEqual(fields["INFO", "XX"].raw, "XX=a,b")

    def test_fixed_scope_and_duplicate_fields(self):
        source, = parse_records(("chr1\t2\t.\tA\tC,G\t.\tPASS\tAF=0.1,0.2;AF=0.3,0.4\tGT:DP\t1/2:20",))
        fields = project_fields(project_alleles(source)[0])
        self.assertEqual([f.state for f in fields if f.name == "AF"], [FieldState.INVALID] * 2)
        self.assertEqual([f.values for f in fields if f.name == "DP"], [("20",)])
        definitions = field_definitions(HEADERS)
        self.assertIsNone(next(d for d in definitions if d.name == "DP").scope)

    def test_info_r_and_mixed_replacement_remain_joint(self):
        source, = parse_records(("chr1\t2\t.\tAC\tG,T\t.\tPASS\tAR=10,4,6\tGT\t1/2",))
        a, b = project_alleles(source)
        self.assertEqual((a.allele.primary_class, b.allele.primary_class), ("complex", "complex"))
        self.assertEqual(field_map(a)["INFO", "AR"].values, ("10", "4"))
        self.assertEqual(field_map(b)["INFO", "AR"].values, ("10", "6"))
