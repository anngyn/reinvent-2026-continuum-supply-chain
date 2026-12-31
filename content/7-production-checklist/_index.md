---
title: "Production checklist"
weight: 7
chapter: false
pre: "<b>7. </b>"
---

Each item comes from something that happened in parts 3 to 6.

### Supply chain

- **Set the Region for `cscf` explicitly** (`AWS_REGION=us-east-1`, `us-west-2`, or `eu-central-1`). In `us-east-2` it installed a package with no verdict and only exit code 3 said so.
- **Run fail-closed wherever nobody watches the output**: CI, agents, scheduled jobs. `CSCF_FAIL_CLOSED=1` turned the 44-second fail-open install into an 8.7-second block.
- **Treat exit code 3 as a failure** in every script that calls `cscf`.
- **Make CI the gate that can't be skipped.** Run `cscf npm ci` from an empty cache with a build role that has only `continuum:CreatePackageDecision`, so a build can't change its own policy.
- **Clear npm caches after adding a block.** A cached package skips the check and `cscf` still exits 0 (`~/.npm/_npx` and `~/.npm/_cacache`).
- **Keep uv, pnpm, yarn, and bun out of agent shells**, or accept that their installs are unchecked: `cscf` refuses to wrap them.
- **Normalize PyPI names before calling the API yourself.** `awslabs.aws-documentation-mcp-server` and `jeIlyfish` were rejected as not canonical.
- **Start severity and KEV rules in audit mode** and read the matches for a few weeks. `INSPECTOR_SEVERITY AT_LEAST CRITICAL` flagged the current lodash, and the KEV rule matched two packages whose CVEs aren't in the CISA feed.
- **Don't count on the baseline for typosquats or old incidents.** It denied the four packages in my set that have a `MAL-` record in OSV and allowed the eight bad ones that don't, including event-stream 3.3.6, ua-parser-js 0.7.29, and crossenv.
- **Look up advisories by CVE.** `get-vulnerability` didn't find crossenv's GHSA ID but did find its CVE.
- **Pin MCP server versions** in agent configs (`npx -y pkg@x.y.z`), so a new malicious release isn't picked up on the next start.

### Coding agents

- **Enforce with a hook, explain in the prompt.** The hook alone made the agent stop and ask; the hook plus one sentence in the agent prompt made it use `cscf` and report the block without trying another way.
- **Wrap MCP servers in `cscf` with `CSCF_FAIL_CLOSED=1`** in the server's own `env`, not just the shell's.

### Threat modeling

- **Write the scope document as a description of the system.** A hypothetical "backfill job" in workshop 1's prose became a component with three threats built on it.
- **Budget for checking every threat by hand.** All 20 came back with empty `evidence`, so none points at a file or a line.
- **Check the task-hours before and after.** The API gives no total. Sum the task durations, or read the Continuum console's Jobs tab.
- **Confirm the free trial applies before the first job.** Mine was an estimated $81.66 at list price, and the trial's start condition mentions penetration tests, not threat models.

### For workshop 1's agent, from the threat model

- Attach a resource-based policy to each AgentCore runtime so only the alerting principal can invoke it.
- Cap refunds per card and per case, not only per call: three refunds of $400 pass `policy_6`.
- Don't let a caller-chosen session name decide branch ownership: anyone who can assume the CI role with the same session name owns the same branches. Use one role per owner, or a principal tag the caller can't set.
- Check `card_id` and `verdict` in `file_case_report`, not only in `investigate_card`.
- Pin the agent's dependencies with a lock file, and package it through `cscf`.
- Make `cleanup.sh` exit non-zero when any delete fails.
