"""P5-01 evidence for the existing schema, using an isolated PostgreSQL database.

No v2 persistence is implied by these tests. The database name is generated here;
the admin database is never dropped or migrated.
"""

import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from urllib.parse import urlparse, urlunparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tests.postgres_isolation import database_identity, test_database_url
from wes_wgs_ingest.execute import run_parser, select_sealed_extraction
from wes_wgs_ingest.extract import publish_extraction
from wes_wgs_ingest.parse import CONTRACT_VERSION, ParseSession
from wes_wgs_ingest.projection import field_definitions, project_alleles, project_fields, snapshot_record
from wes_wgs_schema.migrate import head_version, list_migrations, status, upgrade
from wes_wgs_schema.repository import insert_analysis, insert_analysis_source, insert_subject


class ForwardSchemaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.admin_url = test_database_url()
        host, port, database = database_identity(cls.admin_url)
        if host != "loopback" or port == "5432" or database == "postgres":
            raise AssertionError("P5-01 tests require a dedicated loopback test server")
        cls.name = "genomiq_p501_" + uuid.uuid4().hex
        cls.url = urlunparse(urlparse(cls.admin_url)._replace(path="/" + cls.name))
        with psycopg.connect(cls.admin_url, autocommit=True) as admin:
            admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(cls.name)))

        def cleanup():
            with psycopg.connect(cls.admin_url, autocommit=True) as admin:
                admin.execute(sql.SQL("DROP DATABASE IF EXISTS {}").format(sql.Identifier(cls.name)))

        cls.addClassCleanup(cleanup)

    def setUp(self):
        import psycopg

        # Recreate only the unique database owned by this test class.
        from psycopg import sql
        with psycopg.connect(self.admin_url, autocommit=True) as admin:
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(self.name)))
            admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(self.name)))

    def test_clean_chain_and_upgrade_preserve_existing_rows(self):
        import psycopg

        migrations = list_migrations()
        previous = migrations[-2].version
        with psycopg.connect(self.url) as conn:
            self.assertIsNone(status(conn)["current"])
            self.assertEqual(upgrade(conn, target=previous), [m.version for m in migrations[:-1]])
            subject_id = str(uuid.uuid4())
            insert_subject(conn, subject_id)
            conn.commit()
            self.assertEqual(upgrade(conn), [head_version()])
            self.assertEqual(upgrade(conn), [])
            self.assertEqual(status(conn)["current"], head_version())
            self.assertEqual(conn.execute(
                "SELECT subject_id::text FROM wes_wgs.subject WHERE subject_id = %s",
                (subject_id,),
            ).fetchone(), (subject_id,))

    def test_schema_places_interpretation_on_execution_and_enforces_lineage(self):
        import psycopg

        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            columns = set(conn.execute("""
                SELECT table_name, column_name FROM information_schema.columns
                WHERE table_schema = 'wes_wgs'
            """).fetchall())
            for name in ("record_state", "gt_key_disposition", "genotype_state", "genotype_text"):
                self.assertNotIn(("source_record", name), columns)
                self.assertIn(("parser_record_interpretation", name), columns)
            self.assertNotIn(("source_allele", "allele_state"), columns)
            self.assertIn(("parser_allele_interpretation", "allele_state"), columns)
            constraints = conn.execute("""
                SELECT conname, contype FROM pg_constraint
                WHERE conrelid = 'wes_wgs.parser_allele_interpretation'::regclass
            """).fetchall()
            self.assertGreaterEqual(sum(kind == "f" for _, kind in constraints), 4)
            self.assertTrue(any(kind == "p" for _, kind in constraints))
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                with conn.transaction():
                    conn.execute("""
                        INSERT INTO wes_wgs.analysis_source (analysis_id, source_artifact_id)
                        VALUES (%s, %s)
                    """, (str(uuid.uuid4()), str(uuid.uuid4())))

    def test_legacy_variant_tuple_cannot_distinguish_release_revisions(self):
        import psycopg

        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            # The legacy tuple has no release or sequence digest. The insert
            # is rolled back because it has no provenance link.
            statement = """
                INSERT INTO wes_wgs.normalized_variant
                (normalized_variant_id, reference_build, contig, position, ref_allele, alt_allele)
                VALUES (%s, 'GRCh38', 'chr1', 2, 'C', 'G')
            """
            conn.execute(statement, (str(uuid.uuid4()),))
            with self.assertRaises(psycopg.errors.UniqueViolation):
                with conn.transaction():
                    conn.execute(statement, (str(uuid.uuid4()),))
            conn.rollback()

    def test_source_and_projection_round_trip(self):
        import psycopg

        header = (
            "##fileformat=VCFv4.2\n##reference=GRCh38\n"
            '##INFO=<ID=AF,Number=A,Type=Float,Description="Frequency">\n'
            '##INFO=<ID=AR,Number=R,Type=Integer,Description="Counts">\n'
            '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">\n'
            '##FORMAT=<ID=AD,Number=R,Type=Integer,Description="Depth">\n'
            '##FORMAT=<ID=PL,Number=G,Type=Integer,Description="Likelihood">\n'
            '##FORMAT=<ID=GQ,Number=1,Type=Integer,Description="Quality">\n'
            "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tS\n"
        )
        row = "chr1\t2\t.\tA\tC,G\t.\tPASS\tAF=0.1,0.2;AR=10,4,6\tGT:AD:PL:GQ\t1|2:10,4,6:0,1,2,3,4,5:30"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "synthetic.vcf"
            path.write_text(header + row + "\n", encoding="utf-8")
            with psycopg.connect(self.url) as conn:
                upgrade(conn)
                with conn.transaction():
                    extraction = publish_extraction(conn, path)
                    subject_id, analysis_id = str(uuid.uuid4()), str(uuid.uuid4())
                    insert_subject(conn, subject_id)
                    insert_analysis(conn, analysis_id, subject_id, contract_version=CONTRACT_VERSION,
                                    germline_assertion="true")
                    insert_analysis_source(conn, analysis_id, extraction.source_artifact_id)
                    select_sealed_extraction(conn, analysis_id, extraction.source_extraction_id)
                    execution = run_parser(conn, analysis_id, path)
                    stored = conn.execute("""
                        SELECT r.source_record_id::text, r.retained_line, r.alt_text,
                               r.info_text, r.format_text, r.sample_text,
                               i.genotype_text, i.genotype_state
                        FROM wes_wgs.source_record r
                        JOIN wes_wgs.parser_record_interpretation i USING (source_record_id)
                        WHERE i.parser_execution_id = %s
                    """, (execution.parser_execution_id,)).fetchone()
                    self.assertEqual(stored[1:], (row, "C,G", "AF=0.1,0.2;AR=10,4,6",
                                                  "GT:AD:PL:GQ", "1|2:10,4,6:0,1,2,3,4,5:30",
                                                  "1|2", "PRESENT"))
                    self.assertEqual(conn.execute("""
                        SELECT alt_index, alt_token FROM wes_wgs.source_allele
                        WHERE source_record_id = %s ORDER BY alt_index
                    """, (stored[0],)).fetchall(), [(1, "C"), (2, "G")])
            # Reconstruct views using the retained source and the original header.
            reconstructed = Path(directory) / "from_database.vcf"
            reconstructed.write_text(header + stored[1] + "\n", encoding="utf-8")
            session = ParseSession(reconstructed, germline="true")
            try:
                records = list(session.records())
                definitions = field_definitions(session.header.field_lines)
                source = snapshot_record(records[0], record_id=stored[0], definitions=definitions)
            finally:
                session.close()
            first, second = project_alleles(source)
            self.assertEqual(first.genotype.biallelic_display(allow_lossy=True), ("1|.", True))
            self.assertEqual(second.genotype.biallelic_display(allow_lossy=True), (".|1", True))
            fields = {(f.namespace, f.name): f for f in project_fields(second)}
            self.assertEqual(fields["INFO", "AF"].values, ("0.2",))
            self.assertEqual(fields["INFO", "AR"].values, ("10", "6"))
            self.assertEqual(fields["FORMAT", "AD"].values, ("10", "6"))
            self.assertEqual(fields["FORMAT", "PL"].raw, "0,1,2,3,4,5")
            self.assertEqual(fields["FORMAT", "GQ"].raw, "30")

    def test_extraction_rollback_does_not_publish_partial_source(self):
        import psycopg

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "synthetic.vcf"
            path.write_text("##fileformat=VCFv4.2\n##reference=GRCh38\n"
                            "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n"
                            "chr1\t2\t.\tA\tC\t.\tPASS\t.\n", encoding="utf-8")
            with psycopg.connect(self.url) as conn:
                upgrade(conn)
                def interrupt(_):
                    raise RuntimeError("interrupted")
                with conn.transaction():
                    with self.assertRaisesRegex(RuntimeError, "interrupted"):
                        publish_extraction(conn, path, after_records=interrupt)
                    self.assertEqual(conn.execute(
                        "SELECT count(*) FROM wes_wgs.source_record"
                    ).fetchone()[0], 0)
                    self.assertEqual(conn.execute(
                        "SELECT count(*) FROM wes_wgs.source_extraction"
                    ).fetchone()[0], 0)
