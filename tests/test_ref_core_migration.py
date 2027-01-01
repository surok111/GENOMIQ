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
            self.assertEqual(upgrade(conn), ["0001_object_registry", "0002_canonical_identity_and_cross_references", "0003_annotation_items", "0004_ingestion_staging", "0005_assertions_evidence", "0006_releases_and_run_manifests", "0007_provenance_and_rights_guards"])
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
                "ingestion_run", "staged_artifact", "staged_source_record", "source_context", "assertion", "evidence", "assertion_evidence", "assertion_relation", "reference_release", "reference_release_member", "reference_release_validation", "rights_assessment", "rights_assessment_revocation", "run_manifest", "run_input", "run_output", "run_status_event",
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


    def test_assertion_evidence_and_provenance_are_append_only(self):
        import psycopg
        from datetime import datetime, timezone
        from ref_core_schema.assertion_domain import (
            Assertion, AssertionApplicability, AssertionKind, AssertionValueState,
            Evidence, EvidenceAvailability, EvidenceLink, EvidenceRelation,
            EvidenceType, SourceContext,
        )
        from ref_core_schema.assertion_store import (
            get_assertion_provenance, link_evidence, persist_assertion,
            persist_evidence, persist_source_context,
        )

        now = datetime(2026, 12, 31, tzinfo=timezone.utc)
        object_id, run_id, artifact_id, record_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            conn.execute("INSERT INTO ref_core.genomic_object(object_id,object_type) VALUES (%s,'SNV')", (object_id,))
            conn.execute("""INSERT INTO ref_core.ingestion_run(
                run_id,dataset_id,release_id,rights_assessment_id,rights_policy_version,
                adapter_name,adapter_version,requested_by,purpose,status
            ) VALUES (%s,%s,%s,%s,'rights-v1','adapter','1','test','research','CREATED')""",
                (run_id,uuid.uuid4(),uuid.uuid4(),uuid.uuid4()))
            conn.execute("""INSERT INTO ref_core.staged_artifact(
                artifact_id,run_id,source_uri,media_type,byte_size,sha256,retrieved_at
            ) VALUES (%s,%s,'https://source.test/a','application/json',2,%s,%s)""",
                (artifact_id,run_id,"a"*64,now))
            conn.execute("""INSERT INTO ref_core.staged_source_record(
                record_id,run_id,artifact_id,source_namespace,source_identifier,ordinal,payload,payload_sha256
            ) VALUES (%s,%s,%s,'provider','record-1',1,'{"value":"x"}',%s)""",
                (record_id,run_id,artifact_id,"b"*64))
            context = SourceContext(
                ingestion_run_id=run_id,artifact_id=artifact_id,staged_record_id=record_id,
                rights_assessment_id=uuid.uuid4(),rights_policy_version="rights-v1",
                provider="provider",dataset_release="release-1",adapter_name="adapter",
                adapter_version="1",artifact_sha256="a"*64,artifact_uri="https://source.test/a",
                source_namespace="provider",source_identifier="record-1",
                record_payload_sha256="b"*64,parser_version="parser-1",captured_at=now,
            )
            persist_source_context(conn,context)
            assertion = Assertion(
                "provider:research-claim@1",AssertionKind.SOURCE_ASSERTION,
                AssertionApplicability.APPLICABLE,AssertionValueState.PRESENT,
                {"value":"x"},"test",object_id=object_id,
                source_context_id=context.context_id,created_at=now,
            )
            persist_assertion(conn,assertion)
            evidence = Evidence(
                EvidenceType.SOURCE_RECORD,EvidenceAvailability.STORED,
                "application/json","test",content_sha256="c"*64,
                payload={"value":"x"},source_context_id=context.context_id,captured_at=now,
            )
            persist_evidence(conn,evidence)
            link_evidence(conn,EvidenceLink(assertion.assertion_id,evidence.evidence_id,EvidenceRelation.SUPPORTS))
            result = get_assertion_provenance(conn,assertion.assertion_id)
            self.assertEqual(result["assertion"]["kind"],"SOURCE_ASSERTION")
            self.assertEqual(result["source_context"]["source_identifier"],"record-1")
            self.assertEqual(result["evidence"][0]["relation"],"SUPPORTS")
            with self.assertRaises(psycopg.errors.ObjectNotInPrerequisiteState):
                with conn.transaction():
                    conn.execute("UPDATE ref_core.assertion SET created_by='changed' WHERE assertion_id=%s",(assertion.assertion_id,))
            self.assertEqual(len(__import__("ref_core_schema.assertion_store",fromlist=["list_assertions_for_object"]).list_assertions_for_object(conn,object_id)),1)

    def test_release_publication_and_run_history_are_immutable_and_queryable(self):
        import psycopg
        from datetime import datetime, timezone
        from ref_core_schema.release_domain import ReferenceRelease, ReleaseMember, ReleaseStatus, RunManifest, RunInput, RunOutput, RunStatus
        from ref_core_schema.release_store import (
            create_reference_release, add_release_member, record_release_validation,
            transition_reference_release, create_run_manifest, add_run_input,
            add_run_output, transition_run, get_reference_release, get_run, compare_runs,
        )
        now=datetime(2026,12,31,tzinfo=timezone.utc)
        release=ReferenceRelease("human-reference","v1","research","test",created_at=now)
        assessment_id=uuid.uuid4()
        member=ReleaseMember("ARTIFACT",uuid.uuid4(),"a"*64,12,assessment_id,"rights-v1","VERIFIED",1)
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            conn.execute("""INSERT INTO ref_core.rights_assessment(
                rights_assessment_id,artifact_sha256,policy_version,purpose,decision,assessed_by,assessed_at
            ) VALUES (%s,%s,'rights-v1','research','PERMITTED','test',%s)""",
                (assessment_id,"a"*64,now))
            create_reference_release(conn,release)
            add_release_member(conn,release.release_id,member)
            transition_reference_release(conn,release.release_id,ReleaseStatus.VALIDATING)
            record_release_validation(conn,release.release_id,ruleset_version="release-check-v1",outcome="PASSED",report={"checks":1},validated_by="test",validated_at=now)
            transition_reference_release(conn,release.release_id,ReleaseStatus.VALIDATED)
            transition_reference_release(conn,release.release_id,ReleaseStatus.PUBLISHED)
            self.assertEqual(get_reference_release(conn,release.release_id)["release"]["status"],"PUBLISHED")
            with self.assertRaises(psycopg.errors.ObjectNotInPrerequisiteState):
                with conn.transaction():
                    conn.execute("UPDATE ref_core.reference_release_member SET rights_status='REVOKED' WHERE member_id=%s",(member.member_id,))
            run=RunManifest("ANNOTATE","genomiq","1.0","b"*64,{"profile":"research"},"test",reference_release_id=release.release_id,created_at=now)
            create_run_manifest(conn,run)
            input_item=RunInput("OBJECT",uuid.uuid4(),"c"*64,1)
            output_item=RunOutput("ANNOTATION",uuid.uuid4(),"d"*64,1)
            add_run_input(conn,run.run_id,input_item)
            transition_run(conn,run.run_id,RunStatus.VALIDATING)
            transition_run(conn,run.run_id,RunStatus.READY)
            transition_run(conn,run.run_id,RunStatus.RUNNING)
            add_run_output(conn,run.run_id,output_item)
            transition_run(conn,run.run_id,RunStatus.SUCCEEDED)
            stored=get_run(conn,run.run_id)
            self.assertEqual(stored["manifest"]["status"],"SUCCEEDED")
            self.assertEqual(len(stored["inputs"]),1)
            self.assertEqual(len(stored["outputs"]),1)
            self.assertEqual(len(stored["events"]),4)
            self.assertEqual(compare_runs(conn,run.run_id,run.run_id)["status"],"EXACT_MATCH")
            with self.assertRaises(psycopg.errors.ObjectNotInPrerequisiteState):
                with conn.transaction():
                    conn.execute("UPDATE ref_core.run_manifest SET status='FAILED' WHERE run_id=%s",(run.run_id,))
            with self.assertRaises(psycopg.errors.ObjectNotInPrerequisiteState):
                with conn.transaction():
                    conn.execute("INSERT INTO ref_core.run_output(output_record_id,run_id,output_kind,output_ref_id,content_sha256,ordinal) VALUES (%s,%s,'ANNOTATION',%s,%s,2)",(uuid.uuid4(),run.run_id,uuid.uuid4(),"e"*64))


    def test_source_context_rejects_record_from_another_run_or_artifact(self):
        import psycopg
        from datetime import datetime, timezone

        now = datetime(2026, 12, 31, tzinfo=timezone.utc)
        run_a, run_b = uuid.uuid4(), uuid.uuid4()
        artifact_a, artifact_b, record_b = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            for run_id in (run_a, run_b):
                conn.execute("""INSERT INTO ref_core.ingestion_run(
                    run_id,dataset_id,release_id,rights_assessment_id,rights_policy_version,
                    adapter_name,adapter_version,requested_by,purpose
                ) VALUES (%s,%s,%s,%s,'rights-v1','adapter','1','test','research')""",
                    (run_id,uuid.uuid4(),uuid.uuid4(),uuid.uuid4()))
            conn.execute("""INSERT INTO ref_core.staged_artifact(
                artifact_id,run_id,source_uri,media_type,byte_size,sha256,retrieved_at
            ) VALUES (%s,%s,'https://source.test/a','application/json',1,%s,%s),
                     (%s,%s,'https://source.test/b','application/json',1,%s,%s)""",
                (artifact_a,run_a,"a"*64,now,artifact_b,run_b,"b"*64,now))
            conn.execute("""INSERT INTO ref_core.staged_source_record(
                record_id,run_id,artifact_id,source_namespace,source_identifier,ordinal,payload,payload_sha256
            ) VALUES (%s,%s,%s,'provider','record-b',1,'{"value":"b"}',%s)""",
                (record_b,run_b,artifact_b,"c"*64))
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                with conn.transaction():
                    conn.execute("""INSERT INTO ref_core.source_context(
                        context_id,ingestion_run_id,artifact_id,staged_record_id,
                        rights_assessment_id,rights_policy_version,provider,dataset_release,
                        adapter_name,adapter_version,artifact_sha256,artifact_uri,
                        source_namespace,source_identifier,record_payload_sha256,parser_version,
                        rights_status,captured_at
                    ) VALUES (%s,%s,%s,%s,%s,'rights-v1','provider','release-1',
                        'adapter','1',%s,'https://source.test/a','provider','record-b',%s,
                        'parser-1','VERIFIED',%s)""",
                        (uuid.uuid4(),run_a,artifact_a,record_b,uuid.uuid4(),"a"*64,"c"*64,now))

    def test_release_publication_rejects_unknown_rights_assessment(self):
        import psycopg
        from datetime import datetime, timezone
        from ref_core_schema.release_domain import ReferenceRelease, ReleaseMember
        from ref_core_schema.release_store import create_reference_release, add_release_member

        now=datetime(2026,12,31,tzinfo=timezone.utc)
        release=ReferenceRelease("rights-unknown","v1","research","test",created_at=now)
        member=ReleaseMember("ARTIFACT",uuid.uuid4(),"a"*64,10,uuid.uuid4(),"rights-v1","VERIFIED",1)
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            create_reference_release(conn,release)
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                with conn.transaction():
                    add_release_member(conn,release.release_id,member)

    def test_release_publication_rejects_mismatched_or_revoked_rights(self):
        import psycopg
        from datetime import datetime, timezone
        from ref_core_schema.release_domain import ReferenceRelease, ReleaseMember, ReleaseStatus
        from ref_core_schema.release_store import (
            create_reference_release, add_release_member, record_release_validation,
            transition_reference_release,
        )

        now=datetime(2026,12,31,tzinfo=timezone.utc)
        cases=(
            ("wrong-artifact","b"*64,"rights-v1","research",False),
            ("wrong-policy","a"*64,"rights-v2","research",False),
            ("wrong-purpose","a"*64,"rights-v1","different-purpose",False),
            ("revoked","a"*64,"rights-v1","research",True),
        )
        with psycopg.connect(self.url) as conn:
            upgrade(conn)
            for label,digest,policy,purpose,revoked in cases:
                release=ReferenceRelease("rights-"+label,"v1","research","test",created_at=now)
                assessment_id=uuid.uuid4()
                member=ReleaseMember("ARTIFACT",uuid.uuid4(),"a"*64,10,assessment_id,"rights-v1","VERIFIED",1)
                create_reference_release(conn,release)
                conn.execute("""INSERT INTO ref_core.rights_assessment(
                    rights_assessment_id,artifact_sha256,policy_version,purpose,decision,assessed_by,assessed_at
                ) VALUES (%s,%s,%s,%s,'PERMITTED','test',%s)""",
                    (assessment_id,digest,policy,purpose,now))
                add_release_member(conn,release.release_id,member)
                if revoked:
                    conn.execute("""INSERT INTO ref_core.rights_assessment_revocation(
                        revocation_id,rights_assessment_id,reason,revoked_by,revoked_at
                    ) VALUES (%s,%s,'permission withdrawn','test',%s)""",(uuid.uuid4(),assessment_id,now))
                transition_reference_release(conn,release.release_id,ReleaseStatus.VALIDATING)
                record_release_validation(conn,release.release_id,ruleset_version="rights-test-v1",
                    outcome="PASSED",report={"ok":True},validated_by="test",validated_at=now)
                transition_reference_release(conn,release.release_id,ReleaseStatus.VALIDATED)
                with self.subTest(case=label):
                    with self.assertRaises(psycopg.errors.CheckViolation):
                        with conn.transaction():
                            transition_reference_release(conn,release.release_id,ReleaseStatus.PUBLISHED)


if __name__ == "__main__":
    unittest.main()
