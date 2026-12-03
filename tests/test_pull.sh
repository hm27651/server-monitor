#!/usr/bin/env bash
set -eu
source "$(dirname "$0")/../master/pull_agent_data.sh"
fixture=$(mktemp -d)
trap 'rm -rf -- "$fixture"' EXIT
STAGING_DIR="$fixture/staging"
remote="$fixture/remote"
mkdir "$remote"
printf '{}\n' > "$remote/data_A.json"
printf '{}\n' > "$remote/data_B.json"
CLEAN_REMOTE=1
validate_ssh_key() { return 0; }
ssh_remote() { bash -c "$1"; }
scp() {
    local src="${@: -2:1}"
    printf '{}\n' > "$remote/data_C.json"
    [[ "$src" != */data_B.json ]] || return 1
    cp "${src#*:}" "${@: -1}"
}
if pull_from_node node user host 22 key "$remote"; then exit 1; fi
test -f "$remote/data_B.json"
test -f "$remote/data_C.json"
test ! -e "$STAGING_DIR/node/data_B.json"
scp() { local src="${@: -2:1}"; cp "${src#*:}" "${@: -1}"; }
pull_from_node node user host 22 key "$remote"
test -f "$STAGING_DIR/node/data_A.json"
test -f "$STAGING_DIR/node/data_B.json"
test -f "$STAGING_DIR/node/data_C.json"
