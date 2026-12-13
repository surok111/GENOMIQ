"""Safety checks for scripts/dev-postgres.sh.

The tests use a temporary data directory and mock PostgreSQL tools. They do
not connect to a database and they do not read DATABASE_URL.
"""

from __future__ import annotations

import os
import socket
import stat
import subprocess
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "dev-postgres.sh"
MARKER = ".genomiq-dev-postgres"


def _bash_argv() -> list[str]:
    """Return a bash that can run the script.

    On Windows, ``bash`` on PATH is often the WSL launcher. When that disk
    image is missing, every script test fails before the script starts.
    Git for Windows ships a bash that can run this file.
    """
    candidates = []
    if os.name == "nt":
        candidates.extend(
            [
                r"C:\Program Files\Git\bin\bash.exe",
                r"C:\Program Files\Git\usr\bin\bash.exe",
            ]
        )
    candidates.append("bash")
    for candidate in candidates:
        if candidate != "bash" and not Path(candidate).is_file():
            continue
        probe = subprocess.run(
            [candidate, "-c", "echo genomiq-bash"],
            capture_output=True,
            text=True,
            check=False,
        )
        if probe.returncode == 0 and "genomiq-bash" in (probe.stdout or ""):
            return [candidate]
    return ["bash"]


BASH = _bash_argv()


