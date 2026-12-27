---
title: Run the examples without installing anything
description: Every example, lab and exercise in these guides runs in one ready-made workbench, on your computer with Docker or in your browser with GitHub Codespaces. No Python, Node.js, Java or other tools to install.
template: splash
---

The guides' examples use Python, Node.js, Java, Maven, SUSHI, the FHIR validator, the IG Publisher, Ruby and Jekyll, and Synthea, at particular versions, and several need a server: HAPI FHIR, DHIS2, the SMART launcher. You can install all of that yourself, and each guide says how. Or you can use the **workbench**: one container image with every tool already installed, at the versions the guides were tested with, and each guide's servers beside it. Its checks run on every change to the site, so it always works with the guides as they are.

There are two ways to use it.

| | On your computer, with Docker | In your browser, with GitHub Codespaces |
|---|---|---|
| You need | Docker, and a copy of the guides' repository | A free GitHub account |
| What runs where | Everything on your computer | Everything on a virtual machine GitHub runs for you |
| First start | Downloads about 1 GB, once | A few minutes |
| Cost | Free | Free up to a monthly allowance, then billed to you (below) |
| Works on | Windows, macOS (Intel and Apple Silicon) and Linux | Any browser |

## On your computer, with Docker

1. Install [Docker Desktop](https://docs.docker.com/get-started/get-docker/) (on Linux, Docker Engine is enough).
2. Get the repository: `git clone https://github.com/samhq/guides`, or download it as a ZIP from [github.com/samhq/guides](https://github.com/samhq/guides) and unpack it.
3. Start the workbench with the servers of the guide you are reading, then open a shell in it:

```bash
cd guides/workbench
docker compose --profile fhir up -d     # the tools, and the FHIR guide's servers
docker compose exec tools bash          # a shell with every tool, in your copy of the repository
```

Then follow the guide as written: every command works unchanged, including the `localhost` addresses. The shell starts in your copy of the repository, so the files you edit stay on your computer, and you can open them in your usual editor at the same time.

| Guide | Profile | What it starts |
|---|---|---|
| FHIR | `fhir` | HAPI FHIR at `localhost:8080/fhir`, with IPS installed and IPS generation (`$summary`) switched on, and the SMART launcher at `localhost:9000` |
| CQL | `cql` | HAPI FHIR with clinical reasoning at `localhost:8080/fhir`, for Parts 3 and 15 |
| DHIS2 | `dhis2` | an empty DHIS2 2.43.3 at `localhost:8080`, for Part 15; the other parts use the public demo |
| DHIS2, optional | `dhis2-demo` | a copy of the public demo (Sierra Leone, 2.43.3) at `localhost:8080`, for Parts 2 to 14 when the demo's analytics are down or you want to write data; about 9 GB of disk and 6 to 8 GB of memory ([DHIS2 guide](../dhis2/#a-copy-of-the-demo-on-your-computer)) |
| WHO SMART Guidelines | `smart` | HAPI FHIR with clinical reasoning, at `localhost:8080/fhir`, for Part 13 |
| Clinical terminologies | `terminology` | HAPI FHIR at `localhost:8080/fhir`, for the invented teaching codes (Parts 2, 3, 10 and 12) and Part 11, and WHO's ICD-API at `localhost:8382`, for Part 6 |
| Analytics and privacy | none: `docker compose up -d` | the tools only |
| CDS Hooks | `cds` | HAPI FHIR with clinical reasoning, at `localhost:8080/fhir`; you start the CDS service yourself, on `localhost:3300` |
| DICOM | `dicom` | Orthanc at `localhost:8042`, with the OHIF viewer at `localhost:8042/ohif/` and classic DICOM on port 4242, and HAPI FHIR at `localhost:8080/fhir`, for Part 12 |
| HIE | `hie` | OpenHIM (the exchange at `localhost:5001`, its API at `localhost:8085`, its console at `localhost:9010`) with MongoDB, the shared health record at `localhost:8080/fhir` and the client registry at `localhost:8084/fhir`; you configure it with `setup.py` and start the mediator yourself |

To stop, or to switch to another guide (several use port 8080, so run one guide's servers at a time):

```bash
docker compose --profile fhir down      # add -v to delete the servers' data as well
docker compose --profile dhis2 up -d
```

Good to know:

- **WHO's ICD-API** starts only once you accept WHO's ICD-11 licence. Read the [ICD-11 licence agreement](https://icd.who.int/en/docs/icd11-license.pdf) first, and the terminologies guide's [Running the ICD-API yourself](../terminology/icd-10-and-icd-11/#running-the-icd-api-yourself) on what the setting accepts; then, only if you accept it: `ICD_ACCEPT_LICENSE=true docker compose --profile terminology up -d`. The guide's other labs do not need it.
- **Servers take a while to start.** `up -d` returns before they answer. The FHIR server needs a minute or two, sometimes more; until then, labs fail with *Connection refused*. From the workbench shell, `curl -s -o /dev/null -w '%{http_code}\n' http://localhost:8080/fhir/metadata` prints `200` once it answers.
- **DHIS2** needs about 4 GB of memory. On Docker Desktop, raise the limit under Settings, Resources, if DHIS2 stops while it starts.
- **Ports.** The workbench uses ports 8080, 8090, 9000, 8000, 8382, 3300, 8042, 4242, 8084, 8085, 5001, 5443 and 9010 on your computer. Stop anything else using them first. They are open only to your own computer (`127.0.0.1`), not to the rest of your network: the lab servers have no real access control and hold whatever you load into them. Keep it that way, and keep the same rule for servers you start with `docker run` (`-p 127.0.0.1:8080:8080`).
- **Linux.** Files you create from the workbench belong to user id 1000. If yours is different (`id -u`), start with `HOST_UID=$(id -u) HOST_GID=$(id -g) docker compose up -d`.
- **Commands that start servers.** Where a guide tells you to run `docker run` or `docker compose up` to start a server, the workbench's profile has already started it. Skip that step.

## In your browser, with GitHub Codespaces

Open the guide you are reading. GitHub builds the codespace from the repository, starts the guide's servers, and opens Visual Studio Code in your browser, with a terminal inside the workbench:

| Guide | Open it | Machine |
|---|---|---|
| FHIR | [Open in Codespaces](https://codespaces.new/samhq/guides?devcontainer_path=.devcontainer/fhir/devcontainer.json) | 2 cores |
| CQL | [Open in Codespaces](https://codespaces.new/samhq/guides?devcontainer_path=.devcontainer/cql/devcontainer.json) | 2 cores |
| DHIS2 | [Open in Codespaces](https://codespaces.new/samhq/guides?devcontainer_path=.devcontainer/dhis2/devcontainer.json) | 4 cores |
| WHO SMART Guidelines | [Open in Codespaces](https://codespaces.new/samhq/guides?devcontainer_path=.devcontainer/smart/devcontainer.json) | 2 cores |
| Clinical terminologies | [Open in Codespaces](https://codespaces.new/samhq/guides?devcontainer_path=.devcontainer/terminology/devcontainer.json) | 2 cores |
| Analytics and privacy | [Open in Codespaces](https://codespaces.new/samhq/guides?devcontainer_path=.devcontainer/analytics/devcontainer.json) | 2 cores |
| CDS Hooks | [Open in Codespaces](https://codespaces.new/samhq/guides?devcontainer_path=.devcontainer/cds/devcontainer.json) | 2 cores |
| DICOM | [Open in Codespaces](https://codespaces.new/samhq/guides?devcontainer_path=.devcontainer/dicom/devcontainer.json) | 2 cores |
| HIE | [Open in Codespaces](https://codespaces.new/samhq/guides?devcontainer_path=.devcontainer/hie/devcontainer.json) | 2 cores |

The servers' ports are forwarded for you: open them from the **Ports** tab, next to the terminal.

**What it costs.** Codespaces belongs to GitHub, and you pay GitHub, not these guides, for what you use. A free GitHub account includes 120 "core hours" of codespace time and 15 GB of storage each month. A 2-core codespace uses 2 core hours for each hour it runs, so the allowance is about 60 hours a month; the 4-core codespace for DHIS2 uses it twice as fast, about 30 hours. Storage counts for as long as a codespace exists, running or stopped. Beyond the allowance, GitHub charges only if you have set up a payment method; without one, you simply cannot use more until the next month. To keep within it:

- **Stop** a codespace when you finish (in VS Code: the Codespaces menu, bottom left, then *Stop Current Codespace*). It also stops by itself after a period without activity.
- **Delete** codespaces you no longer need, at [github.com/codespaces](https://github.com/codespaces).
- Check your usage in your GitHub settings, under Billing.

Two parts work differently in Codespaces:

- **FHIR guide, [Part 22](../fhir/smart-app-launch/).** Launching the app in a browser relies on `localhost` addresses. Codespaces in a web browser gives forwarded ports addresses of their own, so for that step open the codespace in Visual Studio Code on your desktop, which forwards real `localhost` ports, or run the workbench on your computer. The automatic checks (`python3 run.py`) work everywhere.
- **Terminologies guide, Part 6.** WHO's ICD-API is not started in Codespaces, because it needs you to accept WHO's licence first. Use WHO's hosted API, as the part describes, or the workbench on your computer.

## What is in the workbench

| Tool | Version |
|---|---|
| Python | 3.12 |
| Python packages: requests, fhir.resources, fhirpy, cryptography (FHIR, CDS Hooks, HIE); openpyxl (SMART Guidelines); DuckDB, fhirpathpy, pysof, scikit-learn, SciPy (analytics); pydicom, pynetdicom, highdicom, dicomweb-client, NumPy, Pillow (DICOM); Splink (HIE) | 2.34.2, 8.4.0, 2.3.3, 51.0.1; 3.1.5; 2.0.1, 3.0.3, 0.2.13, 1.10.0, 1.18.1; 3.0.2, 3.0.4, 0.29.1, 0.62.0, 2.5.5, 13.0.0; 5.0.0 |
| Node.js, with SUSHI and the CQL engine | 22.24, SUSHI 3.21.1 |
| Java (Temurin) and Maven, with Lab C's libraries | 21, Maven 3.9.11 |
| FHIR validator, IG Publisher | 7.0.10, 3.0.11 |
| Ruby and Jekyll | Jekyll 4.4.1 |
| Synthea | v4.0.0 |
| curl, jq, git | |

A few things still come from the internet when you use them: the public servers some parts use on purpose (tx.fhir.org, the DHIS2 demo, the public HAPI server), FHIR packages that SUSHI and the IG Publisher download, WHO's immunisation package in the SMART Guidelines guide, and the OHDSI sample databases and the SQL on FHIR test suite (cloned from GitHub on first use) in the analytics guide.

The workbench is built from [`workbench/`](https://github.com/samhq/guides/tree/main/workbench) in the repository, for Intel and ARM computers; its README has the details. The image is `ghcr.io/samhq/guides-workbench`, and `workbench/compose.yaml` names the version that matches your copy of the guides by its date (`guides-workbench:2026-12-27`). After you update your copy with `git pull`, run `docker compose pull` in `workbench/` to get the matching image.

## Sources

- GitHub Docs, [How use of GitHub Codespaces is measured](https://docs.github.com/en/billing/concepts/product-billing/github-codespaces): the monthly allowance for personal accounts and how core hours are counted. Checked December 2026.
