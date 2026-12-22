# PostgreSQL 16 with PostGIS 3, for DHIS2 (DHIS2 guide, Part 15).
# The postgis/postgis image is published for Intel only; this one is built for Intel and ARM
# from the official postgres image, which is published for both.
FROM postgres:16-bookworm
RUN apt-get update \
 && apt-get install -y --no-install-recommends postgresql-16-postgis-3 \
 && rm -rf /var/lib/apt/lists/*
COPY initdb-postgis.sql /docker-entrypoint-initdb.d/10-postgis.sql
