# reinvent-2026-continuum-supply-chain

A hands-on workshop for two AWS Continuum capabilities launched at re:Invent 2026: **software supply chain (preview)**, which checks open-source packages and MCP servers before they install, and **threat modeling (GA)**, which returns STRIDE threats for a design or a codebase.

Workshop site: **https://anngyn.github.io/reinvent-2026-continuum-supply-chain/**

Part of a series on re:Invent 2026 launches. Workshop 1, a governed fraud-investigation agent built on Athena DuckDB, IAM agent identity, Aurora branching, and AWS Greenlight, is in [reinvent-2026-governed-fraud-agent](https://github.com/anngyn/reinvent-2026-governed-fraud-agent). Part 6 of this workshop threat-models that agent.

## What was run

Everything was run in a sandbox account on 31 December 2026, in `us-east-1`. The outputs on the site are copied from those runs, and the raw files are in [`code/results/`](code/results/) and [`code/threat-model/results/`](code/threat-model/results/).

- 30 package URLs checked with `CreatePackageDecision`, with the malicious-package baseline only and with a deny-only policy in audit mode.
- `cscf` 1.0.2 in front of `npm install`, `pip install`, and an MCP server started with `npx`, including a run in a Region without the service.
- A Kiro CLI coding agent with a `preToolUse` hook that forces installs through `cscf`.
- `cscf npm ci` fail-closed in AWS CodeBuild, one build that passes and one that is blocked.
- A threat model of workshop 1's agent through the AWS Security Agent API, graded threat by threat against that workshop's controls.

What could not be run, and what the account owner has to do about it, is in [BLOCKERS.md](BLOCKERS.md). In short: Continuum's `CreateEnvironment` returned `AccessDeniedException` for an administrator, Continuum for agents and for threats are gated previews, and the threat model job may have billed about $82 if the free trial did not cover it.

## Requirements

- An AWS account you can use for testing, and a profile with admin rights for setup
- AWS CLI 2.43.1 or later (I used 2.44.8), Python 3.11+ with boto3, Node.js with npm
- `us-east-1`, `us-west-2`, or `eu-central-1` for supply chain; `us-east-1` or `us-west-2` for threat modeling
- For part 4: Kiro CLI or another agent with pre-tool hooks
- For part 6: a copy of workshop 1's repository, and a budget for threat modeling ($50 per task-hour at list price; my run was an estimated 1.63 task-hours)

## How to run

Follow the site page by page. The code it uses:

| Path | What it is |
|---|---|
| [`code/check_packages.py`](code/check_packages.py), [`code/packages.txt`](code/packages.txt) | asks for a decision on each purl without installing anything; exits 1 if any would be blocked |
| [`code/policy-audit.json`](code/policy-audit.json) | the deny-only policy: critical and KEV rules in audit mode, one package blocked by name |
| [`code/agent/`](code/agent/) | Kiro CLI agent config and the `require-cscf.sh` hook |
| [`code/pipeline/`](code/pipeline/) | buildspec, CodeBuild role, and a `good` and a `bad` npm project |
| [`code/threat-model/`](code/threat-model/) | Security Agent roles, `watch_job.py` (task-hour estimate), `get_threats.py` (saves the threats) |

```bash
export AWS_REGION=us-east-1
python3 -m venv .venv && .venv/bin/pip install boto3
.venv/bin/python code/check_packages.py code/packages.txt
```

Part 8 deletes everything the workshop creates and shows how each deletion was checked.

## Building the site

The site uses the FCJ Hugo template and needs Hugo 0.128 (newer versions fail on this theme):

```bash
hugo --minify
```

## Notes

- Account IDs are replaced with `<ACCOUNT_ID>` in everything committed.
- Sections marked **My take** are opinions from the run, for the author to edit.
