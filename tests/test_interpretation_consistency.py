"""Genotype, alert, recommendation, and summary must describe the same match.

Synthetic genotypes only. The knowledge base is the JSON file, not a database.
"""
import html
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from html_report import generate_html_report
from interpreter import (
    _bullet_applies,
    _leading_scope_groups,
    build_doctors_note,
    build_gene_index,
    collect_critical_alerts,
    interpret_gene,
)


def _gene(index, gene, result, comment=""):
    return interpret_gene(
        {"gene": gene, "result": result, "comment": comment},
        index,
    )


class InterpretationConsistencyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT / "data" / "parsed_knowledge_base_clean.json"
        cls.index = build_gene_index(json.loads(path.read_text(encoding="utf-8")))

    def test_f2_reference_is_not_reported_as_g20210a(self):
        result = _gene(self.index, "F2", "G20210A (норма)")
        self.assertEqual(result["status"], "matched")
        self.assertIn("GG", result["matched_genotype"])
        note = build_doctors_note([result])
        alerts = collect_critical_alerts([result])
        self.assertNotIn("Выявлен вариант F2 G20210A", note)
        self.assertFalse(any(a["gene"] == "F2" for a in alerts))
        blob = " ".join(result["recommendations"])
        self.assertNotIn("rs5896", blob)
        self.assertNotIn("носителям G20210A", blob)
        self.assertNotIn("rs1799963", (result.get("why") or {}).get("evidence") or "")

    def test_f2_carrier_alert_requires_the_matched_alt_genotype(self):
        carrier = _gene(self.index, "F2", "G20210A (гетерозигота)")
        self.assertEqual(carrier["matched_genotype"], "GA")
        self.assertIn("rs1799963", (carrier.get("why") or {}).get("evidence") or "")
        self.assertIn("Выявлен вариант F2 G20210A", build_doctors_note([carrier]))
        self.assertTrue(any(a["gene"] == "F2" for a in collect_critical_alerts([carrier])))
        # rs5896 is a different F2 variant and is not this patient's result.
        self.assertNotIn("rs5896", " ".join(carrier["recommendations"]))

    def test_f5_leiden_follows_the_validated_variant_match(self):
        leiden = _gene(self.index, "F5", "Лейден (гетерозигота)")
        self.assertEqual(leiden["matched_genotype"], "CT")
        self.assertIn("rs6025", (leiden.get("why") or {}).get("evidence") or "")
        self.assertIn("Лейден", build_doctors_note([leiden]))
        self.assertTrue(any(a["gene"] == "F5" for a in collect_critical_alerts([leiden])))

        reference = _gene(self.index, "F5", "норма")
        self.assertIn("CC", reference["matched_genotype"])
        self.assertNotIn("Лейден", build_doctors_note([reference]))
        self.assertFalse(any(a["gene"] == "F5" for a in collect_critical_alerts([reference])))
        self.assertNotIn("FVL", " ".join(reference["recommendations"]))

        for bare_gt in ("CT", "TT"):
            bare = _gene(self.index, "F5", bare_gt)
            self.assertEqual(bare["status"], "no_genotype_match")
            self.assertTrue(bare.get("ambiguous_variant"))
            bare_note = build_doctors_note([bare])
            self.assertNotIn("Лейден", bare_note)
            self.assertIn("неоднознач", bare_note)
            self.assertNotIn("rs6025", (bare.get("why") or {}).get("evidence") or "")
            self.assertFalse(any(a["gene"] == "F5" for a in collect_critical_alerts([bare])))

        named = _gene(self.index, "F5", "rs6025 CT")
        self.assertEqual(named["status"], "matched")
        self.assertEqual(named["matched_genotype"], "CT")
        self.assertIn("rs6025", (named.get("why") or {}).get("evidence") or "")
        self.assertIn("Лейден", build_doctors_note([named]))
        self.assertTrue(any(a["gene"] == "F5" for a in collect_critical_alerts([named])))

        other = _gene(self.index, "F5", "C677T (гетерозигота)")
        self.assertEqual(other["status"], "no_genotype_match")
        self.assertNotIn("rs6025", (other.get("why") or {}).get("evidence") or "")
        self.assertNotIn("Лейден", build_doctors_note([other]))
        self.assertFalse(any(a["gene"] == "F5" for a in collect_critical_alerts([other])))

    def test_mthfr_compound_heterozygosity_is_not_inferred(self):
        result = _gene(
            self.index,
            "MTHFR",
            "C677T (гетерозигота), A1298C (гомозигота)",
            "Сочетанная гетерозиготность",
        )
        genotypes = [m["genotype"] for m in result["matches"]]
        self.assertEqual(genotypes, ["CT"])
        self.assertEqual(result["unmatched_parts"], ["A1298C (гомозигота)"])
        note = build_doctors_note([result])
        self.assertIn("C677T", note)
        self.assertIn("A1298C", note)
        self.assertIn("не сопоставлен", note)
        self.assertIn("Сочетанный фенотип не рассчитан", note)
        self.assertNotIn("сочетанная гетерозиготность", note.lower())
        self.assertNotIn("CT+AC", " ".join(result["recommendations"]))
        self.assertEqual(result.get("coverage_note"), note.split("MTHFR: ", 1)[1])

    def test_cyp1a2_card_and_summary_share_the_row_phenotype(self):
        result = _gene(self.index, "CYP1A2", "AC (Медленный метаболизатор)")
        phenotype = (result.get("why") or {}).get("phenotype")
        self.assertEqual(phenotype, "Промежуточный метаболизатор")
        note = build_doctors_note([result])
        self.assertIn("Промежуточный метаболизатор", note)
        self.assertNotIn("Медленный", note)
        self.assertEqual(result["matches"][0]["full_row"].get("Фенотип"), phenotype)
        self.assertNotIn("Медленный метаболизатор", note)
        self.assertNotIn("Медленный метаболизатор", " ".join(result["recommendations"]))
        source = (ROOT / "data" / "parsed_knowledge_base_clean.json").read_text(encoding="utf-8")
        self.assertIn("AC / CC (Медленный метаболизатор)", source)
        rejected = _bullet_applies(
            "AC / CC (Медленный метаболизатор): Кофеин долго циркулирует в крови.",
            {
                "matches": [{"genotype": "AC"}],
                "matched_genotype": "AC",
                "full_row": {"Фенотип": "Промежуточный метаболизатор"},
            },
        )
        self.assertFalse(rejected)

    def test_html_alerts_and_summary_follow_the_structured_result(self):
        results = [
            _gene(self.index, "F2", "G20210A (норма)"),
            _gene(self.index, "F5", "Лейден (гетерозигота)"),
            _gene(
                self.index,
                "MTHFR",
                "C677T (гетерозигота), A1298C (гомозигота)",
            ),
            _gene(self.index, "CYP1A2", "AC (Медленный метаболизатор)"),
            _gene(self.index, "CYP2C19", "*2/*2 (Poor Metabolizer)"),
            _gene(self.index, "SLCO1B1", "TC (Сниженный захват)"),
        ]
        note = build_doctors_note(results)
        alerts = collect_critical_alerts(results)
        report = {
            "file": "synthetic.txt",
            "patient_id": "SYNTH-1",
            "results": results,
            "stats": {},
            "knowledge_base_version_id": "kb-test",
            "knowledge_base_snapshot_id": "snap-test",
            "generated_at": "2026-01-01T00:00:00+00:00",
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.html"
            generate_html_report(report, str(path))
            page = path.read_text(encoding="utf-8")
        cards = page.split('<script id="knowledge-base"', 1)[0]
        self.assertIn(html.escape(note), page)
        for alert in alerts:
            self.assertIn(alert["text"], cards)
        self.assertNotIn("Выявлен вариант F2 G20210A", page)
        self.assertNotIn("rs5896", cards)
        self.assertIn("knowledge_base_version_id", cards)
        self.assertIn("kb-test", cards)
        self.assertIn("snap-test", cards)
        cyp = next(r for r in results if r["gene"] == "CYP1A2")
        self.assertIn(cyp["why"]["phenotype"], cards)
        self.assertIn(cyp["why"]["phenotype"], note)

    def test_cyp2c19_and_slco1b1_interpretations_stay(self):
        cyp = _gene(self.index, "CYP2C19", "*2/*2 (Poor Metabolizer)")
        self.assertEqual(cyp["matched_genotype"], "*2/*2")
        self.assertEqual(cyp["why"]["phenotype"], "Poor Metabolizer (PM)")
        self.assertIn("rs4244285", cyp["why"]["evidence"])
        note = build_doctors_note([cyp])
        self.assertIn("CYP2C19 *2/*2", note)
        self.assertIn("тикагрелор", note)
        self.assertIn("тикагрелор", " ".join(cyp["recommendations"]))
        self.assertTrue(any(a["gene"] == "CYP2C19" for a in collect_critical_alerts([cyp])))

        slco = _gene(self.index, "SLCO1B1", "TC (Сниженный захват)")
        self.assertEqual(slco["matched_genotype"], "TC (521 TC)")
        self.assertEqual(slco["why"]["phenotype"], "Intermediate function")
        self.assertIn("rs4149056", slco["why"]["evidence"])
        slco_note = build_doctors_note([slco])
        self.assertIn("миопатии на симвастатине", slco_note)
        self.assertIn("симвастатина", " ".join(slco["recommendations"]))
        self.assertTrue(any(a["gene"] == "SLCO1B1" for a in collect_critical_alerts([slco])))

    def test_scoped_recommendations_follow_the_matched_genotype(self):
        cyp = _gene(self.index, "CYP2C9", "*1/*3 (Intermediate Metabolizer)")
        recs = " ".join(cyp["recommendations"])
        self.assertIn("*1/*3", recs)
        self.assertNotIn("Poor Metabolizer", recs)
        self.assertNotIn("Poor Metabolizer", build_doctors_note([cyp]))
        self.assertIn("Intermediate", cyp["why"]["phenotype"])
        poor = _gene(self.index, "CYP2C9", "*3/*3")
        poor_recs = " ".join(poor["recommendations"])
        self.assertEqual(poor["why"]["phenotype"], "Poor Metabolizer (PM)")
        self.assertIn("Poor Metabolizer", poor_recs)
        self.assertNotIn("*1/*3", poor_recs)

        apoe = _gene(self.index, "APOE", "E3/E4")
        apoe_recs = " ".join(apoe["recommendations"])
        self.assertEqual(apoe["matched_genotype"], "E3/E4")
        self.assertIn("E3/E4", apoe_recs)
        self.assertNotIn("E2/E2", apoe_recs)
        self.assertNotIn("носители E2", apoe_recs)
        e2 = _gene(self.index, "APOE", "E2/E3")
        e2_recs = " ".join(e2["recommendations"])
        self.assertEqual(e2["matched_genotype"], "E2/E3")
        self.assertIn("E2/E3", e2_recs)
        self.assertNotIn("E3/E4", e2_recs)
        missing = _gene(self.index, "APOE", "неизвестно")
        self.assertEqual(missing["status"], "matched_annotation_only")
        self.assertNotIn("/", missing.get("matched_genotype") or "")
        missing_recs = " ".join(missing["recommendations"])
        self.assertNotIn("E2/E2", missing_recs)
        self.assertNotIn("носители E2", missing_recs)
        self.assertNotIn("E3/E4", missing_recs)

    def test_recommendation_scope_does_not_match_inside_identifiers(self):
        self.assertEqual(_leading_scope_groups("GGCT: снизить дозу"), [{"__not_a_genotype__"}])
        info = {"matches": [{"genotype": "GG"}], "matched_genotype": "GG", "full_row": {}}
        self.assertFalse(_bullet_applies("GGCT: снизить дозу", info))
        self.assertTrue(_bullet_applies("GG: снизить дозу", info))
        normal = _gene(self.index, "CYP2C19", "*1/*1")
        self.assertNotIn("(*2, *3)", " ".join(normal["recommendations"]))
        poor = _gene(self.index, "CYP2C19", "*2/*2 (Poor Metabolizer)")
        self.assertIn("(*2, *3)", " ".join(poor["recommendations"]))

    def test_mthfr_bare_tt_is_not_c677t(self):
        bare = _gene(self.index, "MTHFR", "TT")
        self.assertEqual(bare["status"], "no_genotype_match")
        self.assertTrue(bare.get("ambiguous_variant"))
        note = build_doctors_note([bare])
        self.assertNotIn("Выявлена гомозиготная мутация MTHFR C677T", note)
        self.assertIn("неоднознач", note)
        self.assertIn("не подтверждают C677T", note)
        self.assertNotIn("rs1801133", (bare.get("why") or {}).get("evidence") or "")
        self.assertFalse(any(a["gene"] == "MTHFR" for a in collect_critical_alerts([bare])))

        explicit = _gene(self.index, "MTHFR", "C677T (гомозигота)")
        self.assertEqual(explicit["status"], "matched")
        self.assertEqual(explicit["matched_genotype"], "TT")
        self.assertIn("C677T", build_doctors_note([explicit]))
        self.assertIn("rs1801133", (explicit.get("why") or {}).get("evidence") or "")
        self.assertTrue(any(a["gene"] == "MTHFR" for a in collect_critical_alerts([explicit])))

        other = _gene(self.index, "MTHFR", "A1298C (гомозигота)")
        self.assertEqual(other["status"], "no_genotype_match")
        self.assertFalse(other.get("matches"))
        other_note = build_doctors_note([other])
        self.assertIn("A1298C", other_note)
        self.assertIn("не сопоставлен", other_note)
        self.assertIn("не рассчитан", other_note)
        self.assertNotIn("C677T", other_note)
        self.assertFalse(any(a["gene"] == "MTHFR" for a in collect_critical_alerts([other])))

    def test_f2_carrier_recommendation_is_the_full_source_bullet(self):
        reference = _gene(self.index, "F2", "G20210A (норма)")
        reference_recs = " ".join(reference["recommendations"])
        self.assertNotIn("носителям G20210A", reference_recs)
        self.assertNotIn("носители G20210A", reference_recs)
        self.assertNotIn("консультация гематолога", reference_recs)
        self.assertFalse(any(a["gene"] == "F2" for a in collect_critical_alerts([reference])))

        carrier = _gene(self.index, "F2", "G20210A (гетерозигота)")
        blob = " ".join(carrier["recommendations"])
        self.assertIn("GA / AA (носители G20210A)", blob)
        self.assertIn("консультация гематолога.", blob)
        self.assertGreater(len(blob), 250)
        self.assertNotIn("rs5896", blob)
        self.assertIn("Выявлен вариант F2 G20210A", build_doctors_note([carrier]))
        self.assertTrue(any(a["gene"] == "F2" for a in collect_critical_alerts([carrier])))


if __name__ == "__main__":
    unittest.main()
