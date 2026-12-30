import hashlib,sys,unittest
from datetime import datetime,timezone
from pathlib import Path
from uuid import uuid4
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from ref_core_schema.ingestion_domain import *
class IngestionDomainTest(unittest.TestCase):
 def setUp(self):self.source=SourceReleaseRef(uuid4(),uuid4(),uuid4(),"rights-v1");self.now=datetime(2026,12,31,tzinfo=timezone.utc)
 def test_manifest_binds_rights_and_adapter_versions(self):
  self.assertEqual(IngestionManifest(self.source,"clinvar","2.1","worker","research").source,self.source)
  with self.assertRaises(IngestionValidationError):SourceReleaseRef(uuid4(),uuid4(),uuid4()," ")
 def test_manifest_rejects_naive_time_and_invalid_parameters(self):
  with self.assertRaises(IngestionValidationError):IngestionManifest(self.source,"a","1","w","p",created_at=datetime(2026,12,31))
  with self.assertRaises(IngestionValidationError):IngestionManifest(self.source,"a","1","w","p",parameters={"x":object()})
 def test_artifact_digest_covers_exact_bytes(self):
  raw=b"release-data\n";a=artifact_manifest(source_uri="https://example.test/data",media_type="text/plain",content=raw,retrieved_at=self.now)
  self.assertEqual(a.sha256,hashlib.sha256(raw).hexdigest());self.assertEqual(a.byte_size,len(raw))
 def test_artifact_rejects_bad_digest_and_size(self):
  with self.assertRaises(IngestionValidationError):ArtifactManifest("src","text/plain",0,"x"*64,self.now)
  with self.assertRaises(IngestionValidationError):ArtifactManifest("src","text/plain",-1,"0"*64,self.now)
 def test_record_digest_stable_across_mapping_order(self):
  a=ParsedSourceRecord("SRC:1",{"z":2,"a":"é"},1);b=ParsedSourceRecord("SRC:2",{"a":"é","z":2},2);self.assertEqual(a.payload_sha256,b.payload_sha256)
 def test_record_rejects_non_finite_or_non_json_payload(self):
  with self.assertRaises(IngestionValidationError):ParsedSourceRecord("SRC:1",{"v":float("nan")},1)
  with self.assertRaises(IngestionValidationError):ParsedSourceRecord("SRC:1",{"v":object()},1)
 def test_identifier_and_ordinal_are_required(self):
  with self.assertRaises(IngestionValidationError):ParsedSourceRecord(" ",{},1)
  with self.assertRaises(IngestionValidationError):ParsedSourceRecord("SRC:1",{},0)
 def test_status_graph_is_explicit_and_terminal(self):
  validate_transition(IngestionStatus.CREATED,IngestionStatus.FETCHING);validate_transition(IngestionStatus.VALIDATING,IngestionStatus.READY)
  with self.assertRaises(IngestionValidationError):validate_transition(IngestionStatus.CREATED,IngestionStatus.READY)
  with self.assertRaises(IngestionValidationError):validate_transition(IngestionStatus.READY,IngestionStatus.FAILED)
if __name__=="__main__":unittest.main()
