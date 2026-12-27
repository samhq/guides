# The workbench

Every tool that every guide's examples, labs and exercises use, in one Docker image, and each
guide's servers beside it. Nothing else to install: no Python, Node.js, Java, Maven or Ruby on
your computer. The guide page *Running the examples in Docker or Codespaces* explains it for
learners; this file is the reference.

| File | What it is |
|---|---|
| `Dockerfile` | the image `ghcr.io/samhq/guides-workbench`, for Intel (amd64) and ARM (arm64) |
| `compose.yaml` | the tools container, and each guide's servers as a profile |
| `requirements.txt` | the Python packages, pinned |
| `bin/` | `publisher`, `validator` and `synthea` (the Java tools), and the container's start script |
| `fhir-packages/` | IPS 2.0.1 and the R4 extensions pack 5.3.0, which the FHIR server installs from these files |
| `dhis2/dhis.conf` | DHIS2's settings for the workbench |
| `postgis/` | the image `ghcr.io/samhq/guides-postgis`: PostgreSQL 16 with PostGIS, for Intel and ARM |

## Use it

You need Docker (Docker Desktop on macOS and Windows) and a copy of this repository.

```bash
cd workbench
docker compose --profile fhir up -d     # the tools and the FHIR guide's servers
docker compose exec tools bash          # a shell, in /workspace: your copy of the repository
```

| Profile | Servers | Address |
|---|---|---|
| (none) | the tools only: enough for the analytics guide and most of the CQL guide | |
| `fhir` | HAPI FHIR 9.0.0 with IPS installed, and the SMART launcher | `localhost:8080/fhir` (also `:8090`), `localhost:9000` |
| `dhis2` | DHIS2 2.43.3 and PostgreSQL with PostGIS, empty (Part 15) | `localhost:8080` |
| `smart` | HAPI FHIR 9.0.0 with clinical reasoning on (Part 13) | `localhost:8080/fhir` |
| `cql` | the same server as `smart` (CQL guide, Parts 3 and 15) | `localhost:8080/fhir` |
| `terminology` | HAPI FHIR 9.0.0 with its search index on (the teaching codes, and Part 11), and WHO's ICD-API (Part 6) | `localhost:8080/fhir`, `localhost:8382` |

Every server shares the tools container's network, so `localhost` inside the container is the
server, exactly as the guides write it, and the same ports are published to your computer, so
`localhost` works in your browser too. Run one guide's servers at a time: several use port 8080.

```bash
docker compose --profile fhir down      # stop; add -v to delete the servers' data as well
docker compose --profile dhis2 up -d    # then start another guide's
```

- **WHO's ICD-API** starts only if you accept WHO's ICD-11 licence. Read the agreement first
  (https://icd.who.int/en/docs/icd11-license.pdf; the terminologies guide, Part 6, "Running the
  ICD-API yourself", says what the setting accepts), then, only if you accept it:
  `ICD_ACCEPT_LICENSE=true docker compose --profile terminology up -d`.
- **DHIS2** needs about 4 GB of memory for itself and its database. On Docker Desktop, raise
  the memory limit under Settings, Resources, if DHIS2 stops while starting.
- **Linux:** files you create from the container belong to user id 1000. If yours is different,
  start with `HOST_UID=$(id -u) HOST_GID=$(id -g) docker compose up -d`.
- **Ports in use:** if something on your computer already uses 8080, 9000, 8000, 8090 or 8382,
  stop it first.

## What is inside

Python 3.12 with the packages in `requirements.txt`; Node.js 22.24 with SUSHI 3.21.1 and the
CQL engine packages from `examples/cql/package-lock.json` (at `/node_modules`, where Node finds
them from any folder); Java 21 (Temurin) and Maven 3.9.11, with Lab C's libraries already
downloaded; the FHIR validator 7.0.10, the IG Publisher 3.0.11, Ruby with Jekyll 4.4.1, and
Synthea v4.0.0, each checked against a SHA-256; and curl, jq, git and socat.

Still fetched from the internet when used: the public servers some chapters use on purpose
(tx.fhir.org, the DHIS2 demo, the public HAPI server), FHIR packages for SUSHI and the IG
Publisher, WHO's immunization package (SMART guide), and the OHDSI sample databases (analytics).

## Build it yourself

```bash
docker build -f workbench/Dockerfile -t ghcr.io/samhq/guides-workbench:2026-12-27 .   # from the top of the repository
```

CI builds and tests both images for both architectures, and publishes them from `main`.
