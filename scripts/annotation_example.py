"""Online example with public rs4680 only. Run against a disposable test cluster."""
import argparse
import hashlib
from urllib.parse import urlsplit
from pathlib import Path
import sys
import tempfile
import uuid

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from annotation.engine import annotate, query, saved_artifact
from tests.postgres_isolation import database_identity, test_database_url
from wes_wgs_ingest.edit import GenomicEdit
from wes_wgs_ingest.reference_manifest import SCHEMA_VERSION, ReferenceTrustPolicy
from wes_wgs_ingest.reference_resources import open_registered_reference
from wes_wgs_ingest.sequence_normalize import normalize
from wes_wgs_ingest.validate import register_reference_release
from wes_wgs_schema.migrate import upgrade

RELEASE = "ensembl116-grch38-22"
SEQUENCE = "a71d7250ee1bef5c444afa768f5fb4cac8d3c87e0b6ab76644c1a748e8d114b3"
MANIFEST = "5562ef46b2dda7b6f4ffdbb536ddc70186c944e64d2dda70399fe3a90b4c1555"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def prepare(path):
    seq = path.read_bytes()
    if sha(seq) != SEQUENCE:
        raise ValueError("expected exact Ensembl 116 GRCh38 chromosome 22 bytes")
    fasta = b">22\n" + b"\n".join(seq[i:i+1000] for i in range(0, len(seq), 1000)) + b"\n"
    index = f"22\t{len(seq)}\t4\t1000\t1001\n".encode()
    manifest = dict(schema_version=SCHEMA_VERSION, release_id=RELEASE, assembly="GRCh38",
                    species="NCBITaxon:9606", provider="Ensembl", source_version="116",
                    provenance=dict(source="https://rest.ensembl.org/sequence/region/human/22",
                                    method="forward strand 1..50818468 in 5000000-base blocks"),
                    resources=[dict(id="genome", kind="fasta", size=len(fasta), sha256=sha(fasta)),
                               dict(id="fai", kind="index", size=len(index), sha256=sha(index))],
                    contigs=[dict(name="22", accession=None, length=len(seq),
                                  checksum_algorithm="sha256", sha256=SEQUENCE,
                                  aliases=["chr22"], mitochondrial=False)])
    return manifest, {"genome": fasta, "fai": index}


def run(conn, path):
    manifest, files = prepare(path)
    upgrade(conn)
    with conn.transaction():
        register_reference_release(conn, manifest=manifest, resources=files,
                                   trust_policy=ReferenceTrustPolicy("example-116", frozenset({MANIFEST})))
    with tempfile.TemporaryDirectory() as folder:
        fasta, index = Path(folder)/"22.fa", Path(folder)/"22.fa.fai"
        fasta.write_bytes(files["genome"])
        index.write_bytes(files["fai"])
        with open_registered_reference(conn, RELEASE, fasta_path=fasta, index_path=index, index_id="fai") as reader:
            ctx = reader.sequence_context("22")
            edit = GenomicEdit(ctx, 19963747, 19963748, "G", "A")
            if reader.read("22", edit.start, edit.end) != edit.ref:
                raise ValueError("reference mismatch")
            outcome = normalize(edit, ctx, reader=reader, validation_id="example-rs4680-ref-check")
            saved = annotate(conn, outcome, reader, online=True)
            if saved["status"] != "COMPLETED":
                raise RuntimeError(saved["output"].get("reason", saved["status"]))
            replay = annotate(conn, outcome, reader, artifact=saved_artifact(conn, saved))
            if replay != saved:
                raise RuntimeError("offline replay did not match online run")
            return saved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sequence", type=Path)
    args = parser.parse_args()
    admin = test_database_url()
    host, port, db = database_identity(admin)
    if host != "loopback" or port == "5432" or db == "postgres":
        raise RuntimeError("requires isolated local TEST_DATABASE_URL")
    name = "annotation_example_" + uuid.uuid4().hex
    url = urlsplit(admin)._replace(path="/" + name).geturl()
    with psycopg.connect(admin, autocommit=True) as control:
        control.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            with psycopg.connect(url, autocommit=True) as conn:
                result = run(conn, args.sequence)
            with psycopg.connect(url) as conn:
                saved = query(conn, result["run_id"])
                if saved != result or saved["status"] != "COMPLETED":
                    raise RuntimeError((saved["status"], saved["output"].get("reason")))
                print(saved["run_id"], saved["semantic_key"], saved["retrieved_at"])
                print(saved["manifest"]["source"])
                out = saved["output"]
                print(len(out["transcripts"]), len(saved["assertions"]), out["observations"])
                print([t for t in out["transcripts"] if t.get("mane_select")])
                if not any(t["gene_symbol"] == "COMT" and "missense_variant" in t["consequence_terms"]
                           for t in out["transcripts"] if t.get("mane_select")):
                    raise RuntimeError("expected COMT MANE mapping")
        finally:
            control.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


if __name__ == "__main__":
    main()
