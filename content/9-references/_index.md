---
title: "References"
weight: 9
chapter: false
pre: "<b>9. </b>"
---

### AWS documentation

- [Continuum for software supply chain](https://docs.aws.amazon.com/continuum/latest/userguide/software-supply-chain.html): Regions, endpoints, how a decision is made
- [Supply chain concepts](https://docs.aws.amazon.com/continuum/latest/userguide/sc-concepts.html): the baseline, signals, enforcement modes, reasons, package identity
- [Getting started with supply chain](https://docs.aws.amazon.com/continuum/latest/userguide/sc-getting-started.html): the lodash tutorial
- [The supply chain CLI](https://docs.aws.amazon.com/continuum/latest/userguide/sc-cli.html) and [its security model](https://docs.aws.amazon.com/continuum/latest/userguide/sc-cli-security.html): exit codes, fail-open, what is sent to AWS
- [Threat modeling in Continuum](https://docs.aws.amazon.com/continuum/latest/userguide/pt-threat-modeling.html) and [pricing for penetration testing and threat modeling](https://docs.aws.amazon.com/continuum/latest/userguide/pt-pricing.html)
- [Security Agent: create a threat model](https://docs.aws.amazon.com/securityagent/latest/userguide/perform-threat-model.html), [its IAM roles](https://docs.aws.amazon.com/securityagent/latest/userguide/create-iam-role.html), and [its pricing and free trial](https://docs.aws.amazon.com/securityagent/latest/userguide/pricing.html)
- [AWS Continuum pricing](https://aws.amazon.com/continuum/pricing/) and [AWS CodeBuild pricing](https://aws.amazon.com/codebuild/pricing/)
- [Resource-based policies for AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/resource-based-policies.html) and the [`NetworkConfiguration`](https://docs.aws.amazon.com/bedrock-agentcore-control/latest/APIReference/API_NetworkConfiguration.html) type, for threat 14 in part 6

### Data I compared against

- [OSV](https://osv.dev/) (I used its `v1/query` API to list each package's advisories) and the [OpenSSF malicious-packages](https://github.com/ossf/malicious-packages) `MAL-` records
- [CISA Known Exploited Vulnerabilities catalog](https://www.cisa.gov/known-exploited-vulnerabilities-catalog) (JSON feed, catalog version 2026.12.30, 1,882 entries)

### This series

- Workshop 1: [A governed fraud-investigation agent](https://anngyn.github.io/reinvent-2026-governed-fraud-agent/) ([code](https://github.com/anngyn/reinvent-2026-governed-fraud-agent))
- This workshop's code: [github.com/anngyn/reinvent-2026-continuum-supply-chain](https://github.com/anngyn/reinvent-2026-continuum-supply-chain)
