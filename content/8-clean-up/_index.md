---
title: "Clean up"
weight: 8
chapter: false
pre: "<b>8. </b>"
---

Delete in this order: the policy first, then the build project, the threat model, the bucket, and the roles last. Each delete is followed by the read call I used to check it, with its output from my run. The full transcript, with timestamps, is in [`cleanup.txt`](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/results/cleanup.txt).

```bash
export AWS_REGION=us-east-1
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
POLICY_ID=0478cfd413ef479396b4e37d6f62fa7b         # from create-supply-chain-policy, or list-supply-chain-policies
SPACE=as-3231b68f-713f-4e83-9cd5-cbbe54b3ebe1      # from create-agent-space
TM=tm-406d6df2-ae23-4a4c-a066-ae4561c1ab9f         # from create-threat-model
```

### 8.1 Supply chain policy

```bash
aws continuum delete-supply-chain-policy --id $POLICY_ID
aws continuum get-supply-chain-policy --id $POLICY_ID
aws continuum list-supply-chain-policies --query 'policies[].[managedPolicy.name,policy.name]' --output text
```

```
An error occurred (ResourceNotFoundException) when calling the GetSupplyChainPolicy operation: Policy '0478cfd413ef479396b4e37d6f62fa7b' was not found.
aws-malicious-package-baseline	None
```

Only the service-managed baseline is left, and it can't be removed. As a second check, I ran the 30 purls from part 3 again: `left-pad` came back `ALLOW`, so no rule of mine was still in force.

### 8.2 CodeBuild

```bash
IDS=$(aws codebuild list-builds-for-project --project-name wscon-install-gate --query ids --output text)
aws codebuild delete-project --name wscon-install-gate
aws codebuild batch-get-projects --names wscon-install-gate \
  --query '{projects:length(projects),notFound:projectsNotFound}'
aws codebuild batch-get-builds --ids $IDS --query '{builds:length(builds),notFound:buildsNotFound}'
```

```json
{ "projects": 0, "notFound": [ "wscon-install-gate" ] }
{ "builds": 2, "notFound": [] }
```

**The build records outlive the project.** Both builds were still there after `delete-project`. They hold the build metadata, so I deleted them too, then the log group:

```bash
aws codebuild batch-delete-builds --ids $IDS --query '{deleted:buildsDeleted,notDeleted:buildsNotDeleted}'
aws codebuild batch-get-builds --ids $IDS --query '{builds:length(builds),notFound:buildsNotFound}'
aws logs delete-log-group --log-group-name /aws/codebuild/wscon-install-gate
aws logs describe-log-groups --log-group-name-prefix /aws/codebuild/wscon --query 'logGroups[].logGroupName' --output text
```

```
{ "deleted": [ "arn:aws:codebuild:us-east-1:<ACCOUNT_ID>:build/wscon-install-gate:60c4fc92-...", "...:15ab151e-..." ], "notDeleted": [] }
{ "builds": 0, "notFound": [ "wscon-install-gate:60c4fc92-...", "wscon-install-gate:15ab151e-..." ] }
(no log groups)
```

### 8.3 Threat model and agent space

The threat model job created a log group that none of my commands named: `/aws/securityagent/<agent-space-name>/<threat-model-id>`. Deleting the agent space doesn't remove it.

```bash
aws securityagent batch-delete-threat-models --agent-space-id $SPACE --threat-model-ids $TM
aws securityagent delete-agent-space --agent-space-id $SPACE
aws securityagent batch-get-agent-spaces --agent-space-ids $SPACE --query '{found:length(agentSpaces),notFound:notFound}'
aws logs delete-log-group --log-group-name /aws/securityagent/wscon-fraud-agent/$TM
aws logs describe-log-groups --log-group-name-prefix /aws/securityagent --query 'logGroups[].logGroupName' --output text
```

```
{ "deleted": [ "tm-406d6df2-ae23-4a4c-a066-ae4561c1ab9f" ], "failed": [] }
{ "agentSpaceId": "as-3231b68f-713f-4e83-9cd5-cbbe54b3ebe1" }
{ "found": 0, "notFound": [ "as-3231b68f-713f-4e83-9cd5-cbbe54b3ebe1" ] }
(no log groups)
```

### 8.4 Bucket and roles

```bash
aws s3 rb s3://wscon-tm-src-$ACCOUNT_ID --force
aws s3api head-bucket --bucket wscon-tm-src-$ACCOUNT_ID
```

```
delete: s3://wscon-tm-src-<ACCOUNT_ID>/source/fraud-agent-src.zip
delete: s3://wscon-tm-src-<ACCOUNT_ID>/ci/pipeline.zip
delete: s3://wscon-tm-src-<ACCOUNT_ID>/docs/fraud-agent-design.md
remove_bucket: wscon-tm-src-<ACCOUNT_ID>
An error occurred (404) when calling the HeadBucket operation: Not Found
```

Each role has one inline policy, which has to go first:

```bash
for pair in wscon-codebuild-role:wscon-codebuild wscon-securityagent-role:wscon-securityagent-base \
            wscon-continuum-pentest-role:wscon-pentest-base; do
  r=${pair%%:*}; p=${pair#*:}
  aws iam delete-role-policy --role-name $r --policy-name $p && aws iam delete-role --role-name $r && echo "deleted $r"
  aws iam get-role --role-name $r
done
aws iam list-roles --query "Roles[?starts_with(RoleName,'wscon')].RoleName" --output text
```

```
deleted wscon-codebuild-role
An error occurred (NoSuchEntity) when calling the GetRole operation: The role with name wscon-codebuild-role cannot be found.
deleted wscon-securityagent-role
An error occurred (NoSuchEntity) when calling the GetRole operation: The role with name wscon-securityagent-role cannot be found.
deleted wscon-continuum-pentest-role
An error occurred (NoSuchEntity) when calling the GetRole operation: The role with name wscon-continuum-pentest-role cannot be found.
(no roles)
```

### 8.5 What stays

- **Package decisions.** All 586 are still listed by `list-package-decisions`. There is no delete call; they expire after 45 days.
- **The baseline policy**, which is service-managed.

A final sweep with `aws resourcegroupstaggingapi get-resources --tag-filters Key=project,Values=wscon` found nothing in `us-east-1`, `us-west-2`, or `us-east-2`. `describe-log-groups` showed no log group with `wscon` in its name, and `aws continuum list-environments` returned no environments.

### 8.6 On your machine

Remove the `cscf` virtual environment (`rm -rf ~/.venvs/cscf`), the custom agent and hook if you installed them (`~/.kiro/agents/wscon-guarded.json`, `~/.kiro/hooks/require-cscf.sh`), and the empty `~/.cscf` folder that `cscf` creates. Kiro CLI also left an empty folder for the custom agent under `~/Library/Application Support/kiro-cli/knowledge_bases/`. If you blocked a package in part 4.2, clear the npm caches you used, so a cached copy can't skip the check later.
