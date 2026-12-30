"""PostgreSQL 16 integration tests for the additive reference-core registry."""

import sys
import unittest
import uuid
from pathlib import Path
from urllib.parse import urlparse, urlunparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tests.postgres_isolation import database_identity, test_database_url
from ref_core_schema.migrate import head_version, status, upgrade


class ReferenceCoreMigrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.admin_url = test_database_url()
        host, port, database = database_identity(cls.admin_url)
        if host != "loopback" or port == "5432" or database == "postgres":
            raise AssertionError("Reference-core tests require a dedicated loopback test server")
        cls.name = "genomiq_refcore_" + uuid.uuid4().hex
        cls.url = urlunparse(urlparse(cls.admin_url)._replace(path="/" + cls.name))
        with psycopg.connect(cls.admin_url, autocommit=True) as admin:
            admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(cls.name)))

        def cleanup():
            with psycopg.connect(cls.admin_url, autocommit=True) as admin:
                admin.execute(sql.SQL("DROP DATABASE IF EXISTS {}").format(sql.Identifier(cls.name)))

        cls.addClassCleanup(cleanup)

    def setUp(self):
        import psycopg
        from psycopg import sql

        with psycopg.connect(self.admin_url, autocommit=True) as admin:
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(self.name)))
            admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(self.name)))

    def test_migration_is_additive_repeatable_and_complete(self):
        import psycopg

        with psycopg.connect(self.url) as conn:
            self.assertEqual(upgrade(conn), ["0001_object_registry", "0002_canonical_identity_and_cross_references", "0003_annotation_items", "0004_ingestion_staging", "0005_assertions_evidence"])
            self.assertEqual(upgrade(conn), [])
            self.assertEqual(status(conn)["head"], head_version())
            types = {
                row[0]
                for row in conn.execute("SELECT object_type FROM ref_core.object_type").fetchall()
            }
            self.assertEqual(types, {
                "SNV", "SMALL_INDEL", "MNV", "SV", "CNV", "REPEAT_EXPANSION",
                "HAPLOTYPE", "GENE", "GENOMIC_REGION", "TRANSCRIPT", "PROTEIN",
            })
            tables = {
                row[0]
                for row in conn.execute("""
                    SELECT table_name FROM information_schema.tables
                    WHERE table_schema = 'ref_core'
                """).fetchall()
            }
            self.assertTrue({
                "genomic_object", "object_representation", "object_relationship",
                "object_alias", "sequence_edit_representation", "sv_representation",
                "sv_breakend", "cnv_representation", "repeat_expansion_representation",
                "haplotype_representation", "haplotype_component", "gene_representation",
                "genomic_region_representation", "transcript_representation",
                "protein_representation", "canonical_identity", "external_cross_reference", "annotation_item",
                "ingestion_run", "staged_artifact", "staged_source_record", "source_context", "assertion", "evidence", "assertion_evidence", "assertion_relation",
            }.issubset(tables))

    def test_type_specific_foreign_key_rejects_mismatched_payload(self):
        import psycopg

        object_id, representation_id = uuid.uuid4(), uuid.uuid4()
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            conn.execute("""
                INSERT INTO ref_core.genomic_object(object_id, object_type)
                VALUES (%s, 'SNV')
            """, (object_id,))
            conn.execute("""
                INSERT INTO ref_core.object_representation(
                    representation_id, object_id, object_type, representation_type,
                    schema_version, payload_sha256, reference_context, valid_from
                ) VALUES (%s, %s, 'SNV', 'sequence_edit', '1', %s,
                          '{"sequence_accession":"NC_000001.11"}', now())
            """, (representation_id, object_id, "0" * 64))
            conn.execute("""
                INSERT INTO ref_core.sequence_edit_representation(
                    representation_id, object_type, sequence_accession,
                    start0, deleted_sequence, inserted_sequence
                ) VALUES (%s, 'SNV', 'NC_000001.11', 0, 'A', 'G')
            """, (representation_id,))
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                with conn.transaction():
                    conn.execute("""
                        INSERT INTO ref_core.gene_representation(representation_id, accession)
                        VALUES (%s, 'HGNC:1100')
                    """, (representation_id,))

    def test_sequence_edit_and_numeric_checks_reject_invalid_values(self):
        import psycopg

        object_id, representation_id = uuid.uuid4(), uuid.uuid4()
        cnv_id, cnv_representation_id = uuid.uuid4(), uuid.uuid4()
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            conn.execute("""
                INSERT INTO ref_core.genomic_object(object_id, object_type)
                VALUES (%s, 'SNV'), (%s, 'CNV')
            """, (object_id, cnv_id))
            conn.execute("""
                INSERT INTO ref_core.object_representation(
                    representation_id, object_id, object_type, representation_type,
                    schema_version, payload_sha256, reference_context, valid_from
                ) VALUES (%s, %s, 'SNV', 'sequence_edit', '1', %s,
                          '{"sequence_accession":"NC_000001.11"}', now()),
                         (%s, %s, 'CNV', 'cnv', '1', %s,
                          '{"sequence_accession":"NC_000001.11"}', now())
            """, (representation_id, object_id, "0" * 64,
                  cnv_representation_id, cnv_id, "1" * 64))
            with self.assertRaises(psycopg.errors.CheckViolation):
                with conn.transaction():
                    conn.execute("""
                        INSERT INTO ref_core.sequence_edit_representation(
                            representation_id, object_type, sequence_accession,
                            start0, deleted_sequence, inserted_sequence
                        ) VALUES (%s, 'SNV', 'NC_000001.11', 0, 'AA', 'G')
                    """, (representation_id,))
            with self.assertRaises(psycopg.errors.CheckViolation):
                with conn.transaction():
                    conn.execute("""
                        INSERT INTO ref_core.cnv_representation(
                            representation_id, sequence_accession, start0, end0, copy_number
                        ) VALUES (%s, 'NC_000001.11', 0, 10, 'NaN'::double precision)
                    """, (cnv_representation_id,))
            conn.execute("""
                INSERT INTO ref_core.sequence_edit_representation(
                    representation_id, object_type, sequence_accession,
                    start0, deleted_sequence, inserted_sequence
                ) VALUES (%s, 'SNV', 'NC_000001.11', 0, 'A', 'G')
            """, (representation_id,))
            conn.execute("""
                INSERT INTO ref_core.cnv_representation(
                    representation_id, sequence_accession, start0, end0, copy_number
                ) VALUES (%s, 'NC_000001.11', 0, 10, 2.0)
            """, (cnv_representation_id,))

    def test_registry_write_is_transactional_and_idempotent(self):
        from datetime import datetime, timezone
        from genomic_domain import GenomicObject, ObjectRepresentation, ObjectType, ReferenceContext, SequenceEdit, SNVRepresentation
        from ref_core_schema.registry import RegistryConflict, get_object, register_object

        object_id, representation_id = uuid.uuid4(), uuid.uuid4()
        now = datetime(2026, 12, 31, tzinfo=timezone.utc)
        reference = ReferenceContext(sequence_accession="NC_000001.11", sequence_version="11")
        rep = ObjectRepresentation(
            id=representation_id, object_id=object_id, representation_type="sequence_edit",
            schema_version="1", payload=SNVRepresentation(SequenceEdit("NC_000001.11", 10, "A", "G", "11")),
            reference_context=reference, valid_from=now, created_at=now,
        )
        obj = GenomicObject(object_id, ObjectType.SNV, (rep,), created_at=now)
        import psycopg

        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            register_object(conn, obj)
            register_object(conn, obj)
            stored = get_object(conn, object_id)
            self.assertEqual(stored["object_type"], "SNV")
            self.assertEqual(len(stored["representations"]), 1)
            self.assertEqual(stored["representations"][0]["payload"]["deleted_sequence"], "A")
            conflicting = ObjectRepresentation(
                id=representation_id, object_id=object_id, representation_type="sequence_edit",
                schema_version="1", payload=SNVRepresentation(SequenceEdit("NC_000001.11", 10, "A", "T", "11")),
                reference_context=reference, valid_from=now, created_at=now,
            )
            with self.assertRaises(RegistryConflict):
                register_object(conn, GenomicObject(object_id, ObjectType.SNV, (conflicting,), created_at=now))

    def test_haplotype_registration_rolls_back_all_partial_writes(self):
        import psycopg
        from datetime import datetime, timezone
        from genomic_domain import (
            GenomicObject, HaplotypeRepresentation, ObjectRepresentation,
            ObjectType, PhaseStatus,
        )
        from ref_core_schema.registry import RegistryConflict, register_object

        object_id, representation_id = uuid.uuid4(), uuid.uuid4()
        existing_component_id, missing_component_id = uuid.uuid4(), uuid.uuid4()
        now = datetime(2026, 12, 31, tzinfo=timezone.utc)

        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            conn.execute(
                "INSERT INTO ref_core.genomic_object(object_id, object_type) VALUES (%s, 'SNV')",
                (existing_component_id,),
            )
            haplotype = GenomicObject(
                object_id,
                ObjectType.HAPLOTYPE,
                (ObjectRepresentation(
                    id=representation_id,
                    object_id=object_id,
                    representation_type="haplotype",
                    schema_version="1",
                    payload=HaplotypeRepresentation(
                        (existing_component_id, missing_component_id),
                        PhaseStatus.PHASED,
                    ),
                    valid_from=now,
                    created_at=now,
                ),),
                created_at=now,
            )

            with self.assertRaisesRegex(RegistryConflict, "haplotype_component_not_registered"):
                register_object(conn, haplotype)

            self.assertEqual(
                conn.execute(
                    "SELECT count(*) FROM ref_core.genomic_object WHERE object_id = %s",
                    (object_id,),
                ).fetchone()[0],
                0,
            )
            self.assertEqual(
                conn.execute(
                    "SELECT count(*) FROM ref_core.object_representation WHERE representation_id = %s",
                    (representation_id,),
                ).fetchone()[0],
                0,
            )
            self.assertEqual(
                conn.execute(
                    "SELECT count(*) FROM ref_core.haplotype_representation WHERE representation_id = %s",
                    (representation_id,),
                ).fetchone()[0],
                0,
            )
            self.assertEqual(
                conn.execute(
                    "SELECT count(*) FROM ref_core.haplotype_component WHERE representation_id = %s",
                    (representation_id,),
                ).fetchone()[0],
                0,
            )

    def test_incomplete_representation_is_rejected_at_commit(self):
        import psycopg

        object_id, representation_id = uuid.uuid4(), uuid.uuid4()
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            with self.assertRaises(psycopg.errors.CheckViolation):
                with conn.transaction():
                    conn.execute(
                        "INSERT INTO ref_core.genomic_object(object_id, object_type) VALUES (%s, 'SNV')",
                        (object_id,),
                    )
                    conn.execute("""
                        INSERT INTO ref_core.object_representation(
                            representation_id, object_id, object_type, representation_type,
                            schema_version, payload_sha256, valid_from
                        ) VALUES (%s, %s, 'SNV', 'sequence_edit', '1', %s, now())
                    """, (representation_id, object_id, "a" * 64))

    def test_typed_representation_payload_is_append_only(self):
        import psycopg
        from datetime import datetime, timezone
        from genomic_domain import GenomicObject, ObjectRepresentation, ObjectType, ReferenceContext, SequenceEdit, SNVRepresentation
        from ref_core_schema.registry import register_object

        object_id, representation_id = uuid.uuid4(), uuid.uuid4()
        now = datetime(2026, 12, 31, tzinfo=timezone.utc)
        reference = ReferenceContext(sequence_accession="NC_000001.11", sequence_version="11")
        rep = ObjectRepresentation(
            id=representation_id, object_id=object_id, representation_type="sequence_edit",
            schema_version="1", payload=SNVRepresentation(SequenceEdit("NC_000001.11", 10, "A", "G", "11")),
            reference_context=reference, valid_from=now, created_at=now,
        )
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            register_object(conn, GenomicObject(object_id, ObjectType.SNV, (rep,), created_at=now))
            with self.assertRaises(psycopg.errors.ObjectNotInPrerequisiteState):
                with conn.transaction():
                    conn.execute(
                        "UPDATE ref_core.sequence_edit_representation SET inserted_sequence = 'T' "
                        "WHERE representation_id = %s",
                        (representation_id,),
                    )

    def test_relationship_rule_rejects_invalid_direction(self):
        import psycopg

        subject_id, object_id = uuid.uuid4(), uuid.uuid4()
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            conn.execute("""
                INSERT INTO ref_core.genomic_object(object_id, object_type)
                VALUES (%s, 'GENE'), (%s, 'TRANSCRIPT')
            """, (subject_id, object_id))
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                with conn.transaction():
                    conn.execute("""
                        INSERT INTO ref_core.object_relationship(
                            relationship_id, subject_object_id, subject_type, predicate,
                            object_object_id, object_type, valid_from
                        ) VALUES (%s, %s, 'GENE', 'TRANSCRIPT_OF', %s, 'TRANSCRIPT', now())
                    """, (uuid.uuid4(), subject_id, object_id))


if __name__ == "__main__":
    unittest.main()
