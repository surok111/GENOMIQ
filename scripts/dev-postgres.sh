#!/usr/bin/env bash
# Disposable PostgreSQL for TEST_DATABASE_URL on macOS and Linux.
# Usage: bash scripts/dev-postgres.sh start|stop
set -euo pipefail

port=55432
user_name=snapshot
database_name=genomiq_test
data_dir="${TMPDIR:-/tmp}/genomiq-test-pg"

find_tool() {
  local name="$1"
  local version directory
  if command -v "$name" >/dev/null 2>&1; then
    command -v "$name"
    return 0
  fi
  for version in 18 17 16; do
    for directory in \
      "/opt/homebrew/opt/postgresql@${version}/bin" \
      "/usr/local/opt/postgresql@${version}/bin" \
      "/Applications/Postgres.app/Contents/Versions/${version}/bin" \
      "/Library/PostgreSQL/${version}/bin" \
      "/usr/lib/postgresql/${version}/bin"
    do
      if [[ -x "${directory}/${name}" ]]; then
        echo "${directory}/${name}"
        return 0
      fi
    done
  done
  return 1
}

require_server() {
  local missing=0
  local name
  for name in initdb pg_ctl createdb; do
    if ! find_tool "$name" >/dev/null; then
      echo "PostgreSQL server tool not found: $name" >&2
      missing=1
    fi
  done
  if [[ "$missing" -ne 0 ]]; then
    echo "Install the PostgreSQL server, for example: brew install postgresql@16" >&2
    exit 1
  fi
}

port_open() {
  if command -v lsof >/dev/null 2>&1; then
    lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1
    return
  fi
  (echo >/dev/tcp/127.0.0.1/"$port") >/dev/null 2>&1
}

start_cluster() {
  require_server
  local initdb pg_ctl createdb
  initdb="$(find_tool initdb)"
  pg_ctl="$(find_tool pg_ctl)"
  createdb="$(find_tool createdb)"

  if port_open; then
    echo "Port ${port} is already in use. Refusing to start another cluster." >&2
    exit 1
  fi
  if [[ -e "$data_dir" ]]; then
    echo "Refusing to replace an existing data directory: $data_dir" >&2
    exit 1
  fi

  "$initdb" -D "$data_dir" -U "$user_name" --auth=trust --encoding=UTF8 --locale=C
  "$pg_ctl" -D "$data_dir" -l "$data_dir/server.log" -o "-p ${port} -h 127.0.0.1" -w start
  "$createdb" -h 127.0.0.1 -p "$port" -U "$user_name" "$database_name"
  echo "TEST_DATABASE_URL=postgresql://${user_name}@127.0.0.1:${port}/${database_name}"
}

stop_cluster() {
  local pg_ctl
  if [[ -d "$data_dir" ]] && pg_ctl="$(find_tool pg_ctl)"; then
    "$pg_ctl" -D "$data_dir" stop -m fast || true
  fi
  if [[ -d "$data_dir" ]]; then
    rm -rf "$data_dir"
  fi
}

case "${1:-}" in
  start) start_cluster ;;
  stop) stop_cluster ;;
  *)
    echo "Usage: bash scripts/dev-postgres.sh start|stop" >&2
    exit 2
    ;;
esac
