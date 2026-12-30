"""Use disposable paths for both snapshots and restore destinations."""
from contextlib import closing
import hashlib
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from genedb import backup
from genedb.store import GeneStore


class GeneBackupTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.db = root / "custom.sqlite"
        self.kb = root / "kb.json"
        self.kb.write_bytes(b'{"a":1}\r\n')
        self.enterContext(patch.dict(os.environ, GENE_DATABASE_PATH=str(self.db)))
        self.enterContext(patch.multiple(backup, BACKUPS_DIR=root / "backups",
                                        KB_CLEAN=self.kb, KB_RAW=root / "missing.json"))

    def test_snapshot_uses_supplied_store_and_does_not_commit_pending_work(self):
        with GeneStore(self.db) as store:
            store.upsert_gene({"symbol": "OLD"})
            store.conn.execute("INSERT INTO genes(symbol) VALUES ('NEW')")
            meta = backup.create_backup(store=store)
            self.assertTrue(store.conn.in_transaction)
            store.conn.rollback()
        path = Path(meta["path"]) / "genes.sqlite"
        with closing(sqlite3.connect(path)) as db:
            self.assertEqual(db.execute("SELECT symbol FROM genes").fetchall(), [("OLD",)])
        self.assertEqual(meta["files"][0]["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())

    def test_same_second_and_corrupt_restore(self):
        with GeneStore(self.db) as store:
            store.upsert_gene({"symbol": "BEFORE"})
        with patch.object(backup, "_stamp", return_value="20261230T000000Z"):
            first = backup.create_backup()
            second = backup.create_backup()
        self.assertNotEqual(first["id"], second["id"])
        with GeneStore(self.db) as store:
            store.upsert_gene({"symbol": "AFTER"})
        (Path(first["path"]) / "parsed_knowledge_base_clean.json").write_bytes(b"bad")
        with self.assertRaises(ValueError):
            backup.restore_backup(first["id"])
        with GeneStore(self.db) as store:
            self.assertEqual(store.conn.execute("SELECT count(*) FROM genes").fetchone()[0], 2)
        backup.restore_backup(second["id"])
        with GeneStore(self.db) as store:
            self.assertEqual(store.conn.execute("SELECT count(*) FROM genes").fetchone()[0], 1)
