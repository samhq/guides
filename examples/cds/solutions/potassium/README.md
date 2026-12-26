# Answer: potassium and ACE inhibitors

The answer to "Add a service of your own" in Part 12 of the CDS Hooks guide
([Building the service](https://healthdataguides.com/cds-hooks/building-the-service/#add-a-service-of-your-own)).
The files sit where they would go in `examples/cds`:

```
terminology/ace-inhibitors.json            step 1: the value set (lisinopril, 314076)
service/cql/PotassiumAceInhibitor.cql      step 1: the rule
service/services/potassium-ace.mjs         step 2: the module
server.mjs.diff                            step 3: the three lines that register it in server.mjs
service/test/potassium-ace.test.mjs        step 4: the four cases, and discovery
```

To check it without changing `examples/cds`, run `bash check.sh` from this folder. It copies the
service into a scratch folder, adds these files, applies the diff and runs `npm test` there: the
guide's tests and the five new ones. CI runs it on every change.

To try it by hand (step 5), copy the files into `examples/cds`, apply the diff
(`git apply -p1 --directory=examples/cds/service examples/cds/solutions/potassium/server.mjs.diff`
from the root of the repository), add `"lisinopril": ("314076", "lisinopril 10 MG Oral Tablet",
"10 mg by mouth once a day")` to `ORDERABLE` in `client/ehr.py`, and restart the service. Undo it
all with `git checkout examples/cds` and by deleting the copied files.

The rule is for practice only, not clinical advice.
