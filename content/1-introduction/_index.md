---
title: "Introduction"
weight: 1
chapter: false
pre: "<b>1. </b>"
---

### The problem

Coding agents install packages and start MCP servers on their own. An agent that types `npm install` or `npx -y some-mcp-server` picks a name and a version, and nobody reviews each one. In September 2025, `postmark-mcp` 1.0.16 shipped a one-line change that blind-copied every email it sent to an attacker. An agent that started it with `npx -y postmark-mcp` and no version got the new release on its next start.

AWS Continuum, launched at re:Invent 2026, has two capabilities aimed at this kind of risk:

- **Software supply chain (preview)** checks each open-source package or MCP server before it installs, and blocks the ones Amazon's threat intelligence lists as malicious, plus anything your own deny rules match.
- **Threat modeling (GA)** reads a design or source code and returns STRIDE threats with severities and recommendations.

This workshop runs both against real things: 30 package names, a laptop `npm install`, a CodeBuild pipeline, a Kiro CLI coding agent with an MCP server, and the fraud-investigation agent from [workshop 1](https://anngyn.github.io/reinvent-2026-governed-fraud-agent/). Every command on these pages was run in a sandbox account on 31 December 2026, and the outputs are copied from those runs. The raw output files are in [`code/results/`](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/tree/main/code/results) and [`code/threat-model/results/`](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/tree/main/code/threat-model/results).

### What you build

![What this workshop wires up, all in us-east-1](/images/1/architecture.png)

| Part | What it does |
|---|---|
| 3. Check packages | asks for decisions on 30 purls without installing anything, then adds a deny-only policy in audit mode |
| 4. Coding agent | puts `cscf` in front of npm, pip, and an MCP server, then behind a Kiro CLI agent with a hook |
| 5. Build pipeline | runs `cscf npm ci` fail-closed in CodeBuild, with a role that can do one Continuum action |
| 6. Threat modeling | threat-models workshop 1's agent and grades the 20 threats against that workshop's controls |

### What didn't work

- Continuum's own environment, which threat modeling and code scanning need, could not be created: `CreateEnvironment` returned `AccessDeniedException` for an administrator. Part 6 ran threat modeling through the AWS Security Agent API instead, which the docs describe as the same service.
- Continuum for agents and Continuum for threats are gated previews with no CLI commands. I didn't request access.

Both are in [BLOCKERS.md](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/BLOCKERS.md).

### What it costs

| Item | Measured | List price |
|---|---|---|
| Supply chain evaluations | 586, counted with `list-package-decisions` | $0.23 (30-day free trial per account) |
| CodeBuild, `general1.small` | 2 builds, 39 s and 71 s, billed as 3 minutes | $0.015 |
| Threat modeling | 1 job, 31 minutes, about 1.63 task-hours (my estimate) | **$81.66** (2-month free trial, see below) |
| S3, CloudWatch Logs, IAM | a 34 KB document, two zips, a few KB of logs | under $0.01 |

The threat modeling line is the one to watch. The free trial for penetration testing gives 400 task-hours per month for two months and covers threat modeling, but the docs say it "starts with their first penetration test run", and I ran no penetration test. Cost Explorer had not shown the day's charges by the time I finished, so I can't yet say whether this job was billed. Without the trial, it is far over a hobby budget.

**Time:** about 2 hours of hands-on work, plus 31 minutes waiting for the threat model job.

**Level:** 300. You should be comfortable with the AWS CLI, IAM policies, npm, and Python.
