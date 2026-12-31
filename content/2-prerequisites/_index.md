---
title: "Prerequisites"
weight: 2
chapter: false
pre: "<b>2. </b>"
---

### Account and Region

- A sandbox AWS account and an admin profile for setup. Mine was a standalone account, not in an AWS Organization.
- **Region `us-east-1`.** Software supply chain (preview) runs only in `us-east-1`, `us-west-2`, and `eu-central-1`. Threat modeling is in `us-east-1` and `us-west-2`. My lab's default Region was `us-east-2`, where `cscf` silently fails open (part 4.3), so set the Region explicitly:

```bash
export AWS_REGION=us-east-1
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
```

### Tools

- **AWS CLI 2.43.1 or later** for `aws continuum` (the docs say 2.43.1; I used 2.44.8). The same CLI has `aws securityagent`, which part 6 needs. boto3 1.45.8 had both clients.
- Python 3.11+ and Node.js with npm (I used Node 24 and npm 11). `jq` helps.
- For part 4.4, [Kiro CLI](https://kiro.dev/) or another coding agent that supports pre-tool hooks.
- For part 6, a copy of the [workshop 1 repository](https://github.com/anngyn/reinvent-2026-governed-fraud-agent).

### Turning things on

**Software supply chain** needs nothing turned on. The malicious-package baseline is already attached to every account in the preview Regions; `aws continuum list-supply-chain-policies` showed it before I had created anything. Each check is a `CreatePackageDecision` call, from the AWS CLI, an SDK, or the `cscf` client.

**Threat modeling** needs an environment (Continuum) or an agent space (Security Agent), a service role, and an S3 bucket with your source. In my account `aws continuum create-environment` was denied even for an administrator, so part 6 uses the Security Agent API. See [BLOCKERS.md](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/BLOCKERS.md).

### Install the supply chain CLI, and what it changes

`cscf` is published by AWS on [PyPI](https://pypi.org/project/aws-continuum-supply-chain-firewall/) (author "AWS Continuum", `aws-continuum-open-source@amazon.com`, Apache-2.0) and [npm](https://www.npmjs.com/package/@aws-continuum/continuum-supply-chain-firewall) (maintainers `amzn-oss` and `aws-continuum-dev`). I installed it into its own virtual environment so I could remove it by deleting one folder:

```bash
python3 -m venv ~/.venvs/cscf
~/.venvs/cscf/bin/pip install aws-continuum-supply-chain-firewall==1.0.2   # 2 seconds
~/.venvs/cscf/bin/cscf --version                                           # cscf 1.0.2
export PATH=~/.venvs/cscf/bin:$PATH
```

The wheel contains one file: a 20 MB arm64 Mach-O binary, `bin/cscf`. `codesign -dv` shows `Signature=adhoc`, so it is not signed with an Apple Developer ID. pip doesn't set the quarantine flag, so macOS ran it without a prompt.

What it changed on my Mac, after installing it and running it about ten times:

| Checked | Result |
|---|---|
| `~/.zshrc`, `~/.zprofile`, `~/.bashrc`, `~/.bash_profile`, `~/.npmrc`, `~/.aws/config` | unchanged (same SHA-1 before and after) |
| npm proxy settings | still `null` |
| login and System keychains | no certificate named cscf or Continuum |
| new files outside the venv | one **empty** directory, `~/.cscf` (mode 700) |
| processes after a run | none left |

This matches the [CLI security page](https://docs.aws.amazon.com/continuum/latest/userguide/sc-cli-security.html): the TLS proxy uses a temporary CA that only the wrapped package manager trusts, and it is removed when the run ends.

One requirement from the docs that caught me while reading: if npm, pip, or Cargo has its own proxy setting (`https-proxy`, `PIP_PROXY`, `CARGO_HTTP_PROXY`), cscf stops with exit 1. Check with `npm config get https-proxy` before you start.

### IAM

The `cscf` client needs only `continuum:CreatePackageDecision`. Part 3 also uses `CreateSupplyChainPolicy`, `UpdateSupplyChainPolicy`, `DeleteSupplyChainPolicy`, `ListPackageDecisions`, `ListDecisionEvidence`, and `GetVulnerability`. Part 6 needs IAM role creation and the `securityagent:*` actions for agent spaces and threat models.

### Cost

Parts 3 to 5 cost about **$0.25 at list price**: 586 package evaluations ($0.23) and 3 CodeBuild minutes ($0.015). Supply chain has a 30-day free trial per account. The expensive item is threat modeling, at **$50 per task-hour**: my run was an estimated 1.63 task-hours, **$81.66 at list price**. The penetration testing free trial is meant to cover it, but whether a threat model alone starts that trial is unclear from the docs (part 6 and [BLOCKERS.md](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/BLOCKERS.md)). Read part 6 before you start a job.
