"""Offline Ensembl VEP adapter pinned to an installed human cache release.

The adapter accepts only a registered GRCh38 reference context and invokes VEP
with explicit cache, assembly, species, FASTA and offline settings. It returns
the same REST-compatible Artifact consumed by the shared projection layer.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from typing import Sequence

from .vep import Artifact, region_url

ADAPTER = "ensembl-vep-local-cache/1"
_VERSION = re.compile(r"ensembl[- ]vep\s*[:=]?\s*(?:version\s*)?v?(\d+(?:\.\d+)*)", re.I)


class LocalVepError(RuntimeError):
    """The local VEP installation cannot safely produce a pinned result."""

    def __init__(self, reason, *, exit_code=None, stderr=b"", stdout=b"", timed_out=False):
        super().__init__(reason)
        self.diagnostics = {}
        if exit_code is not None:
            self.diagnostics["exit_code"] = exit_code
        if timed_out:
            self.diagnostics["timed_out"] = True
        for label, payload in (("stderr", stderr), ("stdout", stdout)):
            if payload:
                self.diagnostics[f"{label}_sha256"] = __import__("hashlib").sha256(payload).hexdigest()
                self.diagnostics[f"{label}_bytes"] = len(payload)
                excerpt = payload.decode("utf-8", "replace")
                excerpt = re.sub(r"(?i)(?:[a-z]:[\\\\/]|/)[^\\s]+", "<path>", excerpt)
                excerpt = "".join(ch for ch in excerpt if ch.isprintable() or ch in "\\r\\n\\t")
                self.diagnostics[f"{label}_excerpt"] = excerpt[-2048:]


@dataclass(frozen=True)
class Config:
    executable: str
    cache_dir: Path
    cache_release: str
    fasta_path: Path
    species: str = "homo_sapiens"
    assembly: str = "GRCh38"
    timeout_seconds: int = 900
    max_output_bytes: int = 32 * 1024 * 1024

    def __post_init__(self):
        if (not isinstance(self.cache_release, str)
                or not re.fullmatch(r"[0-9]+", self.cache_release)):
            raise ValueError("cache_release must be an explicit numeric Ensembl release")
        if self.species != "homo_sapiens" or self.assembly != "GRCh38":
            raise ValueError("this local VEP adapter currently supports homo_sapiens GRCh38 only")
        if type(self.timeout_seconds) is not int or not 1 <= self.timeout_seconds <= 3600:
            raise ValueError("timeout_seconds must be between 1 and 3600")
        if type(self.max_output_bytes) is not int or not 1024 <= self.max_output_bytes <= 128 * 1024 * 1024:
            raise ValueError("max_output_bytes must be between 1 KiB and 128 MiB")


def _resolve_executable(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise LocalVepError("vep_executable_missing")
    candidate = Path(value).expanduser()
    resolved = shutil.which(value) if candidate.parent == Path(".") else None
    if resolved is None and (candidate.is_absolute() or candidate.parent != Path(".")):
        if candidate.is_file() and os.access(candidate, os.X_OK):
            resolved = str(candidate.resolve())
    if not resolved:
        raise LocalVepError("vep_executable_not_found")
    return resolved


def _run(command: Sequence[str], *, timeout: int, env: dict[str, str] | None = None):
    try:
        return subprocess.run(
            list(command), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, timeout=timeout, check=False, shell=False,
            env=env,
        )
    except subprocess.TimeoutExpired as exc:
        raise LocalVepError(
            "vep_timeout", stderr=exc.stderr or b"", stdout=exc.stdout or b"",
            timed_out=True,
        ) from exc
    except OSError as exc:
        raise LocalVepError("vep_execution_failed") from exc


def _software_release(executable: str, timeout: int) -> str:
    result = _run([executable, "--help"], timeout=min(timeout, 20))
    text = (result.stdout + b"\n" + result.stderr).decode("utf-8", "replace")
    match = _VERSION.search(text)
    if result.returncode != 0 or not match:
        raise LocalVepError(
            "vep_software_release_unrecognized", exit_code=result.returncode,
            stderr=result.stderr, stdout=result.stdout,
        )
    return match.group(1)


def _validate_installation(config: Config):
    try:
        executable = _resolve_executable(config.executable)
        cache_root = Path(config.cache_dir).expanduser().resolve(strict=True)
        fasta = Path(config.fasta_path).expanduser().resolve(strict=True)
    except OSError as exc:
        raise LocalVepError("vep_or_reference_resource_missing") from exc
    if not cache_root.is_dir():
        raise LocalVepError("vep_cache_directory_invalid")
    if not fasta.is_file():
        raise LocalVepError("reference_fasta_invalid")
    cache_release_dir = cache_root / config.species / f"{config.cache_release}_{config.assembly}"
    if not cache_release_dir.is_dir():
        raise LocalVepError("vep_cache_release_missing")
    software = _software_release(executable, config.timeout_seconds)
    software_major = software.split(".", 1)[0]
    if software_major != config.cache_release:
        raise LocalVepError("vep_cache_software_release_mismatch")
    return executable, cache_root, fasta, software


def _region_input(edit) -> str:
    # Ensembl region input is the same coordinate/allele convention as the
    # REST region endpoint; this avoids lossy VCF left/right anchoring.
    contig = edit.reference.contig.removeprefix("chr")
    alt = edit.alt or "-"
    return f"{contig}:{edit.start + 1}-{edit.end}:1/{alt}"


def _parse_json_lines(stdout: bytes, limit: int) -> list[dict]:
    if len(stdout) > limit:
        raise LocalVepError("vep_output_too_large")
    try:
        lines = [line for line in stdout.decode("utf-8").splitlines() if line.strip()]
        rows = [json.loads(line) for line in lines]
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LocalVepError("vep_json_invalid") from exc
    if len(rows) != 1 or not isinstance(rows[0], dict):
        raise LocalVepError("vep_result_cardinality_invalid")
    return rows


def fetch(edit, config: Config) -> Artifact:
    """Run one normalized edit against a pinned local cache without network access."""
    if edit.reference.assembly != config.assembly:
        raise LocalVepError("reference_assembly_mismatch")
    url = region_url(edit)
    executable, cache_root, fasta, software = _validate_installation(config)
    region = _region_input(edit)
    env = {key: value for key, value in os.environ.items() if not key.startswith("VEP_")}
    env.update({"LC_ALL": "C", "LANG": "C"})
    command = [
        executable,
        "--input_data", region,
        "--format", "region",
        "--output_file", "STDOUT",
        "--json",
        "--cache",
        "--offline",
        "--dir_cache", str(cache_root),
        "--cache_version", config.cache_release,
        "--species", config.species,
        "--assembly", config.assembly,
        "--fasta", str(fasta),
        "--mane",
        "--check_existing",
        "--af",
        "--no_stats",
        "--quiet",
    ]
    result = _run(command, timeout=config.timeout_seconds, env=env)
    if result.returncode != 0:
        raise LocalVepError(
            "vep_nonzero_exit", exit_code=result.returncode,
            stderr=result.stderr, stdout=result.stdout,
        )
    try:
        _parse_json_lines(result.stdout, config.max_output_bytes)
    except LocalVepError as exc:
        raise LocalVepError(
            str(exc), exit_code=result.returncode,
            stderr=result.stderr, stdout=result.stdout,
        ) from exc
    # Preserve the exact stdout bytes as the immutable provider artifact.
    raw = result.stdout
    return Artifact(
        url, config.cache_release, f"ensembl-vep/{software}",
        datetime.now(timezone.utc), raw,
        provider="Ensembl",
        dataset="human/vep/region/local-cache",
        cache=config.cache_release,
        provenance={
            "execution_mode": "LOCAL_OFFLINE",
            "species": config.species,
            "assembly": config.assembly,
            "cache_release": config.cache_release,
            "software_release": software,
            "cache_directory_name": f"{config.species}/{config.cache_release}_{config.assembly}",
            "reference_sequence_sha256": edit.reference.sequence_sha256,
            "adapter": ADAPTER,
            "parameters": {
                "mane": True, "check_existing": True, "af": True,
                "cache": True, "offline": True, "format": "region",
                "output": "json", "species": config.species,
                "assembly": config.assembly, "cache_release": config.cache_release,
                "timeout_seconds": config.timeout_seconds,
                "max_output_bytes": config.max_output_bytes,
            },
            "process_exit_code": result.returncode,
            "stderr_sha256": __import__("hashlib").sha256(result.stderr).hexdigest(),
            "stderr_bytes": len(result.stderr),
        },
    )
