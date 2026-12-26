---
title: "Your exchange"
description: "Start the whole Northbrook exchange: OpenHIM and its console, the shared health record and the client registry. Configure it with one command, make the district's records, start the mediator, and send a first request through the front door."
sidebar:
  order: 3
  label: "3. Your exchange"
---

This part starts everything the rest of the guide uses, and sends one request through it. Later parts explain each piece; here the aim is a running exchange.

## Start the servers

In the workbench, from the repository's `workbench` folder:

```bash
docker compose --profile hie up -d
docker compose exec tools bash
cd examples/hie
```

Without the workbench, from the top of the repository:

```bash
docker compose -f examples/hie/docker-compose.yml up -d
export HIE_CALLBACK_HOST=host.docker.internal
cd examples/hie
```

The second line matters only without the workbench. There, the servers run in Docker and your Python programs run on your computer, so OpenHIM has to reach your programs at `host.docker.internal` rather than `localhost`. In the workbench, everything shares one `localhost`.

Five servers start:

| Server | What it is | Address |
|---|---|---|
| `openhim` | OpenHIM 8.5.0, the interoperability layer: the front door on port 5001 (HTTPS on 5443), and its management API on 8085 (HTTPS) | `http://localhost:5001` |
| `openhim-console` | OpenHIM's web console | `http://localhost:9010` |
| `openhim-db` | MongoDB 7.0, where OpenHIM keeps its configuration and its log | (not published) |
| `shr` | HAPI FHIR 9.0.0: the shared health record, and the facility registry | `http://localhost:8080/fhir` |
| `client-registry` | HAPI FHIR 9.0.0 with MDM switched on: the client registry | `http://localhost:8084/fhir` |

Together they use about 3 GB of memory, and about 3.5 GB at their busiest, while [Part 9](../the-client-registry/) loads the district into the client registry (each FHIR server can grow to 1.5 GB). The two FHIR servers take a minute or two to start; wait until both answer:

```bash
until curl -sf localhost:8080/fhir/metadata >/dev/null && curl -sf localhost:8084/fhir/metadata >/dev/null; do sleep 5; done; echo ready
```

