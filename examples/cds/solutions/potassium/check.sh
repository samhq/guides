#!/usr/bin/env bash
# Checks the answer to Part 12's "Add a service of your own" (potassium and ACE inhibitors).
# It copies the guide's service and value sets into a scratch folder, adds this folder's files
# and the change to server.mjs (server.mjs.diff), and runs every test there: the guide's own
# and the new ones. Nothing in examples/cds is changed. From this folder: bash check.sh
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cds="$(cd "$here/../.." && pwd)"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
mkdir "$scratch/cds"
cp -r "$cds/service" "$cds/terminology" "$scratch/cds/"
rm -f "$scratch/cds/service/feedback.jsonl"
# The service runs the CQL guide's engine, which it finds at ../../cql from its own folder.
ln -s "$(cd "$cds/../cql" && pwd)" "$scratch/cql"
cp -r "$here/service/." "$scratch/cds/service/"
cp "$here/terminology/"*.json "$scratch/cds/terminology/"
(cd "$scratch/cds/service" && git apply -p1 "$here/server.mjs.diff")
cd "$scratch/cds/service" && npm test
