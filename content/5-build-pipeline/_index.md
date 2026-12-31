---
title: "Gate the build pipeline"
weight: 5
chapter: false
pre: "<b>5. </b>"
---

A developer can skip `cscf`. A pipeline can't, if the install step is the only way to a build. This part runs `cscf` fail-closed in AWS CodeBuild with a build role that can do exactly one Continuum action.

### 5.1 The build role

[`codebuild-policy.json`](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/pipeline/codebuild-policy.json) gives the role read access to the source object, its own log group, and this:

```json
{ "Sid": "PackageDecisionsOnly", "Effect": "Allow",
  "Action": "continuum:CreatePackageDecision", "Resource": "*" }
```

`cscf` needs nothing else. The role can't read or change the policy, so a compromised build can't add an exception for itself. `Resource` has to be `*` for decision actions.

### 5.2 Two projects, one buildspec

[`code/pipeline/`](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/tree/main/code/pipeline) has a `good` project (express 4.21.2, 72 packages in the lockfile) and a `bad` one (the same plus `left-pad`, which my policy blocks). The [`buildspec.yml`](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/pipeline/buildspec.yml):

```yaml
version: 0.2
env:
  variables:
    APP_DIR: good
    CSCF_FAIL_CLOSED: "1"
phases:
  install:
    commands:
      - pip install --quiet aws-continuum-supply-chain-firewall==1.0.2
      - cscf --version
  build:
    commands:
      - cd "$APP_DIR"
      - start=$(date +%s); cscf npm ci --no-audit --no-fund; rc=$?; echo "cscf exit=$rc in $(( $(date +%s) - start ))s"; exit $rc
```

```bash
aws codebuild create-project --name wscon-install-gate \
  --source type=S3,location=wscon-tm-src-$ACCOUNT_ID/ci/pipeline.zip --artifacts type=NO_ARTIFACTS \
  --environment type=LINUX_CONTAINER,image=aws/codebuild/standard:7.0,computeType=BUILD_GENERAL1_SMALL \
  --service-role arn:aws:iam::$ACCOUNT_ID:role/wscon-codebuild-role --timeout-in-minutes 10

aws codebuild start-build --project-name wscon-install-gate
aws codebuild start-build --project-name wscon-install-gate \
  --environment-variables-override name=APP_DIR,value=bad,type=PLAINTEXT
```

CodeBuild runs in `us-east-1` here and sets `AWS_REGION` for you, so `cscf` calls the right endpoint. In a Region without supply chain, set `AWS_REGION=us-east-1` in the buildspec, or part 4's fail-open result applies (fail-closed here, so the build would fail instead).

### 5.3 Results

| Build | Result | Time |
|---|---|---|
| good | SUCCEEDED. `added 72 packages in 9s`, `cscf exit=0 in 16s` | 39 s in total |
| bad | FAILED in BUILD. `WARN BLOCK pkg:npm/left-pad@1.3.0 — denied by the verdict service: POLICY_RULE_MATCHED (decision a6c448b998c14160bd50ffbbfbcfcd33)`, `cscf exit=1 in 30s` | 71 s in total |

Installing `cscf` from PyPI took 17 and 33 seconds in the two builds. That is the biggest cost of this gate; bake it into a custom build image if you run many builds. The decision ID in the failed build log is the link to the evidence:

```bash
aws continuum list-decision-evidence --decision-id a6c448b998c14160bd50ffbbfbcfcd33
```

Both build logs are saved in [`codebuild-logs.txt`](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/results/codebuild-logs.txt). CodeBuild on EC2 rounds each on-demand build up to a whole minute, so the two builds were 3 build minutes, $0.015 at the `general1.small` rate of $0.005 per minute.

**My take.** _(owner: edit freely)_ This is the placement I'd use first. The build role needs one permission, the result is an exit code CI already understands, and fail-closed means an outage or a wrong Region fails the build instead of passing it silently. It also covers the gap from part 4: a package that a developer or an agent installed from a warm cache still gets checked when CI runs `npm ci` from an empty cache. What it can't fix is the baseline's coverage from part 3, so the pipeline is only as good as your policy rules.