:::note[OpenHIM's versions]
OpenHIM's latest release on GitHub is 8.5.0, from September 2024. Docker Hub also has an 8.5.1 image, but for Intel processors only; 8.5.0 has images for both Intel and ARM (Apple Silicon, Raspberry Pi 5), so the workbench uses it. The console is 1.18.2. OpenHIM's own example setup uses MongoDB 4.0, which is long out of support; the workbench uses MongoDB 7.0, which OpenHIM 8.5 works with in every lab here. More than two years without a release matters when you choose a platform; [Part 18](../in-production/#how-alive-is-it) weighs it.
:::

## Configure the exchange

One script configures OpenHIM: who may connect, and where each request goes.

```bash
python3 setup.py
```

```text
replaced OpenHIM's first-run root password (see .secrets.json)
client  riverside-clinic   created  roles ['facility']
client  northbrook-dh      created  roles ['facility']
client  southfield-gh      created  roles ['facility']
client  northbrook-lab     created  roles ['lab']
client  shr-notifier       created  roles ['notifier']
client  data-steward       created  roles ['steward']
channel Client registry: patients              created
channel Client registry: data steward          created
channel Facility registry: read                created
channel Facility registry: changes             created
channel Shared health record                   created
channel Notifications: riverside-clinic        created
channel Notifications: northbrook-dh           created
channel Notifications: southfield-gh           created
channel Notifications: northbrook-lab          created

identity provider: signs user tokens with out/idp/signing-key.pem; the exchange trusts out/idp/public-key.pem
The exchange is at http://localhost:5001/fhir; the console at http://localhost:9010
```

It did four things:

1. **Replaced OpenHIM's root password.** Every OpenHIM installation starts with the same administrator, `root@openhim.org`, and the same password, which is printed in OpenHIM's documentation. Anyone who can reach port 8085 could log in. The script sets a random password instead.
2. **Created a client for every system that connects**: the three facilities, the laboratory, the shared health record (which sends notifications), and the client registry's data steward. Each has a random password and a role. [Part 4](../the-interoperability-layer/) explains clients and roles.
3. **Created the channels**: which paths go where, and which roles may use each. Also Part 4.
4. **Made a signing key for a stand-in identity provider**, which [Part 16](../consent/) uses to say which person at a facility is asking. The key is in `out/idp/`, which Git also ignores.

The passwords are in `.secrets.json`, in the same folder. Only you can read the file, and the repository's `.gitignore` keeps it out of Git. The examples read it; you need it only to log in to the console. Run `setup.py` again at any time: it updates what exists and creates what is missing.

## Make the district's records

```bash
python3 data/generate.py
```

```text
2000 people, 2000 with at least one registration, 3177 registrations
  RIVERSIDE       1264 registrations
  NORTHBROOK-DH   1087 registrations
  SOUTHFIELD-GH    826 registrations
wrote data/out/records.csv, truth.csv and 3177 Patient files
```

The same seed gives the same people every time. [Part 6](../patient-identity/) looks at them closely.

## Start the mediator

The **mediator** is a small Python web service that OpenHIM sends most requests to. It finds out who each patient is before anything reaches the shared record. [Part 5](../mediators/) takes it apart; for now, start it and leave it running:

```bash
mkdir -p out
python3 mediator/server.py > out/mediator.log 2>&1 &
sleep 2; cat out/mediator.log
```

```text
registered with OpenHIM as urn:mediator:northbrook-hie
listening on port 8500
```

The `&` runs it in the background of the same shell, and `> out/mediator.log` sends its log to a file: it writes a line for every request, thousands of them once [Part 9](../the-client-registry/) loads the district, and they would otherwise appear among your commands. To watch it, run `tail -f out/mediator.log` in a second shell (`docker compose exec tools bash` again); Ctrl-C stops watching, not the mediator.

## A first request

Facilities call the exchange at its front door, `http://localhost:5001`, with their own name and password. Try it as Riverside Clinic, asking the facility registry how many organisations it knows:

```bash
PASS=$(python3 -c "import json; print(json.load(open('.secrets.json'))['clients']['riverside-clinic'])")
curl -s -u "riverside-clinic:$PASS" "localhost:5001/fhir/Organization?_summary=count" | python3 -c "import sys, json; print(json.load(sys.stdin)['total'])"
```

```text
0
```

None yet: [Part 10](../the-facility-registry/) loads them. Now the same request with a wrong password:

```bash
curl -s -o /dev/null -w "%{http_code}\n" -u "riverside-clinic:guess" "localhost:5001/fhir/Organization"
```

```text
401
```

The request never reached the FHIR server. OpenHIM checked the password first.

## The console

OpenHIM's console is a web page that talks to OpenHIM's API, on port 8085, from your browser. The API speaks HTTPS only, with a certificate your browser does not trust: OpenHIM's built-in one, and after [Part 15](../security/) one from the exchange's own test CA. So, once (and again after Part 15):

1. Open <https://localhost:8085/heartbeat>. Your browser warns that the connection is not private. Choose to continue to localhost (in Chrome: *Advanced*, then *Proceed to localhost*). You see a line of JSON.
2. Open <http://localhost:9010> and log in as `root@openhim.org`, with the `root` password from `.secrets.json`.

Accept the warning only for `localhost`, and only for this. The examples do the same in code: they accept the API's certificate on `localhost` without checking it (`API_VERIFY` in `common.py`). To make them check it after Part 15, set `HIE_HIM_API_CA=out/tls/ca.pem`.

The console shows the same configuration and log that the scripts use: clients, channels, mediators, and every transaction that crossed the front door, including the one you just sent.

![OpenHIM's console: the Northbrook channels, with their URL patterns and the roles allowed on each](../../../assets/hie/console-channels.png)

One more thing the console does: its page loads Google's analytics script, with a placeholder account ID (`UA-XXXXX-X`) left from a template, so your browser contacts Google each time you open the console. A real exchange would remove the script from the console's `index.html`.

In GitHub Codespaces in a browser tab, your browser cannot reach the codespace's `localhost`, so the console cannot load its data. Open the codespace in VS Code on your computer instead, which forwards the ports to your `localhost`, or use the API from the terminal, as the examples do.

## Starting again

To throw everything away and start from nothing, including OpenHIM's log and both FHIR servers' data:

```bash
docker compose --profile hie down -v          # in the workbench folder
rm -f ../examples/hie/.secrets.json
```

Delete `.secrets.json` only together with OpenHIM's data: OpenHIM keeps the passwords' hashes, and `setup.py` will refuse to guess.

## Things to try

1. Send the first request again as the data steward, and then as `shr-notifier`, each with its own password from `.secrets.json`. What answers do you get, and why?

   <details><summary>What you should see</summary>

   The data steward gets `200` and a count: its role, `steward`, is allowed on the facility registry's read channel ([Part 4](../the-interoperability-layer/)). At this point the count is 0; after [Part 10](../the-facility-registry/) it is 9. `shr-notifier` gets `401`, although its password is right: its role, `notifier`, is allowed only on the notification channels, and OpenHIM answers a client on a channel it may not use exactly as it answers a wrong password.

   </details>

2. Stop the mediator (`kill %1`, or `pkill -f mediator/server.py`) and ask the exchange, as Riverside, for a patient: `curl -s -u "riverside-clinic:$PASS" "localhost:5001/fhir/Patient?given=Nasrin&family=Akter" -o /dev/null -w "%{http_code}\n"`. Then start the mediator again as above.

   <details><summary>What you should see</summary>

   `500`, with the body "An internal server error occurred". OpenHIM accepted Riverside, matched the patients channel, and could not reach the mediator on port 8500. The transaction is in OpenHIM's log with the status **Failed**, so support staff can see it, and re-run it once the mediator is back ([Part 4](../the-interoperability-layer/) does).

   </details>

3. Write a few lines of Python that print the name of every OpenHIM client and its roles, using `admin()` and `HIM_API` from `common.py` (the API's path is `/clients`).

   <details><summary>What you should see</summary>

   For example:

```python
from common import HIM_API, admin

for c in admin().get(f"{HIM_API}/clients").json():
    print(f"{c['clientID']:18} {c['roles']}")
```

<!-- check-output dir=examples/hie run="python3 exercises.py your-exchange 3" -->
```text
riverside-clinic   ['facility']
northbrook-dh      ['facility']
southfield-gh      ['facility']
northbrook-lab     ['lab']
shr-notifier       ['notifier']
data-steward       ['steward']
```

Save it in `examples/hie` (where `common.py` is) and run it there. The API never returns the passwords, only their salted hashes.

   </details>

## Sources

- OpenHIM, [releases of openhim-core](https://github.com/jembi/openhim-core-js/releases) (8.5.0, 16 September 2024) and [documentation](https://openhim.org/docs/introduction/about), checked 24 December 2026.
- HAPI FHIR, [JPA server starter releases](https://github.com/hapifhir/hapi-fhir-jpaserver-starter/releases) (`image/v9.0.0-1`), checked 24 December 2026.
- The guide's own runs of `examples/hie` (`setup.py`, `data/generate.py`, the mediator), 25 December 2026; [Sources](../sources/) lists the versions.
