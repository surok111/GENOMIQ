"""Execute the snapshot SELECT against the dedicated PostgreSQL database.

Set ``TEST_DATABASE_URL`` to a disposable database. This module does not read
``DATABASE_URL``. A missing URL, or one that names the primary database,
fails before a connection is opened.
"""

from __future__ import annotations

import sys
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from kb_version.snapshot import load_base_for_version
from tests.postgres_isolation import test_database_url


class IsolatedSnapshotQueryTest(unittest.TestCase):
    def test_version_schema_is_created_in_current_search_path(self):
        import psycopg
        from psycopg import sql
        from kb_version.schema import ensure_version_schema

        parent = "snap_parent_" + uuid.uuid4().hex[:12]
        child = "snap_child_" + uuid.uuid4().hex[:12]
        with psycopg.connect(test_database_url()) as conn:
            try:
                for schema in (parent, child):
                    conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
                conn.execute(sql.SQL("SET LOCAL search_path TO {}").format(sql.Identifier(parent)))
                conn.execute("CREATE TABLE pending_changes (id uuid PRIMARY KEY)")
                ensure_version_schema(conn)
                conn.execute(sql.SQL("SET LOCAL search_path TO {}, {}").format(
                    sql.Identifier(child), sql.Identifier(parent)
                ))
                conn.execute("CREATE TABLE pending_changes (id uuid PRIMARY KEY)")
                ensure_version_schema(conn)
                self.assertIsNotNone(conn.execute(
                    "SELECT to_regclass(%s)", (child + ".kb_version",)
                ).fetchone()[0])
            finally:
                conn.rollback()

    def test_select_uses_the_snapshot_pointer(self):
        import psycopg

        from kb_version.schema import ensure_version_schema

        url = test_database_url()
        logical = str(uuid.uuid4())
        physical = str(uuid.uuid4())
        schema = "snap_" + uuid.uuid4().hex[:12]
        with psycopg.connect(url) as conn:
            try:
                conn.execute(f'CREATE SCHEMA "{schema}"')
                conn.execute(f'SET search_path TO "{schema}"')
                conn.execute("CREATE TABLE pending_changes (id uuid PRIMARY KEY)")
                ensure_version_schema(conn)
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO kb_version (
                            id, version_number, snapshot_version_id, kind, source, source_record_id
                        ) VALUES (%s, 1, %s, 'baseline', 'baseline', 'kb')
                        """,
                        (physical, physical),
                    )
                    cur.execute(
                        """
                        INSERT INTO kb_version (
                            id, version_number, parent_version_id, snapshot_version_id,
                            kind, source, source_record_id
                        ) VALUES (%s, 2, %s, %s, 'publication', 'cpic', 'snapshot-it')
                        """,
                        (logical, physical, physical),
                    )
                    cur.execute(
                        """
                        INSERT INTO kb_snapshot_entity (version_id, entity_type, entity_id, payload)
                        VALUES
                            (%s, 'group', '1', %s::jsonb),
                            (%s, 'gene', '1', %s::jsonb),
                            (%s, 'group', '1', %s::jsonb),
                            (%s, 'gene', '1', %s::jsonb)
                        """,
                        (
                            physical,
                            '{"id": 1, "ord": 0, "group_name": "Physical", "source_file": "test", "intro": "", "interactions": []}',
                            physical,
                            '{"id": 1, "group_id": 1, "ord": 0, "gene_num": 1, "gene_name": "SNAPGENE", "header": "SNAPGENE", "intro": ""}',
                            logical,
                            '{"id": 1, "ord": 0, "group_name": "Decoy", "source_file": "test", "intro": "", "interactions": []}',
                            logical,
                            '{"id": 1, "group_id": 1, "ord": 0, "gene_num": 1, "gene_name": "DECOYGENE", "header": "DECOYGENE", "intro": ""}',
                        ),
                    )
                conn.commit()
                base = load_base_for_version(conn, logical)
            finally:
                conn.rollback()
                conn.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
                conn.commit()
        self.assertEqual(base[0]["genes"][0]["header"], "SNAPGENE")
        self.assertNotIn("DECOYGENE", repr(base))
