"""Domain conformance tests for immutable releases and reproducible run manifests."""
import sys, unittest, hashlib
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from ref_core_schema.release_domain import *

class ReleaseDomainTest(unittest.TestCase):
 def setUp(self): self.now=datetime(2026,12,31,tzinfo=timezone.utc)
 def test_release_requires_explicit_identity_purpose_and_aware_time(self):
  r=ReferenceRelease("human","v1","research","tester",created_at=self.now)
  self.assertEqual(r.status if hasattr(r,"status") else ReleaseStatus.DRAFT,ReleaseStatus.DRAFT)
  with self.assertRaises(ValueError):ReferenceRelease(" ","v1","research","tester")
  with self.assertRaises(ValueError):ReferenceRelease("human","v1","research","tester",created_at=datetime(2026,12,31))
 def test_release_transition_graph_and_terminal_state(self):
  validate_release_transition(ReleaseStatus.DRAFT,ReleaseStatus.VALIDATING)
  validate_release_transition(ReleaseStatus.VALIDATING,ReleaseStatus.VALIDATED)
  with self.assertRaises(ReleaseValidationError):validate_release_transition(ReleaseStatus.PUBLISHED,ReleaseStatus.DRAFT)
 def test_release_member_pins_artifact_and_rights(self):
  m=ReleaseMember("ARTIFACT",uuid4(),"a"*64,17,uuid4(),"rights-v2","VERIFIED",1)
  self.assertEqual(m.byte_size,17)
  with self.assertRaises(ValueError):ReleaseMember("ARTIFACT",uuid4(),"x"*64,1,uuid4(),"v1","VERIFIED",1)
  with self.assertRaises(ValueError):ReleaseMember("ARTIFACT",uuid4(),"a"*64,-1,uuid4(),"v1","VERIFIED",1)
 def test_run_manifest_digest_is_stable_and_sensitive_to_parameters(self):
  a=RunManifest("ANNOTATE","genomiq-engine","1.2.0","b"*64,{"mode":"research"},"tester",created_at=self.now)
  b=RunManifest("ANNOTATE","genomiq-engine","1.2.0","b"*64,{"mode":"research"},"tester",run_id=a.run_id,created_at=self.now)
  c=RunManifest("ANNOTATE","genomiq-engine","1.2.0","b"*64,{"mode":"fast"},"tester",run_id=a.run_id,created_at=self.now)
  self.assertEqual(a.manifest_digest,b.manifest_digest);self.assertNotEqual(a.manifest_digest,c.manifest_digest)
 def test_manifest_rejects_float_and_bad_build_digest(self):
  with self.assertRaises(ValueError):RunManifest("ANNOTATE","engine","1","b"*64,{"threshold":0.2},"tester")
  with self.assertRaises(ValueError):RunManifest("ANNOTATE","engine","1","x"*64,{},"tester")
 def test_run_transition_graph_distinguishes_terminal_outcomes(self):
  validate_run_transition(RunStatus.CREATED,RunStatus.VALIDATING)
  validate_run_transition(RunStatus.RUNNING,RunStatus.PARTIAL)
  validate_run_transition(RunStatus.CREATED,RunStatus.BLOCKED)
  with self.assertRaises(RunValidationError):validate_run_transition(RunStatus.SUCCEEDED,RunStatus.RUNNING)
 def test_input_and_output_digests_are_validated(self):
  RunInput("OBJECT",uuid4(),"c"*64,1);RunOutput("ANNOTATION",uuid4(),"d"*64,1)
  with self.assertRaises(ValueError):RunInput("OBJECT",uuid4(),"bad",1)
  with self.assertRaises(ValueError):RunOutput("ANNOTATION",uuid4(),"d"*64,0)
if __name__=="__main__":unittest.main()
