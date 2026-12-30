"""Offline VEP invocation with bounded output and operator-approved cache metadata."""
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
    max_output_bytes: int = 64 * 1024 * 1024
    max_stderr_bytes: int = 1024 * 1024

    @classmethod
    def configured(cls, fasta):
        cache = os.getenv("GENOMIQ_VEP_CACHE")
        if not cache:
            raise Mismatch("set_GENOMIQ_VEP_CACHE")
        return cls(os.getenv("GENOMIQ_VEP", "vep"), Path(cache), Path(fasta))

    def _invoke(self, argv, data=None):
        """Run without a shell and enforce byte limits while the child is running."""
        started = time.monotonic()
        if (not isinstance(self.timeout, (int, float)) or self.timeout <= 0
                or not isinstance(self.max_output_bytes, int) or self.max_output_bytes <= 0
                or not isinstance(self.max_stderr_bytes, int) or self.max_stderr_bytes <= 0):
            raise ValueError("invalid_local_execution_limits")

        def read_excerpt(stream, limit):
            stream.flush()
            stream.seek(0)
            return stream.read(limit + 1)

        def stop(process):
            try:
                process.kill()
            except ProcessLookupError:
                pass

        try:
            with tempfile.TemporaryDirectory(prefix="genomiq-vep-") as work:
                with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
                    try:
                        process = subprocess.Popen(
                            argv, stdin=subprocess.PIPE if data is not None else subprocess.DEVNULL,
                            stdout=stdout, stderr=stderr, cwd=work, shell=False,
                        )
                    except OSError as exc:
                        raise Mismatch("vep_not_executable") from exc

                    first = True
                    failure = None
                    while True:
                        remaining = self.timeout - (time.monotonic() - started)
                        if remaining <= 0:
                            failure = "local_timeout"
                            stop(process)
                            break
                        try:
                            process.communicate(input=data if first else None,
                                                timeout=min(0.1, remaining))
                            break
                        except subprocess.TimeoutExpired:
                            first = False
                            stdout_size = stdout.tell()
                            stderr_size = stderr.tell()
                            if stdout_size > self.max_output_bytes or stderr_size > self.max_stderr_bytes:
                                failure = "local_output_limit"
                                stop(process)
                                break

                    if failure:
                        process.communicate()
                    stdout.flush()
                    stderr.flush()
                    stdout_size = stdout.tell()
                    stderr_size = stderr.tell()
                    out = read_excerpt(
                        stdout, self.max_output_bytes if stdout_size <= self.max_output_bytes
                        else min(self.max_output_bytes, 4096)
                    )
                    err = read_excerpt(stderr, min(self.max_stderr_bytes, 4096))
                    if failure:
                        raise ExecutionError(failure, argv, out, err, process.returncode, started,
                                             stdout_size=stdout_size, stderr_size=stderr_size)
                    if stdout_size > self.max_output_bytes or stderr_size > self.max_stderr_bytes:
                        raise ExecutionError("local_output_limit", argv, out, err, process.returncode,
                                             started, stdout_size=stdout_size, stderr_size=stderr_size)
                    if process.returncode:
                        raise ExecutionError("local_nonzero", argv, out, err, process.returncode,
                                             started, stdout_size=stdout_size, stderr_size=stderr_size)
                    completed = subprocess.CompletedProcess(argv, process.returncode, out, err)
                    completed.stdout_size = stdout_size
                    completed.stderr_size = stderr_size
                    return completed, time.monotonic() - started
        except ExecutionError:
            raise
        except OSError as exc:
            raise Mismatch("vep_not_executable") from exc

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
                if key in fields:
                    raise Mismatch("duplicate_cache_metadata")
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
            try:
                metadata = json.loads(approval.read_text(encoding="utf-8"))
            except (ValueError, OSError) as exc:
                raise Mismatch("invalid_cache_operator_manifest") from exc
            if not isinstance(metadata, dict) or metadata.get("info_sha256") != digest:
                raise Mismatch("cache_info_hash_mismatch")
            reported = str(metadata.get("release"))
            evidence = "operator_manifest"
        if reported != release:
            raise Mismatch("cache_version_mismatch")
        if not any(p.is_file() and p.stat().st_size for p in directory.glob("*/*-*.gz")):
            raise Mismatch("missing_cache_chunks")
        fasta = self.fasta.resolve()
        fai = Path(str(fasta) + ".fai")
        if not fasta.is_file() or not fai.is_file():
            raise Mismatch("missing_fasta_or_adjacent_fai")
        return dict(executable=binary, software=software, executable_sha256=file_sha256(binary),
                    cache=release, release_evidence=evidence, info_sha256=digest,
                    cache_root=str(self.cache.resolve()), assembly="GRCh38", species="homo_sapiens",
                    fasta=str(fasta), fasta_sha256=file_sha256(fasta),
                    fai_sha256=file_sha256(fai),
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
                    stderr=result.stderr.decode(errors="replace"), duration_seconds=elapsed,
                    stdout_bytes=result.stdout_size, stderr_bytes=result.stderr_size)
        return Artifact(source_locator(edit, "local"), meta["cache"], meta["software"], datetime.now(timezone.utc),
                        result.stdout, "local", meta)


class ExecutionError(RuntimeError):
    def __init__(self, reason, argv, out, err, code, started, *, stdout_size=None, stderr_size=None):
        super().__init__(reason)
        out = out or b""
        err = err or b""
        self.metadata = dict(
            argv=argv, stdout=out[:4096].decode(errors="replace"),
            stderr=err[:4096].decode(errors="replace"), stdout_bytes=stdout_size if stdout_size is not None else len(out),
            stderr_bytes=stderr_size if stderr_size is not None else len(err),
            stdout_excerpt_sha256=hashlib.sha256(out).hexdigest(), stderr_excerpt_sha256=hashlib.sha256(err).hexdigest(),
            exit_code=code, duration_seconds=time.monotonic()-started,
        )
