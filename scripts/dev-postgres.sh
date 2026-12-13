#!/usr/bin/env bash
# Disposable PostgreSQL for TEST_DATABASE_URL on macOS and Linux.
#
#   bash scripts/dev-postgres.sh start
#   bash scripts/dev-postgres.sh stop
#   bash scripts/dev-postgres.sh status
#   bash scripts/dev-postgres.sh clean
#
# start creates or restarts a cluster owned by this script and listens on
# 127.0.0.1 only. stop shuts that cluster down and keeps the data directory
# and server log. clean removes the directory only when the ownership marker
# is present and pg_ctl confirms the server is stopped.
#
# The script never deletes a directory it did not create, and it never stops
# a process that is merely occupying the port.
set -euo pipefail

port="${GENOMIQ_PG_PORT:-55432}"
user_name=snapshot
database_name=genomiq_test
data_dir="${GENOMIQ_PG_DATA_DIR:-${TMPDIR:-/tmp}/genomiq-test-pg}"
marker_name=".genomiq-dev-postgres"
marker_id="genomiq-dev-postgres"

usage() {
  echo "Usage: bash scripts/dev-postgres.sh start|stop|status|clean" >&2
  exit 2
}

refuse_unsafe_path() {
  if [[ -z "$data_dir" || "$data_dir" == "/" || "$data_dir" == "/tmp" || "$data_dir" == "/var" || "$data_dir" == "/usr" || "$data_dir" == "/home" || "$data_dir" == "/Users" ]]; then
    echo "Refusing unsafe PostgreSQL data directory: ${data_dir:-<empty>}" >&2
    exit 1
  fi
  if [[ -L "$data_dir" ]]; then
    echo "Refusing symlink data directory: $data_dir" >&2
    exit 1
  fi
}

print_macos_help() {
  cat >&2 <<'EOF'
PostgreSQL server tools were not found.
initdb, pg_ctl, and createdb must come from the same installation and report the same version.

On macOS with Apple Silicon Homebrew:
  brew install postgresql@16
  export PATH="/opt/homebrew/opt/postgresql@16/bin:$PATH"

On macOS with Intel Homebrew:
  export PATH="/usr/local/opt/postgresql@16/bin:$PATH"

Postgres.app puts the tools in:
  /Applications/Postgres.app/Contents/Versions/16/bin

PyCharm opened from the Dock does not load ~/.zprofile. This script still
looks in the Homebrew and Postgres.app directories above. An existing
PostgreSQL on port 5432 is not used and is not stopped.
EOF
}

version_number() {
  local line
  set +e
  line="$("$1" --version 2>/dev/null)"
  set -e
  if [[ "$line" =~ ([0-9]+([.][0-9]+){1,2}) ]]; then
    printf '%s\n' "${BASH_REMATCH[1]}"
  else
    printf '\n'
  fi
}

dir_has_server_tools() {
  local dir="$1"
  [[ -x "$dir/initdb" && -x "$dir/pg_ctl" && -x "$dir/createdb" ]]
}

versions_match() {
  local dir="$1"
  local initdb_version pg_ctl_version createdb_version
  initdb_version="$(version_number "$dir/initdb")"
  pg_ctl_version="$(version_number "$dir/pg_ctl")"
  createdb_version="$(version_number "$dir/createdb")"
  [[ -n "$initdb_version" && "$initdb_version" == "$pg_ctl_version" && "$pg_ctl_version" == "$createdb_version" ]]
}

select_bindir() {
  local dir version path_dir
  local -a candidates=()
  if [[ -n "${GENOMIQ_PG_BIN:-}" ]]; then
    if dir_has_server_tools "$GENOMIQ_PG_BIN" && versions_match "$GENOMIQ_PG_BIN"; then
      printf '%s\n' "$GENOMIQ_PG_BIN"
      return 0
    fi
    echo "GENOMIQ_PG_BIN is not one PostgreSQL installation with initdb, pg_ctl, and createdb of the same version: $GENOMIQ_PG_BIN" >&2
    return 1
  fi
  local IFS=':'
  for path_dir in ${PATH:-}; do
    if [[ -n "$path_dir" ]]; then
      candidates+=("$path_dir")
    fi
  done
  unset IFS
  for version in 18 17 16; do
    candidates+=(
      "/opt/homebrew/opt/postgresql@${version}/bin"
      "/usr/local/opt/postgresql@${version}/bin"
      "/Applications/Postgres.app/Contents/Versions/${version}/bin"
      "/Library/PostgreSQL/${version}/bin"
      "/usr/lib/postgresql/${version}/bin"
    )
  done
  local seen=":"
  for dir in "${candidates[@]}"; do
    if [[ "$seen" == *":$dir:"* ]]; then
      continue
    fi
    seen="${seen}${dir}:"
    if dir_has_server_tools "$dir" && versions_match "$dir"; then
      printf '%s\n' "$dir"
      return 0
    fi
  done
  return 1
}

