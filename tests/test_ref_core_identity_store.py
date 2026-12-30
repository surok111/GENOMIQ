"""PostgreSQL integration tests for TIM-69 identity persistence."""

from datetime import datetime, timezone
import sys
import unittest
import uuid
from pathlib import Path
from urllib.parse import urlparse, urlunparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tests.postgres_isolation import database_identity, test_database_url
from genomic_domain import (
    GenomicObject, ObjectRepresentation, ObjectType, ReferenceContext,
    SequenceEdit, SNVRepresentation,
)
from ref_core_schema.identity import canonical_identity
from ref_core_schema.identity_store import (
    CanonicalDigestCollision, ExternalCrossReference, add_external_cross_reference,
    find_external_cross_references, get_representation_history,
    lookup_canonical_identity, persist_canonical_identity,
)
from ref_core_schema.migrate import upgrade
from ref_core_schema.registry import register_object


class CanonicalIdentityPersistenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.admin_url = test_database_url()
        host, port, database = database_identity(cls.admin_url)
        if host != "loopback" or port == "5432" or database == "postgres":
            raise AssertionError("TIM-69 tests require a dedicated loopback test server")
        cls.name = "genomiq_identity_" + uuid.uuid4().hex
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

    def _representation(self, object_id, *, start0=100, representation_id=None,
                        supersedes=None, valid_from=None):
        now = valid_from or datetime(2026, 12, 31, tzinfo=timezone.utc)
        return ObjectRepresentation(
            id=representation_id or uuid.uuid4(),
            object_id=object_id,
            representation_type="sequence_edit",
            schema_version="1",
            payload=SNVRepresentation(
                SequenceEdit("NC_000001", start0, "A", "G", "11")
            ),
            reference_context=ReferenceContext(
                assembly_accession="GCF_000001405.40",
                sequence_accession="NC_000001",
                sequence_version="11",
            ),
            valid_from=now,
            supersedes_representation_id=supersedes,
            created_at=now,
        )

    def test_canonical_identity_persists_idempotently_and_lookup_is_exact(self):
        import psycopg

        object_id = uuid.uuid4()
        rep = self._representation(object_id)
        identity = canonical_identity(rep)
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            register_object(conn, GenomicObject(object_id, ObjectType.SNV, (rep,)))
            first = persist_canonical_identity(conn, rep, identity)
            second = persist_canonical_identity(conn, rep, identity)
            self.assertEqual(first, second)
            result = lookup_canonical_identity(conn, identity)
            self.assertEqual(result.status.value, "EXACT")
            self.assertEqual(result.object_ids, (object_id,))

    def test_same_external_identifier_can_remain_ambiguous_across_objects(self):
        import psycopg

        first_object, second_object = uuid.uuid4(), uuid.uuid4()
        first_rep = self._representation(first_object)
        second_rep = self._representation(second_object)
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            register_object(conn, GenomicObject(first_object, ObjectType.SNV, (first_rep,)))
            register_object(conn, GenomicObject(second_object, ObjectType.SNV, (second_rep,)))
            add_external_cross_reference(conn, ExternalCrossReference(
                uuid.uuid4(), first_object, "dbSNP", "rs123", "rs123", "release-1", "CONFIRMED"
            ))
            add_external_cross_reference(conn, ExternalCrossReference(
                uuid.uuid4(), second_object, "dbSNP", "rs123", "rs123", "release-1", "AMBIGUOUS"
            ))
            found = find_external_cross_references(conn, "dbSNP", "rs123", "release-1")
            self.assertEqual(len(found), 2)
            self.assertEqual({item["object_id"] for item in found}, {first_object, second_object})

    def test_representation_history_retains_supersession_chain(self):
        import psycopg

        object_id = uuid.uuid4()
        first = self._representation(object_id, start0=100)
        second = self._representation(
            object_id, start0=101, supersedes=first.id,
            valid_from=datetime(2026, 12, 31, 0, 1, tzinfo=timezone.utc),
        )
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            register_object(conn, GenomicObject(object_id, ObjectType.SNV, (first, second)))
            history = get_representation_history(conn, object_id)
            self.assertEqual(len(history), 2)
            self.assertIsNone(history[0]["supersedes_representation_id"])
            self.assertEqual(history[1]["supersedes_representation_id"], first.id)

    def test_lookup_detects_digest_key_with_different_canonical_bytes(self):
        import psycopg

        object_id = uuid.uuid4()
        rep = self._representation(object_id)
        other_rep = self._representation(object_id, start0=101)
        identity = canonical_identity(rep)
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            register_object(conn, GenomicObject(object_id, ObjectType.SNV, (rep, other_rep)))
            conn.execute(
                "INSERT INTO ref_core.canonical_identity("
                "identity_id, representation_id, object_id, object_type, profile_id, "
                "canonical_key, canonical_bytes) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (uuid.uuid4(), other_rep.id, object_id, identity.object_type, identity.profile,
                 identity.key, b'{"deliberately":"different"}\n'),
            )
            with self.assertRaises(CanonicalDigestCollision):
                lookup_canonical_identity(conn, identity)

    def test_same_canonical_identity_across_objects_is_ambiguous(self):
        import psycopg

        first_object, second_object = uuid.uuid4(), uuid.uuid4()
        first_rep = self._representation(first_object)
        second_rep = self._representation(second_object)
        identity = canonical_identity(first_rep)
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            register_object(conn, GenomicObject(first_object, ObjectType.SNV, (first_rep,)))
            register_object(conn, GenomicObject(second_object, ObjectType.SNV, (second_rep,)))
            persist_canonical_identity(conn, first_rep, identity)
            persist_canonical_identity(conn, second_rep, canonical_identity(second_rep))
            result = lookup_canonical_identity(conn, identity)
            self.assertEqual(result.status.value, "AMBIGUOUS")
            self.assertEqual(set(result.object_ids), {first_object, second_object})

    def test_concurrent_idempotent_registration_returns_one_identity_id(self):
        from concurrent.futures import ThreadPoolExecutor
        import psycopg

        object_id = uuid.uuid4()
        rep = self._representation(object_id)
        identity = canonical_identity(rep)
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            register_object(conn, GenomicObject(object_id, ObjectType.SNV, (rep,)))

        def persist_once(_):
            with psycopg.connect(self.url) as conn:
                return persist_canonical_identity(conn, rep, identity)

        with ThreadPoolExecutor(max_workers=2) as pool:
            first, second = pool.map(persist_once, range(2))
        self.assertEqual(first, second)
        with psycopg.connect(self.url) as conn:
            count = conn.execute(
                "SELECT count(*) FROM ref_core.canonical_identity WHERE representation_id = %s",
                (rep.id,),
            ).fetchone()[0]
            self.assertEqual(count, 1)

    def test_representation_history_is_append_only(self):
        import psycopg

        object_id = uuid.uuid4()
        rep = self._representation(object_id)
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            register_object(conn, GenomicObject(object_id, ObjectType.SNV, (rep,)))
            with self.assertRaises(psycopg.errors.ObjectNotInPrerequisiteState):
                conn.execute(
                    "UPDATE ref_core.object_representation SET valid_from = valid_from "
                    "WHERE representation_id = %s",
                    (rep.id,),
                )


    def test_identity_and_cross_reference_records_are_append_only(self):
        import psycopg

        object_id = uuid.uuid4()
        rep = self._representation(object_id)
        identity = canonical_identity(rep)
        reference = ExternalCrossReference(
            uuid.uuid4(), object_id, "dbSNP", "rs-immutable", "rs-immutable",
            "release-1", "CONFIRMED",
        )
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            register_object(conn, GenomicObject(object_id, ObjectType.SNV, (rep,)))
            identity_id = persist_canonical_identity(conn, rep, identity)
            add_external_cross_reference(conn, reference)
            # Each expected database error needs its own savepoint: PostgreSQL
            # marks the current transaction failed after a statement error.
            with conn.transaction():
                with self.assertRaises(psycopg.errors.ObjectNotInPrerequisiteState):
                    conn.execute(
                        "UPDATE ref_core.canonical_identity SET canonical_key = canonical_key "
                        "WHERE identity_id = %s", (identity_id,),
                    )
            with conn.transaction():
                with self.assertRaises(psycopg.errors.ObjectNotInPrerequisiteState):
                    conn.execute(
                        "DELETE FROM ref_core.external_cross_reference WHERE cross_reference_id = %s",
                        (reference.cross_reference_id,),
                    )


if __name__ == "__main__":
    unittest.main()
