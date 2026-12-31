---
title: "Secure the Agent Supply Chain with AWS Continuum"
weight: 1
chapter: false
---

# Secure the Agent Supply Chain with AWS Continuum

Coding agents install packages and start MCP servers without anyone reviewing each one. This workshop puts AWS Continuum's software supply chain check (preview) in front of `npm`, `pip`, an MCP server, a Kiro CLI coding agent, and a CodeBuild pipeline, and records what it allows and blocks. Then it runs threat modeling (GA) on the governed fraud-investigation agent from [workshop 1](https://anngyn.github.io/reinvent-2026-governed-fraud-agent/) and grades the result against that workshop's controls.

Everything here was run in a sandbox account on 31 December 2026, in `us-east-1`. Some of what came back:

- The malicious-package baseline denied `postmark-mcp` 1.0.16, `flatmap-stream`, `requessts`, and `node-ipc` 12.0.1, and allowed `event-stream` 3.3.6, `ua-parser-js` 0.7.29, and `crossenv`, which are known only by GHSA or CVE advisories.
- A `CRITICAL` severity rule would have blocked the current `lodash` 4.17.21.
- In a Region without the service, `cscf` installed a package with no verdict and exited 3.
- The threat model found six real gaps in workshop 1 and got several things wrong; none of its 20 threats points at a file.

### Contents

1. [Introduction](1-introduction/): the problem, what you build, what it costs
2. [Prerequisites](2-prerequisites/)
3. [Check packages before anything installs](3-package-decisions/)
4. [Put the check in front of a coding agent](4-coding-agent/)
5. [Gate the build pipeline](5-build-pipeline/)
6. [Threat model the agent from workshop 1](6-threat-modeling/)
7. [Production checklist](7-production-checklist/)
8. [Clean up](8-clean-up/)
9. [References](9-references/)

Code: [github.com/anngyn/reinvent-2026-continuum-supply-chain](https://github.com/anngyn/reinvent-2026-continuum-supply-chain)
