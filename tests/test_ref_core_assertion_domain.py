import sys,unittest
from datetime import datetime,timezone
from pathlib import Path
from uuid import uuid4
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from ref_core_schema.assertion_domain import *

class AssertionDomainTest(unittest.TestCase):
 def setUp(self): self.now=datetime(2026,12,31,tzinfo=timezone.utc)
 def test_assertion_requires_exactly_one_subject(self):
  with self.assertRaises(AssertionValidationError): Assertion("db:predicate@1",AssertionKind.OBSERVED,AssertionApplicability.APPLICABLE,AssertionValueState.PRESENT,{"v":"x"},"worker")
  with self.assertRaises(AssertionValidationError): Assertion("db:predicate@1",AssertionKind.OBSERVED,AssertionApplicability.APPLICABLE,AssertionValueState.PRESENT,{"v":"x"},"worker",object_id=uuid4(),annotation_id=uuid4())
 def test_source_and_computed_assertions_require_context(self):
  with self.assertRaises(AssertionValidationError): Assertion("db:predicate@1",AssertionKind.SOURCE_ASSERTION,AssertionApplicability.APPLICABLE,AssertionValueState.PRESENT,{"v":"x"},"worker",object_id=uuid4())
  with self.assertRaises(AssertionValidationError): Assertion("db:predicate@1",AssertionKind.COMPUTED,AssertionApplicability.APPLICABLE,AssertionValueState.PRESENT,{"v":"x"},"worker",object_id=uuid4())
 def test_value_states_do_not_accept_placeholder_payloads(self):
  with self.assertRaises(AssertionValidationError): Assertion("db:p@1",AssertionKind.OBSERVED,AssertionApplicability.APPLICABLE,AssertionValueState.NOT_ASSESSED,{"v":"?"},"worker",object_id=uuid4())
  with self.assertRaises(AssertionValidationError): Assertion("db:p@1",AssertionKind.OBSERVED,AssertionApplicability.APPLICABLE,AssertionValueState.PRESENT,None,"worker",object_id=uuid4())
 def test_error_and_ambiguous_states_require_reason(self):
  with self.assertRaises(AssertionValidationError): Assertion("db:p@1",AssertionKind.OBSERVED,AssertionApplicability.UNRESOLVED,AssertionValueState.AMBIGUOUS,None,"worker",object_id=uuid4())
 def test_float_payload_rejected(self):
  with self.assertRaises(AssertionValidationError): Assertion("db:p@1",AssertionKind.OBSERVED,AssertionApplicability.APPLICABLE,AssertionValueState.PRESENT,{"v":1.5},"worker",object_id=uuid4())
 def test_evidence_availability_and_digest(self):
  with self.assertRaises(AssertionValidationError): Evidence(EvidenceType.SOURCE_RECORD,EvidenceAvailability.STORED,"application/json","worker")
  with self.assertRaises(AssertionValidationError): Evidence(EvidenceType.SOURCE_RECORD,EvidenceAvailability.RESTRICTED,"application/json","worker",payload={"x":1})
  with self.assertRaises(AssertionValidationError): Evidence(EvidenceType.SOURCE_RECORD,EvidenceAvailability.NOT_CAPTURED,"application/json","worker",content_sha256="0"*64)
 def test_relation_requires_distinct_assertions_and_reason(self):
  x=uuid4()
  with self.assertRaises(AssertionValidationError): AssertionRelation(x,x,AssertionRelationType.RETRACTS,"worker","reason")
 def test_source_context_digest_and_time(self):
  with self.assertRaises(AssertionValidationError):
   SourceContext(ingestion_run_id=uuid4(),artifact_id=uuid4(),staged_record_id=uuid4(),rights_assessment_id=uuid4(),rights_policy_version="v1",provider="provider",dataset_release="release",adapter_name="adapter",adapter_version="1",artifact_sha256="bad",artifact_uri="uri",source_namespace="ns",source_identifier="id",record_payload_sha256="0"*64,parser_version="p1",captured_at=self.now)
  with self.assertRaises(AssertionValidationError):
   SourceContext(ingestion_run_id=uuid4(),artifact_id=uuid4(),staged_record_id=uuid4(),rights_assessment_id=uuid4(),rights_policy_version="v1",provider="provider",dataset_release="release",adapter_name="adapter",adapter_version="1",artifact_sha256="0"*64,artifact_uri="uri",source_namespace="ns",source_identifier="id",record_payload_sha256="0"*64,parser_version="p1",captured_at=datetime(2026,1,1))
 def test_zero_and_null_are_distinct(self):
  a=Assertion("db:p@1",AssertionKind.OBSERVED,AssertionApplicability.APPLICABLE,AssertionValueState.ZERO,{"number":"0"},"worker",object_id=uuid4())
  self.assertEqual(a.value_state,AssertionValueState.ZERO)
if __name__=="__main__":unittest.main()
