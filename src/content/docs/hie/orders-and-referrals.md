---
title: "Orders and referrals"
description: "Work that crosses facilities, tracked with FHIR's workflow resources: a laboratory order as a ServiceRequest and a Task, picked up, accepted and completed by the laboratory; a referral to the hospital, completed with its discharge letter."
sidebar:
  order: 14
  label: "14. Orders and referrals"
---

Some exchanges are not "here is a record" but "please do something": test this sample, see this patient. Both sides need to know where the request stands. Has the laboratory received it? Accepted it? Is the result ready? Did the hospital see the patient? FHIR's **workflow** resources describe exactly that.

## Request and task

Two resources do the work:

| Resource | What it says | Who owns it |
|---|---|---|
| **ServiceRequest** | what is wanted, for whom, by whom, and why: "a creatinine test for Nasrin, because of her hypertension" | the requester; it describes the clinical intent and rarely changes |
| **Task** | the work of fulfilling it: who should do it (`owner`), and how far it has got (`status`, `businessStatus`), with the result as `output` | both: the requester creates it, the performer updates it |

The Task points at the ServiceRequest with `focus`. Its `status` follows FHIR's Task state machine; the main path is:

```mermaid
stateDiagram-v2
    state "in-progress" as inprogress
    [*] --> requested
    requested --> accepted
    requested --> rejected
    requested --> cancelled
    accepted --> inprogress
    accepted --> completed
    inprogress --> completed
    inprogress --> failed
```

`businessStatus` adds the details that matter to people but not to the state machine: "specimen received", "admitted", "discharged".

Splitting the request from the task keeps responsibilities clear. The clinic never edits the laboratory's progress, and the laboratory never edits the clinic's order. The FHIR specification's workflow pages describe several ways to combine the two. In this one, the requester creates the Task on a shared server and the performer finds it by searching or subscribing. It suits an exchange well, because the shared record is that server, and the Task becomes a worklist item both sides can see.

## Finding the laboratory

The order has to name its performer. The facility registry knows the laboratory ([Part 10](../the-facility-registry/)), and the Task's `owner` is the laboratory's Organization there:

```python
r = s.get(f"{HIM}/fhir/Organization", params={"identifier": f"{ORG_SYSTEM}|NORTHBROOK-LAB"}).json()
lab_org = f"Organization/{r['entry'][0]['resource']['id']}"
```

The registry also published where the laboratory takes orders, as an Endpoint. In a larger exchange each laboratory might have a different address, or take orders in a different way, and the Endpoint is how a clinic's software finds out.

## The laboratory's worklist

The laboratory finds work with a search, through the exchange:

```http
GET /fhir/Task?owner=Organization/<lab>&status=requested&_sort=authored-on
```