require_bindir() {
  local selected
  if ! selected="$(select_bindir)"; then
    print_macos_help
    exit 1
  fi
  bindir="$selected"
  initdb="$bindir/initdb"
  pg_ctl="$bindir/pg_ctl"
  createdb="$bindir/createdb"
}

has_marker() {
  local first=""
  [[ -f "$data_dir/$marker_name" ]] || return 1
  if ! IFS= read -r first < "$data_dir/$marker_name"; then
    first=""
  fi
  first="${first%$'\r'}"
  [[ "$first" == "$marker_id" ]]
}

write_marker() {
  cat > "$data_dir/$marker_name" <<EOF
${marker_id}
schema=1
port=${port}
bind=127.0.0.1
EOF
}

server_state() {
  local code
  set +e
  "$pg_ctl" -D "$data_dir" status >/dev/null 2>&1
  code=$?
  set -e
  if [[ "$code" -eq 0 ]]; then
    printf '%s\n' "running"
  elif [[ "$code" -eq 3 ]]; then
    printf '%s\n' "stopped"
  else
    printf '%s\n' "unknown"
  fi
}

port_open() {
  # Do not stop at the first tool. Git Bash has no lsof, and its bash is
  # built without /dev/tcp, so a busy Windows port would look free.
  if command -v lsof >/dev/null 2>&1; then
    if lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; then
      return 0
    fi
  fi
  if command -v ss >/dev/null 2>&1; then
    if ss -ltn "sport = :${port}" | grep -q ":${port}"; then
      return 0
    fi
  fi
  local py=""
  if command -v python3 >/dev/null 2>&1; then
    py="$(command -v python3)"
  elif command -v python >/dev/null 2>&1; then
    py="$(command -v python)"
  fi
  if [[ -n "$py" ]]; then
    # Bind, not connect. A listener that has not accept()ed still owns the
    # port, and a connect from Windows Python under Git Bash can time out.
    if "$py" -c 'import socket, sys
s = socket.socket()
try:
    s.bind(("127.0.0.1", int(sys.argv[1])))
except OSError:
    sys.exit(0)
finally:
    s.close()
sys.exit(1)' "$port"; then
      return 0
    fi
  fi
  (echo >/dev/tcp/127.0.0.1/"$port") >/dev/null 2>&1
}

verify_loopback() {
  local opts="$data_dir/postmaster.opts"
  local listeners other
  if [[ ! -f "$opts" ]]; then
    echo "Cannot confirm that PostgreSQL listens only on 127.0.0.1: $opts is missing." >&2
    return 1
  fi
  if ! grep -q "127.0.0.1" "$opts"; then
    echo "PostgreSQL did not record a 127.0.0.1 bind address." >&2
    return 1
  fi
  if grep -Eq '(^|[[:space:]])(\*|0\.0\.0\.0)([[:space:]]|$)' "$opts"; then
    echo "PostgreSQL options include a bind address other than 127.0.0.1." >&2
    return 1
  fi
  if command -v lsof >/dev/null 2>&1; then
    set +e
    listeners="$(lsof -nP -iTCP:"$port" -sTCP:LISTEN 2>/dev/null)"
    set -e
    if [[ -n "$listeners" ]]; then
      other=""
      while IFS= read -r row; do
        if [[ "$row" == *"TCP "* && "$row" != *"127.0.0.1:${port}"* ]]; then
          other="${other}${row}"$'\n'
        fi
      done <<EOF
${listeners}
EOF
      if [[ -n "$other" ]]; then
        echo "Port ${port} is not limited to 127.0.0.1:" >&2
        printf '%s\n' "$other" >&2
        return 1
      fi
    fi
  fi
  return 0
}

print_url() {
  echo "TEST_DATABASE_URL=postgresql://${user_name}@127.0.0.1:${port}/${database_name}"
}

