"""Offline VEP invocation. Paths and cache approval come from the operator."""
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

from artifact_hash import file_sha256
from .vep import Artifact, Mismatch, source_locator


@dataclass(frozen=True)
class Local:
    executable: str
    cache: Path
    fasta: Path
    timeout: float = 120

    @classmethod
    def configured(cls, fasta):
        cache = os.getenv("GENOMIQ_VEP_CACHE")
        if not cache:
            raise Mismatch("set_GENOMIQ_VEP_CACHE")
        return cls(os.getenv("GENOMIQ_VEP", "vep"), Path(cache), Path(fasta))

    def _invoke(self, argv, data=None):
        started = time.monotonic()
        try:
            with tempfile.TemporaryDirectory() as work:
                result = subprocess.run(argv, input=data or b"", capture_output=True, cwd=work,
                                        timeout=self.timeout, shell=False)
        except subprocess.TimeoutExpired as exc:
            raise ExecutionError("local_timeout", argv, exc.stdout, exc.stderr, None, started) from exc
        except OSError as exc:
            raise Mismatch("vep_not_executable") from exc
        if result.returncode:
            raise ExecutionError("local_nonzero", argv, result.stdout, result.stderr, result.returncode, started)
        return result, time.monotonic() - started

    def inspect(self):
        binary = shutil.which(self.executable)
        if not binary or Path(binary).suffix.lower() in (".cmd", ".bat"):
            raise Mismatch("install_vep_or_set_GENOMIQ_VEP")
        binary = str(Path(binary).resolve())
        help_text = self._invoke([binary, "--help"])[0].stdout.decode(errors="replace")
        version = re.search(r"(?im)^\s*(?:ensembl[-_]vep|vep)\s*:\s*(\d+(?:\.[\w.-]+)?)", help_text)
        if not version:
            raise Mismatch("unknown_vep_version")
        software = version[1]
        release = software.split(".")[0]
        directory = self.cache.resolve() / "homo_sapiens" / (release + "_GRCh38")
        info = directory / "info.txt"
        if not info.is_file():
            raise Mismatch("missing_compatible_cache_info")
        fields = {}
        for line in info.read_text(encoding="utf-8").splitlines():
            if "\t" in line and not line.startswith("#"):
                key, value = line.split("\t", 1)
                fields[key] = value.strip()
        if fields.get("species") != "homo_sapiens" or fields.get("assembly") != "GRCh38":
            raise Mismatch("cache_species_or_assembly_mismatch")
        digest = file_sha256(info)
        reported = fields.get("cache_version") or fields.get("version")
        evidence = "info.txt"
        if not reported:
            # Standard caches may omit the release. Require a reviewed sidecar.
            approval = directory / "genomiq-cache.json"
            if not approval.is_file():
                raise Mismatch("cache_release_requires_genomiq-cache.json")
            metadata = json.loads(approval.read_text(encoding="utf-8"))
            if metadata.get("info_sha256") != digest:
                raise Mismatch("cache_info_hash_mismatch")
            reported = str(metadata.get("release"))
            evidence = "operator_manifest"
        if reported != release:
            raise Mismatch("cache_version_mismatch")
        if not any(p.stat().st_size for p in directory.glob("*/*-*.gz")):
            raise Mismatch("missing_cache_chunks")
        fasta = self.fasta.resolve()
        if not fasta.is_file() or not Path(str(fasta)+".fai").is_file():
            raise Mismatch("missing_fasta_or_adjacent_fai")
        return dict(executable=binary, software=software, executable_sha256=file_sha256(binary),
                    cache=release, release_evidence=evidence, info_sha256=digest,
                    cache_root=str(self.cache.resolve()), assembly="GRCh38", species="homo_sapiens",
                    fasta=str(fasta), fasta_sha256=file_sha256(fasta),
                    fai_sha256=file_sha256(str(fasta)+".fai"),
                    sources={k: v for k, v in fields.items() if k.startswith("source_")})

    def fetch(self, edit, reference):
        meta = self.inspect()
        for kind, field in (("fasta", "fasta_sha256"), ("index", "fai_sha256")):
            if not any(r["kind"] == kind and r["sha256"] == meta[field] for r in reference["resources"]):
                raise Mismatch("local_reference_hash_mismatch")
        chrom = edit.reference.contig.removeprefix("chr")
        directory = self.cache / "homo_sapiens" / (meta["cache"] + "_GRCh38") / chrom
        chunks = {}
        first = min(edit.start + 1, edit.reference.length)
        remaining = set(range(first, max(first, edit.end) + 1))
        for path in directory.glob("*-*.gz"):
            span = re.fullmatch(r"(\d+)-(\d+)\.gz", path.name)
            if not span:
                continue
            covered = {pos for pos in remaining if int(span[1]) <= pos <= int(span[2])}
            if not covered:
                continue
            with path.open("rb") as stream:
                if stream.read(2) != b"\x1f\x8b":
                    raise Mismatch("invalid_cache_chunk")
            chunks[path.name] = file_sha256(path)
            remaining -= covered
        if remaining:
            raise Mismatch("missing_contig_cache")
        meta["overlapping_cache_chunks"] = chunks
        args = [meta["executable"], "--offline", "--cache", "--dir_cache", meta["cache_root"],
                "--cache_version", meta["cache"], "--species", meta["species"], "--assembly", meta["assembly"],
                "--fasta", meta["fasta"], "--format", "ensembl", "--json", "--mane", "--symbol",
                "--no_stats", "--output_file", "STDOUT"]
        line = f"{chrom} {edit.start+1} {edit.end} {edit.ref or '-'}/{edit.alt or '-'} 1\n".encode()
        try:
            result, elapsed = self._invoke(args, line)
        except ExecutionError as exc:
            exc.metadata.update(meta)
            raise
        meta.update(argv=args, stdin_sha256=hashlib.sha256(line).hexdigest(), exit_code=result.returncode,
                    stderr=result.stderr.decode(errors="replace"), duration_seconds=elapsed)
        return Artifact(source_locator(edit, "local"), meta["cache"], meta["software"], datetime.now(timezone.utc),
                        result.stdout, "local", meta)


class ExecutionError(RuntimeError):
    def __init__(self, reason, argv, out, err, code, started):
        super().__init__(reason)
        self.metadata = dict(argv=argv, stdout=(out or b"").decode(errors="replace"),
                             stderr=(err or b"").decode(errors="replace"), exit_code=code,
                             duration_seconds=time.monotonic()-started)
