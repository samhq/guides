# Starts the guide's CDS service in the background, as a page's `node server.mjs` step does, so
# that a page's own command can be run against it: by scripts/check-outputs.py (the pages'
# check-output markers) and by check.py. Source it with the settings the page uses, then run
# the page's command:
#
#   . examples/cds/pages/service.sh REQUIRE_AUTH=false
#   curl -s http://localhost:3300/cds-services | python3 -m json.tool
#
# The service stops when the shell that sourced this script exits. Its output goes to $CDS_LOG
# (default /tmp/cds/service.log), not to the page command's output.
_cds_pages="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CDS_LOG="${CDS_LOG:-/tmp/cds/service.log}"
mkdir -p "$(dirname "$CDS_LOG")"
# An earlier service may still be stopping: wait until port 3300 is free.
for _ in $(seq 1 50); do curl -s -o /dev/null http://localhost:3300/ || break; sleep 0.2; done
(cd "$_cds_pages/../service" && exec env "$@" node server.mjs) > "$CDS_LOG" 2>&1 &
CDS_PID=$!
trap 'kill $CDS_PID 2>/dev/null; wait $CDS_PID 2>/dev/null' EXIT
# It compiles its CQL first: a few seconds, longer on a busy machine, so allow up to three minutes.
for _ in $(seq 1 900); do
  grep -q "^CDS service at" "$CDS_LOG" && break
  kill -0 $CDS_PID 2>/dev/null || break   # it stopped, for example because port 3300 is still taken
  sleep 0.2
done
grep -q "^CDS service at" "$CDS_LOG" || { echo "The service did not start:"; cat "$CDS_LOG"; exit 1; }