def _write_executable(path: Path, body: str) -> None:
    path.write_text(textwrap.dedent(body).lstrip("\n"), encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


def _install_mocks(bindir: Path) -> None:
    bindir.mkdir()
    _write_executable(
        bindir / "initdb",
        """
        #!/bin/sh
        if [ "$1" = "--version" ]; then
          echo "initdb (PostgreSQL) ${MOCK_INITDB_VERSION:-16.6}"
          exit 0
        fi
        code="${MOCK_INITDB_CODE:-0}"
        dir=""
        prev=""
        for arg in "$@"; do
          if [ "$prev" = "-D" ]; then
            dir="$arg"
          fi
          prev="$arg"
        done
        if [ "$code" != "0" ]; then
          echo "initdb failed" >&2
          exit "$code"
        fi
        mkdir -p "$dir"
        echo 16 > "$dir/PG_VERSION"
        exit 0
        """,
    )
    _write_executable(
        bindir / "createdb",
        """
        #!/bin/sh
        if [ "$1" = "--version" ]; then
          echo "createdb (PostgreSQL) ${MOCK_CREATEDB_VERSION:-16.6}"
          exit 0
        fi
        code="${MOCK_CREATEDB_CODE:-0}"
        if [ "$code" != "0" ]; then
          echo "createdb failed" >&2
          exit "$code"
        fi
        exit 0
        """,
    )
    _write_executable(
        bindir / "pg_ctl",
        """
        #!/bin/sh
        if [ "$1" = "--version" ]; then
          echo "pg_ctl (PostgreSQL) ${MOCK_PG_CTL_VERSION:-16.6}"
          exit 0
        fi
        dir=""
        cmd=""
        prev=""
        for arg in "$@"; do
          if [ "$prev" = "-D" ]; then
            dir="$arg"
          fi
          case "$arg" in
            start|stop|status) cmd="$arg" ;;
          esac
          prev="$arg"
        done
        case "$cmd" in
          status)
            if [ -f "$dir/running" ]; then
              exit 0
            fi
            exit 3
            ;;
          start)
            code="${MOCK_PG_CTL_START_CODE:-0}"
            if [ "$code" != "0" ]; then
              echo "start failed" >&2
              exit "$code"
            fi
            : > "$dir/running"
            echo "postgres -D $dir -p ${GENOMIQ_PG_PORT:-55432} -h 127.0.0.1" > "$dir/postmaster.opts"
            exit 0
            ;;
          stop)
            code="${MOCK_PG_CTL_STOP_CODE:-0}"
            if [ "$code" != "0" ]; then
              echo "stop failed" >&2
              exit "$code"
            fi
            rm -f "$dir/running"
            exit 0
            ;;
        esac
        echo "unrecognized pg_ctl invocation" >&2
        exit 1
        """,
    )


def _marker(data_dir: Path) -> None:
    (data_dir / MARKER).write_text(
        "genomiq-dev-postgres\nschema=1\nport=1\nbind=127.0.0.1\n",
        encoding="utf-8",
    )


def _exchange(listener: socket.socket, port: int) -> None:
    """Prove the original listener still accepts a connection.

    ``listen(1)`` on Windows keeps an unaccepted connection in the backlog, so
    a second ``connect`` times out until ``accept`` runs.
    """
    listener.settimeout(2)
    probe = socket.create_connection(("127.0.0.1", port), timeout=2)
    accepted, _ = listener.accept()
    probe.close()
    accepted.close()


def _free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


class DevPostgresScriptTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self._tmp_path())
        self.bindir = self.tmp / "bin"
        self.data_dir = self.tmp / "cluster"
        _install_mocks(self.bindir)

    def _tmp_path(self) -> str:
        import tempfile

        path = tempfile.mkdtemp(prefix="genomiq-dev-pg-")
        self.addCleanup(self._purge, Path(path))
        return path

    @staticmethod
    def _purge(path: Path) -> None:
        if not path.exists():
            return
        for child in sorted(path.rglob("*"), reverse=True):
            if child.is_file() or child.is_symlink():
                child.unlink()
            elif child.is_dir():
                child.rmdir()
        path.rmdir()

    def run_script(self, command: str, **env: str) -> subprocess.CompletedProcess[str]:
        merged = os.environ.copy()
        merged.pop("DATABASE_URL", None)
        merged.pop("TEST_DATABASE_URL", None)
        merged["GENOMIQ_PG_BIN"] = str(self.bindir)
        merged["GENOMIQ_PG_DATA_DIR"] = str(self.data_dir)
        merged["GENOMIQ_PG_PORT"] = str(_free_port())
        merged.update(env)
        return subprocess.run(
            [*BASH, str(SCRIPT), command],
            env=merged,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_script_does_not_use_rm_rf_or_swallow_errors(self):
        text = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("rm -rf", text)
        self.assertNotIn("|| true", text)

    def test_successful_stop_keeps_the_data_directory_and_log(self):
        self.data_dir.mkdir()
        _marker(self.data_dir)
        (self.data_dir / "running").write_text("pid\n", encoding="utf-8")
        (self.data_dir / "server.log").write_text("log\n", encoding="utf-8")
        (self.data_dir / "sentinel").write_text("keep\n", encoding="utf-8")
        completed = self.run_script("stop")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertTrue((self.data_dir / "sentinel").is_file())
        self.assertTrue((self.data_dir / "server.log").is_file())
        self.assertTrue((self.data_dir / MARKER).is_file())
        self.assertFalse((self.data_dir / "running").exists())
        self.assertIn("Data directory kept", completed.stdout)

    def test_failed_stop_keeps_the_data_directory(self):
        self.data_dir.mkdir()
        _marker(self.data_dir)
        (self.data_dir / "running").write_text("pid\n", encoding="utf-8")
        (self.data_dir / "sentinel").write_text("keep\n", encoding="utf-8")
        completed = self.run_script("stop", MOCK_PG_CTL_STOP_CODE="1")
        self.assertNotEqual(completed.returncode, 0)
        self.assertEqual((self.data_dir / "sentinel").read_text(encoding="utf-8"), "keep\n")
        self.assertTrue((self.data_dir / "running").is_file())
        self.assertNotIn("Removed test cluster", completed.stdout)

    def test_missing_pg_ctl_does_not_delete_data(self):
        (self.bindir / "pg_ctl").unlink()
        self.data_dir.mkdir()
        _marker(self.data_dir)
        (self.data_dir / "sentinel").write_text("keep\n", encoding="utf-8")
        completed = self.run_script("stop")
        self.assertNotEqual(completed.returncode, 0)
        self.assertEqual((self.data_dir / "sentinel").read_text(encoding="utf-8"), "keep\n")
        self.assertIn("not deleted", completed.stderr)

    def test_clean_refuses_a_directory_without_the_marker(self):
        self.data_dir.mkdir()
        (self.data_dir / "sentinel").write_text("foreign\n", encoding="utf-8")
        completed = self.run_script("clean")
        self.assertNotEqual(completed.returncode, 0)
        self.assertEqual((self.data_dir / "sentinel").read_text(encoding="utf-8"), "foreign\n")
        self.assertIn("Nothing was deleted", completed.stderr)

    def test_clean_refuses_a_running_server(self):
        self.data_dir.mkdir()
        _marker(self.data_dir)
        (self.data_dir / "running").write_text("pid\n", encoding="utf-8")
        (self.data_dir / "sentinel").write_text("keep\n", encoding="utf-8")
        completed = self.run_script("clean")
        self.assertNotEqual(completed.returncode, 0)
        self.assertTrue(self.data_dir.is_dir())
        self.assertEqual((self.data_dir / "sentinel").read_text(encoding="utf-8"), "keep\n")
        self.assertIn("running", completed.stderr)

    def test_clean_removes_only_the_stopped_owned_cluster(self):
        self.data_dir.mkdir()
        _marker(self.data_dir)
        (self.data_dir / "sentinel").write_text("owned\n", encoding="utf-8")
        (self.data_dir / "server.log").write_text("log\n", encoding="utf-8")
        foreign = self.tmp / "foreign-pg"
        foreign.mkdir()
        (foreign / "PG_VERSION").write_text("16\n", encoding="utf-8")
        (foreign / "sentinel").write_text("foreign\n", encoding="utf-8")
        completed = self.run_script("clean")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertFalse(self.data_dir.exists())
        self.assertEqual((foreign / "sentinel").read_text(encoding="utf-8"), "foreign\n")
        self.assertTrue((foreign / "PG_VERSION").is_file())

    def test_foreign_directory_is_not_modified_by_start_stop_or_clean(self):
        self.data_dir.mkdir()
        (self.data_dir / "PG_VERSION").write_text("16\n", encoding="utf-8")
        (self.data_dir / "sentinel").write_text("foreign\n", encoding="utf-8")
        before = (self.data_dir / "sentinel").read_bytes()
        for command in ("start", "stop", "clean"):
            completed = self.run_script(command)
            self.assertNotEqual(completed.returncode, 0, command)
            self.assertNotIn("TEST_DATABASE_URL=", completed.stdout)
            self.assertEqual((self.data_dir / "sentinel").read_bytes(), before)
            self.assertFalse((self.data_dir / MARKER).exists())

    def test_occupied_port_does_not_touch_an_existing_cluster_or_listener(self):
        port = _free_port()
        listener = socket.socket()
        listener.bind(("127.0.0.1", port))
        listener.listen(1)
        self.addCleanup(listener.close)
        self.data_dir.mkdir()
        (self.data_dir / "PG_VERSION").write_text("16\n", encoding="utf-8")
        (self.data_dir / "sentinel").write_text("existing\n", encoding="utf-8")
        completed = self.run_script("start", GENOMIQ_PG_PORT=str(port))
        self.assertNotEqual(completed.returncode, 0)
        self.assertNotIn("TEST_DATABASE_URL=", completed.stdout)
        self.assertEqual((self.data_dir / "sentinel").read_text(encoding="utf-8"), "existing\n")
        self.assertFalse((self.data_dir / MARKER).exists())
        _exchange(listener, port)

        missing = self.tmp / "would-be-new-cluster"
        completed = self.run_script(
            "start",
            GENOMIQ_PG_PORT=str(port),
            GENOMIQ_PG_DATA_DIR=str(missing),
        )
        self.assertNotEqual(completed.returncode, 0)
        self.assertFalse(missing.exists())
        self.assertNotIn("TEST_DATABASE_URL=", completed.stdout)
        self.assertIn("already in use", completed.stderr)
        _exchange(listener, port)

    def test_start_failure_does_not_report_success(self):
        completed = self.run_script("start", MOCK_INITDB_CODE="1")
        self.assertNotEqual(completed.returncode, 0)
        self.assertNotIn("TEST_DATABASE_URL=", completed.stdout)
        self.assertNotIn("is listening", completed.stdout)
        self.assertIn("Not reporting success", completed.stderr)

        self.data_dir.mkdir()
        _marker(self.data_dir)
        (self.data_dir / "PG_VERSION").write_text("16\n", encoding="utf-8")
        completed = self.run_script("start", MOCK_PG_CTL_START_CODE="1")
        self.assertNotEqual(completed.returncode, 0)
        self.assertNotIn("TEST_DATABASE_URL=", completed.stdout)
        self.assertNotIn("is listening", completed.stdout)

    def test_mismatched_tool_versions_do_not_start_or_create_a_cluster(self):
        completed = self.run_script("start", MOCK_INITDB_VERSION="15.8")
        self.assertNotEqual(completed.returncode, 0)
        self.assertFalse(self.data_dir.exists())
        self.assertNotIn("TEST_DATABASE_URL=", completed.stdout)
        self.assertIn("same version", completed.stderr.lower() + completed.stdout.lower())

    def test_start_stop_and_clean_round_trip_with_mocks(self):
        started = self.run_script("start")
        self.assertEqual(started.returncode, 0, started.stderr)
        self.assertIn("TEST_DATABASE_URL=postgresql://snapshot@127.0.0.1:", started.stdout)
        self.assertIn("127.0.0.1", (self.data_dir / "postmaster.opts").read_text(encoding="utf-8"))
        self.assertTrue((self.data_dir / MARKER).is_file())
        self.assertNotIn("0.0.0.0", (self.data_dir / "postmaster.opts").read_text(encoding="utf-8"))
        stopped = self.run_script("stop")
        self.assertEqual(stopped.returncode, 0, stopped.stderr)
        self.assertTrue(self.data_dir.is_dir())
        cleaned = self.run_script("clean")
        self.assertEqual(cleaned.returncode, 0, cleaned.stderr)
        self.assertFalse(self.data_dir.exists())


if __name__ == "__main__":
    unittest.main()