An exchange could also let it subscribe to that search and be told of each new order; this one accepts only subscriptions about one patient ([Part 13](../notifications/#where-notifications-go)), so the laboratory searches. It accepts an order by updating the Task, does the test, sends the result (an Observation and a DiagnosticReport, both `basedOn` the ServiceRequest), and completes the Task with the report as its `output`.

## Run it

```bash
python3 orders.py
```

```text
Riverside orders a creatinine test: ServiceRequest/2753, Task/2754 owned by the district laboratory
the laboratory's waiting tasks include it: True
the laboratory accepts: status accepted (Specimen received)
the laboratory reports DiagnosticReport/2756 and completes the task
Riverside reads Task/2754: completed, output DiagnosticReport/2756: Creatinine slightly above the reference range.

Riverside refers Nasrin to Northbrook DH: ServiceRequest/2757, Task/2758
the hospital accepts, admits, discharges: completed (Discharged), output DocumentReference/2749
```

Both stories follow the same steps:

1. **Riverside places the order**: one transaction with the ServiceRequest and the Task, the patient named by Riverside's number, as always. The mediator resolves her and stamps Riverside as the source.
2. **The laboratory finds it** in its worklist, **accepts** it, **reports** the result, and **completes** the Task with the report as output. Each step is a write through the exchange, as the `northbrook-lab` client, so OpenHIM's log shows the whole story with timestamps.
3. **Riverside reads the Task** and follows its output to the result. Riverside's notification inbox was also told of the report, because of the subscription from [Part 13](../notifications/): the result is a final DiagnosticReport for Nasrin.

The referral is the same with a different owner (the district hospital) and a different output: the discharge letter from [Part 12](../documents/). Order to admission to discharge to letter, all linked.

Each run places a new order and a new referral, with new identifiers: orders are events, and the SHR keeps them all.

## Other ways to do it

- **Messaging.** HL7 version 2 has carried laboratory orders and results for decades (ORM and ORU messages, OML and ORL in newer versions), and many laboratory systems still speak only that. FHIR [Part 28](../../fhir/hl7-v2/) translates them. An exchange often accepts version 2 at its edge and stores FHIR inside.
- **FHIR messaging.** A Bundle of type `message`, with a MessageHeader, sent to a `$process-message` endpoint. Closer to version 2's style: an event, sent to a destination.
- **IHE profiles.** IHE's laboratory profiles describe orders and results in detail, and its **360X** profile describes closed-loop referrals: the referral, its acceptance, the appointment, and the report back.
- **Specialised implementation guides.** Countries and programmes publish their own guides for laboratory orders, for example for HIV viral load testing between clinics and central laboratories, with the exact codes and statuses everyone uses.

Whatever the format, the questions are the ones Task answers: who should do it, where it stands, and what came of it.

[Part 15](../security/) turns to the exchange's defences.

## Things to try

1. Write a short script, as the laboratory, that lists its worklist: every Task it owns with status `requested`, with the test asked for (follow `focus` to the ServiceRequest) and the patient. `orders.py` completes its own orders, so first place one, as Riverside, that stays open:

   ```python
   from common import client
   from orders import LOINC, organization, place

   clinic = client("riverside-clinic")
   place(clinic, {"code": {"coding": [{"system": LOINC, "code": "2160-0", "display": "Creatinine [Mass/volume] in Serum or Plasma"}]}},
         organization(clinic, "NORTHBROOK-LAB"), "my-order-1")
   ```

   <details><summary>What you should see</summary>

   For example:

```python
from common import HIM, client
from orders import organization

lab = client("northbrook-lab")
owner = organization(lab, "NORTHBROOK-LAB")
b = lab.get(f"{HIM}/fhir/Task", params={"owner": owner, "status": "requested", "_include": "Task:focus"}).json()
requests = {f"ServiceRequest/{e['resource']['id']}": e["resource"] for e in b.get("entry", [])
            if e["resource"]["resourceType"] == "ServiceRequest"}
for e in b.get("entry", []):
    t = e["resource"]
    if t["resourceType"] == "Task":
        print(f"Task/{t['id']}", requests[t["focus"]["reference"]]["code"]["coding"][0]["display"], t["for"]["reference"])
```

<!-- check-output dir=examples/hie run="python3 exercises.py orders-and-referrals 1" mask="Task/\d+" mask="Patient/[0-9a-f-]{36}" -->
```text
...
Task/2795 Creatinine [Mass/volume] in Serum or Plasma Patient/796cf88e-b1a1-4672-a9b5-fc0ae967dd0c
```

`_include=Task:focus` brings each Task's ServiceRequest in the same answer, so one request fills the worklist. The patient is `Patient/<EUID>`: to show a name, the laboratory reads the person from the exchange, or asks PIXm for the patient's number in its own system. Ids differ on your run.

   </details>

2. As Southfield General Hospital, try to mark Riverside's laboratory Task `completed`. What happens, and which rule in the mediator decides?

   <details><summary>What you should see</summary>

   `403`, "Task/<id> was written by another facility." `policy.may_change` lets a resource be changed only by the facility that wrote it, and a Task also by the facility that owns it (the laboratory). Southfield is neither, so its update never reaches the shared record. The rule is the difference between a worklist and a free-for-all: anyone who can see a Task could otherwise close someone else's order.

   </details>

3. The laboratory cannot do the test: the sample was haemolysed (its red cells broke open, which spoils many tests). Which Task fields would it set, and what should Riverside see?

   <details><summary>What you should see</summary>

   `status` set to `rejected` if it never accepted the Task, or `failed` once the work was under way (`in-progress`, then could not finish), with `statusReason` saying why ("sample haemolysed") and `businessStatus` for the detail people use ("new sample needed"). The ServiceRequest stays as Riverside wrote it. Riverside, reading the Task or notified of the change, sees that the order did not succeed and why, and can place a new one; nothing is left waiting silently.

   </details>

## Sources

- HL7, [FHIR R4 Task](https://hl7.org/fhir/R4/task.html), [ServiceRequest](https://hl7.org/fhir/R4/servicerequest.html) and the [workflow module](https://hl7.org/fhir/R4/workflow.html), checked 24 December 2026.
- IHE PCC, [360 Exchange Closed Loop Referral (360X)](https://profiles.ihe.net/PCC/360X/), checked 24 December 2026.
- The guide's own runs of `examples/hie/orders.py`, 25 December 2026.
