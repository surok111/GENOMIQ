"""Regression coverage for atomic updates of the GeneDB source cache."""
from pathlib import Path
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from genedb.store import GeneStore


class GeneStoreReplacementTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = GeneStore(Path(directory.name) / "genes.sqlite")
        self.addCleanup(self.store.close)
        self.store.upsert_gene({"symbol": "TEST"})

    def assert_rolled_back(self, replace, initial, broken, tables):
        replace(*initial)
        before = [self.rows(table) for table in tables]
        history = self.rows("gene_cache_revision")
        with self.assertRaises(KeyError):
            replace(*broken)
        # Reproduce the commit after the exception in sync_genes().
        self.store.mark_synced("TEST", "bad source row")
        with GeneStore(self.store.path) as reader:
            self.assertEqual(self.rows("gene_cache_revision", reader), history)
            for table, expected in zip(tables, before):
                self.assertEqual(self.rows(table, reader), expected)

    def rows(self, table, store=None):
        return [tuple(row) for row in (store or self.store).conn.execute(f"SELECT * FROM {table}")]

    def test_failed_omim_update_retains_rows(self):
        self.assert_rolled_back(
            self.store.replace_omim,
            ("TEST", [{"mim_number": "1"}]),
            ("TEST", [{"mim_number": "2"}, {}]),
            ["omim_entries"],
        )

    def test_revision_history_keeps_changes_and_withdrawals(self):
        for title in ("original", "original", "changed"):
            self.store.replace_omim("TEST", [{"mim_number": "1", "title": title}])
        self.store.replace_omim("TEST", [])
        rows = self.store.conn.execute(
            "SELECT payload FROM gene_cache_revision WHERE gene_symbol='TEST' AND source='omim' ORDER BY id"
        )
        revisions = [json.loads(row[0])["omim_entries"] for row in rows]
        self.assertEqual(len(revisions), 3)
        self.assertEqual([r[0]["title"] for r in revisions[:2]], ["original", "changed"])
        self.assertEqual(revisions[-1], [])
        for statement in ("DELETE FROM gene_cache_revision", "UPDATE gene_cache_revision SET payload='{}'"):
            with self.assertRaises(sqlite3.IntegrityError), self.store.conn:
                self.store.conn.execute(statement)

    def test_concurrent_replay_keeps_one_revision(self):
        def replay(_):
            with GeneStore(self.store.path) as writer:
                writer.replace_clinvar("TEST", [{"variation_id": "1"}], {"total": 1})

        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(replay, range(2)))
        self.assertEqual(len(self.rows("gene_cache_revision")), 1)

    def test_shared_id_cannot_silently_remove_another_gene(self):
        self.store.replace_clinpgx("TEST", None, [], [{"label_id": "shared"}])
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.replace_clinpgx("OTHER", None, [], [{"label_id": "shared"}])
        self.assertEqual(self.rows("clinpgx_labels")[0][1], "TEST")

    def test_legacy_rows_survive_the_first_successful_refresh(self):
        with self.store.conn:
            self.store.conn.execute("INSERT INTO clinvar_variants(variation_id, gene_symbol) VALUES ('1','TEST')")
        self.store.replace_clinvar("TEST", [{"variation_id": "2"}], {"total": 1})
        with GeneStore(self.store.path) as reader:
            rows = reader.conn.execute("SELECT payload FROM gene_cache_revision ORDER BY id")
            self.assertEqual([json.loads(row[0])["clinvar_variants"][0]["variation_id"]
                              for row in rows], ["1", "2"])

    def test_failed_clinvar_update_retains_rows_and_stats(self):
        self.assert_rolled_back(
            self.store.replace_clinvar,
            ("TEST", [{"variation_id": "1"}], {"total": 1}),
            ("TEST", [{"variation_id": "2"}, {}], {"total": 2}),
            ["clinvar_variants", "clinvar_stats"],
        )

    def test_failed_label_update_retains_both_clinpgx_tables(self):
        self.assert_rolled_back(
            self.store.replace_clinpgx,
            ("TEST", "GENE", [{"annotation_id": "1"}], [{"label_id": "1"}]),
            ("TEST", "GENE", [{"annotation_id": "2"}], [{"label_id": "2"}, {}]),
            ["clinpgx_annotations", "clinpgx_labels"],
        )