fail_after_start() {
  local state
  echo "$1" >&2
  state="$(server_state)"
  if [[ "$state" == "running" ]]; then
    if "$pg_ctl" -D "$data_dir" stop -m fast >/dev/null 2>&1; then
      echo "The test server was stopped. Data was kept: $data_dir" >&2
    else
      echo "The test server is still running. Data was kept: $data_dir" >&2
      echo "Stop it with: bash scripts/dev-postgres.sh stop" >&2
    fi
  else
    echo "Data was kept: $data_dir" >&2
  fi
  exit 1
}

ensure_database() {
  local err
  err="$(mktemp)"
  if "$createdb" -h 127.0.0.1 -p "$port" -U "$user_name" "$database_name" 2>"$err"; then
    rm -f "$err"
    return 0
  fi
  if grep -qi "already exists" "$err"; then
    rm -f "$err"
    return 0
  fi
  cat "$err" >&2
  rm -f "$err"
  return 1
}

configure_new_cluster() {
  printf "\nlisten_addresses = '127.0.0.1'\nport = %s\nunix_socket_directories = '%s'\n" "$port" "$data_dir" >> "$data_dir/postgresql.conf"
  write_marker
}

start_existing_or_new() {
  local state
  if [[ -d "$data_dir" && -f "$data_dir/PG_VERSION" ]]; then
    if ! "$pg_ctl" -D "$data_dir" -l "$data_dir/server.log" -o "-p ${port} -h 127.0.0.1 -c listen_addresses=127.0.0.1" -w start; then
      echo "PostgreSQL did not start. Not reporting success. Data was kept: $data_dir" >&2
      exit 1
    fi
    return 0
  fi
  if ! "$initdb" -D "$data_dir" -U "$user_name" --auth=trust --encoding=UTF8 --locale=C; then
    echo "initdb failed. Not reporting success." >&2
    exit 1
  fi
  configure_new_cluster
  if ! "$pg_ctl" -D "$data_dir" -l "$data_dir/server.log" -o "-p ${port} -h 127.0.0.1 -c listen_addresses=127.0.0.1" -w start; then
    echo "PostgreSQL did not start. Not reporting success. Data was kept: $data_dir" >&2
    exit 1
  fi
  state="$(server_state)"
  if [[ "$state" != "running" ]]; then
    echo "PostgreSQL state after start is ${state}. Not reporting success." >&2
    exit 1
  fi
}

start_cluster() {
  local state
  refuse_unsafe_path
  require_bindir
  if [[ -e "$data_dir" ]] && ! has_marker; then
    echo "Refusing to use $data_dir: it has no ${marker_name} marker, so this script did not create it. Nothing was changed." >&2
    exit 1
  fi
  if port_open; then
    if [[ -d "$data_dir" ]] && has_marker; then
      state="$(server_state)"
      if [[ "$state" == "running" ]] && verify_loopback; then
        print_url
        echo "Test PostgreSQL is already running. Data directory: $data_dir"
        exit 0
      fi
    fi
    echo "Port ${port} is already in use. This script will not stop that process or modify a data directory." >&2
    echo "On macOS, identify the listener with: lsof -nP -iTCP:${port} -sTCP:LISTEN" >&2
    exit 1
  fi
  if [[ -d "$data_dir" ]] && has_marker; then
    state="$(server_state)"
    if [[ "$state" == "unknown" ]]; then
      echo "Refusing to start because the state of $data_dir is unknown. Nothing was changed." >&2
      exit 1
    fi
    if [[ "$state" == "stopped" ]]; then
      if ! "$pg_ctl" -D "$data_dir" -l "$data_dir/server.log" -o "-p ${port} -h 127.0.0.1 -c listen_addresses=127.0.0.1" -w start; then
        echo "PostgreSQL did not start. Not reporting success. Data was kept: $data_dir" >&2
        exit 1
      fi
    fi
  else
    start_existing_or_new
  fi
  if ! verify_loopback; then
    fail_after_start "Listen-address check failed. Not reporting success."
  fi
  if ! ensure_database; then
    fail_after_start "createdb failed. Not reporting success."
  fi
  print_url
  echo "Test PostgreSQL is listening on 127.0.0.1:${port}. Data directory: $data_dir"
}

