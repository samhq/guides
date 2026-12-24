#!/bin/sh
# Restores DHIS2's Sierra Leone demo database into an empty PostgreSQL, the first time the
# dhis2-demo profile starts (DHIS2 guide, "A copy of the demo on your computer"). The file is
# downloaded by the dhis2-demo-fetch service into the shared volume mounted at /dl.
set -e
file=/dl/dhis2-db-sierra-leone.sql.gz
if [ ! -s "$file" ]; then
  echo "load-demo: $file is missing; did dhis2-demo-fetch fail?" >&2
  exit 1
fi
echo "load-demo: restoring the Sierra Leone demo database (about a minute)"
gunzip -c "$file" | psql -q -v ON_ERROR_STOP=0 -U "$POSTGRES_USER" -d "$POSTGRES_DB" > /dev/null
echo "load-demo: done"
