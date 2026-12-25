# Reviewing the guides

The guides are reviewed by AI agents playing two roles:

- an **expert** per guide, who reads every page and the code behind it, checks claims against
  primary sources, and reviews how the guide relates to the others ([expert.md](expert.md));
- a **learner** per guide, a developer new to health data who reads every page in order and runs
  every lab and exercise in the workbench ([learner.md](learner.md));
- one **cross-guide expert**, who reviews the site as a whole: learning paths, overlaps,
  contradictions, versions and coverage across guides.

All agents follow [brief.md](brief.md). Reviews are report-only: nothing in the repository
changes during a run. Fixes come afterwards, in a plan Samiul approves.

## When

- About every three months. A scheduled task asks Samiul two days before each quarterly run
  (22 March, June, September and December) and runs nothing until he answers "run".
- After a new guide is added.
- After a large addition to an existing guide (several new parts, or a rewrite).

For a new guide or a large addition, a partial run is fine: the expert and learner for the
changed guides, plus the cross-guide expert.

## How to run a review

1. **Prepare.** Clone the repository fresh (`$REPO`). Read [AUTHORING.md](../AUTHORING.md) and the
   [run log](#run-log) below. Note the commit you are reviewing.
   Paste [sources.txt](sources.txt) into the first message of the run. Links the person pastes are
   fetched without an approval card, and so are links from those pages to other pages on the same
   site, so the agents can check facts without stopping for approval at every page. Run the review
   in Auto mode if it is available. Add a site to sources.txt when a review keeps asking for it.
2. **Workbench.** Start Docker. Pull the published image, as readers do. If it cannot be pulled,
   build it locally (next section).
3. **Experts.** Start one expert agent per guide, plus the cross-guide expert. They can run in
   parallel: they read, they do not run labs. Each writes `/tmp/review/<guide>-expert.md`, and the
   cross-guide expert `/tmp/review/cross-guide-expert.md`. Give each its guide's row from the table
   in [brief.md](brief.md) and the date of the previous run.
4. **Learners.** Start one learner agent per guide, **one at a time**, because they share the
   Docker host and the examples folders. Order, for a reader new to everything: FHIR,
   terminologies, CQL, CDS Hooks, HIE, DHIS2, SMART Guidelines, analytics, DICOM. Each writes
   `/tmp/review/<guide>-learner.md`. Before each learner, check `docker ps` shows nothing left over,
   and `git status` is clean.
5. **Pass leads between agents.** When an expert finds something that touches another guide, pass
   it to that guide's expert or the cross-guide expert to check.
6. **Check the findings.** Before writing anything up, check every critical finding yourself, in
   the repository or by running it, and spot-check the majors. Drop findings that do not hold, and
   say so.
7. **Write up.** One document per guide (findings by severity, the learner's "could not do" list,
   gaps in coverage) and one cross-guide document (summary, themes across guides, gaps table,
   learning paths). Samiul comments on them; his decisions go into the fix plan.
8. **Clean up.** `docker compose ... down -v` for every profile; delete the review's scratch
   folders, any local build folder (it holds a proxy certificate) and lab outputs in gitignored
   folders. `git status` must be clean. Then add a row to the run log, in the commit that starts
   the fixes.

### If the published workbench image cannot be pulled

Some workspaces cannot reach ghcr.io and reach the internet only through a proxy with its own
certificate. Then build the image locally with [tools/local_workbench.py](tools/local_workbench.py):

```bash
python3 review/tools/local_workbench.py --ca /path/to/proxy-ca.crt --skip maven,jekyll
```

It writes a modified Dockerfile, a build context and a Compose overlay to a scratch folder outside
the repository, and prints the build and `docker compose` commands to give the learners.
`--skip` leaves out steps whose downloads the proxy blocks; the learners record the labs that need
them (the FHIR Java lab needs Maven) under "Environment limits". Never commit the proxy's
certificate.

## Run log

| Date | Commit | Scope | Findings (critical / major / minor) | Fixed in |
|---|---|---|---|---|
| 24 December 2026 | 68521f1 | All nine guides: 9 experts, 9 learners, cross-guide expert | 12 / 118 / 220 | Commits after 68521f1, up to 8401793 |
| 25 December 2026 | 8401793 | All nine guides: 9 experts, 9 learners, cross-guide expert | 6 / 69 / 216 | In progress: correctness round (fix, cut or rule change only; new content to a backlog) |