stop_cluster() {
  local state
  refuse_unsafe_path
  if [[ ! -e "$data_dir" ]]; then
    echo "No test cluster directory: $data_dir"
    exit 0
  fi
  if ! has_marker; then
    echo "Refusing to stop $data_dir: it has no ${marker_name} marker. Nothing was deleted." >&2
    exit 1
  fi
  if ! bindir="$(select_bindir)"; then
    echo "pg_ctl was not found. The data directory was not deleted: $data_dir" >&2
    print_macos_help
    exit 1
  fi
  pg_ctl="$bindir/pg_ctl"
  state="$(server_state)"
  if [[ "$state" == "running" ]]; then
    if ! "$pg_ctl" -D "$data_dir" stop -m fast; then
      echo "PostgreSQL did not stop. The data directory was kept: $data_dir" >&2
      exit 1
    fi
    state="$(server_state)"
  fi
  if [[ "$state" != "stopped" ]]; then
    echo "PostgreSQL state is ${state}. The data directory was kept: $data_dir" >&2
    exit 1
  fi
  echo "Stopped. Data directory kept: $data_dir"
  if [[ -f "$data_dir/server.log" ]]; then
    echo "Server log kept: $data_dir/server.log"
  fi
}

status_cluster() {
  local state
  refuse_unsafe_path
  if [[ ! -e "$data_dir" ]]; then
    echo "absent: $data_dir"
    exit 3
  fi
  if ! has_marker; then
    echo "unmanaged directory (no ${marker_name} marker): $data_dir"
    exit 1
  fi
  if ! bindir="$(select_bindir)"; then
    echo "marker present, but pg_ctl was not found; state unknown: $data_dir"
    exit 1
  fi
  pg_ctl="$bindir/pg_ctl"
  state="$(server_state)"
  echo "state=${state}"
  echo "data_dir=${data_dir}"
  echo "port=${port}"
  echo "bind=127.0.0.1"
  if [[ -f "$data_dir/server.log" ]]; then
    echo "log=${data_dir}/server.log"
  fi
  if [[ "$state" == "running" ]]; then
    print_url
    exit 0
  fi
  if [[ "$state" == "stopped" ]]; then
    exit 3
  fi
  exit 1
}

remove_owned_directory() {
  local resolved parent
  resolved="$(cd "$data_dir" && pwd -P)"
  parent="$(cd "$resolved/.." && pwd -P)"
  if [[ -z "$resolved" || "$resolved" == "/" || "$parent" == "/" || "$resolved" == "$parent" ]]; then
    echo "Refusing to remove unsafe path: ${resolved:-<empty>}" >&2
    exit 1
  fi
  if [[ ! -f "$resolved/$marker_name" ]]; then
    echo "Refusing to remove $resolved: ownership marker is absent." >&2
    exit 1
  fi
  local first=""
  if ! IFS= read -r first < "$resolved/$marker_name"; then
    first=""
  fi
  first="${first%$'\r'}"
  if [[ "$first" != "$marker_id" ]]; then
    echo "Refusing to remove $resolved: ownership marker does not match." >&2
    exit 1
  fi
  find "$resolved" -mindepth 1 -delete
  rmdir "$resolved"
  echo "Removed test cluster: $resolved"
}

clean_cluster() {
  local state
  refuse_unsafe_path
  if [[ ! -e "$data_dir" ]]; then
    echo "Nothing to clean at $data_dir."
    exit 0
  fi
  if ! has_marker; then
    echo "Refusing to clean $data_dir: it has no ${marker_name} marker. Nothing was deleted." >&2
    exit 1
  fi
  if ! bindir="$(select_bindir)"; then
    echo "Cannot confirm the server is stopped because pg_ctl was not found. Nothing was deleted: $data_dir" >&2
    exit 1
  fi
  pg_ctl="$bindir/pg_ctl"
  state="$(server_state)"
  if [[ "$state" == "running" ]]; then
    echo "Refusing to clean a running server at $data_dir. Stop it first. Nothing was deleted." >&2
    exit 1
  fi
  if [[ "$state" != "stopped" ]]; then
    echo "Refusing to clean because the server state is ${state}. Nothing was deleted: $data_dir" >&2
    exit 1
  fi
  remove_owned_directory
}

bindir=""
initdb=""
pg_ctl=""
createdb=""

case "${1:-}" in
  start) start_cluster ;;
  stop) stop_cluster ;;
  status) status_cluster ;;
  clean) clean_cluster ;;
  *) usage ;;
esac
