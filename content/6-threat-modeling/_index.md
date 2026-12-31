---
title: "Threat model the agent from workshop 1"
weight: 6
chapter: false
pre: "<b>6. </b>"
---

Threat modeling reads design documents, source code, or both, and returns threats sorted by STRIDE category with a severity and a recommendation. I pointed it at the fraud-investigation agent from [workshop 1](https://anngyn.github.io/reinvent-2026-governed-fraud-agent/), because I know which controls that workshop added and where it cut corners. That makes the output something I can grade instead of something I have to take on trust.

### 6.1 The Continuum path was closed

Threat modeling in Continuum hangs off an environment. Creating one failed for my administrator user, with or without a configuration, in `us-east-1` and `us-west-2`:

```
$ aws continuum create-environment --name wscon-env-check
aws: [ERROR]: An error occurred (AccessDeniedException) when calling the CreateEnvironment operation: The request could not be completed.
```

CloudTrail logged `errorCode: AccessDenied` with no message, and the read calls worked. My guess is a console step (terms or access) that the API can't do, so I left it for the account owner ([BLOCKERS.md](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/BLOCKERS.md)).

The same capability is in AWS Security Agent, and its API needs no environment. The [Continuum pricing page](https://docs.aws.amazon.com/continuum/latest/userguide/pt-pricing.html) says "Continuum for penetration testing and penetration testing in AWS Security Agent are the same service, so they share one free trial." Everything below uses `aws securityagent`.

### 6.2 Inputs and setup

Two inputs, both from workshop 1 at commit `0ecfff0`:

- **Source code:** a zip of the repository without the Hugo site and Greenlight's working folder. 23 files, 31 KB uncompressed: the Athena probes, both agent runtimes, the IAM and bucket policies, the branch-owner policy, the SQL, the cleanup script, and the Dogwood policy set.
- **Scope document:** the workshop 1 article as one Markdown file (443 lines, 34 KB). It explains what each control is for, which code alone doesn't.

```bash
export AWS_REGION=us-east-1
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
B=wscon-tm-src-$ACCOUNT_ID
aws s3 mb s3://$B

cd reinvent-2026-governed-fraud-agent        # workshop 1
zip -r /tmp/fraud-agent-src.zip README.md 01-athena-duckdb 02-agent-identity \
  03-aurora-branching 06-cleanup fraud-governance \
  -x 'fraud-governance/.greenlight/*' '*/__pycache__/*'
aws s3 cp /tmp/fraud-agent-src.zip s3://$B/source/fraud-agent-src.zip
aws s3 cp workshop_en.md s3://$B/docs/fraud-agent-design.md   # the whole workshop 1 article in one file
```

The service role is assumed by `securityagent.amazonaws.com`, pinned to my account and to agent spaces with `aws:SourceAccount` and `aws:SourceArn` ([trust](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/threat-model/securityagent-role-trust.json)). Its [policy](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/threat-model/securityagent-role-policy.json) reads the one bucket and writes the agent space's log group. Replace `<ACCOUNT_ID>` in both files first.

```bash
aws iam create-role --role-name wscon-securityagent-role \
  --assume-role-policy-document file://securityagent-role-trust.json
aws iam put-role-policy --role-name wscon-securityagent-role \
  --policy-name wscon-securityagent-base --policy-document file://securityagent-role-policy.json
ROLE=arn:aws:iam::$ACCOUNT_ID:role/wscon-securityagent-role

SPACE=$(aws securityagent create-agent-space --name wscon-fraud-agent \
  --aws-resources "s3Buckets=$B,iamRoles=$ROLE" --query agentSpaceId --output text)

TM=$(aws securityagent create-threat-model --agent-space-id "$SPACE" --title wscon-fraud-agent-tm \
  --assets "sourceCode=[{s3Location=s3://$B/source/fraud-agent-src.zip}]" \
  --scope-docs "s3Location=s3://$B/docs/fraud-agent-design.md" \
  --service-role "$ROLE" --query threatModelId --output text)
```

Creating the agent space and the threat model costs nothing. I checked these exact commands a second time with a throwaway agent space and deleted it without starting a job. **The next command is the one that bills**, at $50 per task-hour list price:

```bash
aws securityagent start-threat-model-job --agent-space-id "$SPACE" --threat-model-id "$TM"
python watch_job.py "$SPACE" <threat-model-job-id>     # prints status and a task-hour estimate each minute
python get_threats.py "$SPACE" <threat-model-job-id> results/
```

[`watch_job.py`](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/threat-model/watch_job.py) and [`get_threats.py`](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/threat-model/get_threats.py) are in the repo. The job ID is in `aws securityagent list-threat-model-jobs`.

### 6.3 What came back

| | |
|---|---|
| Wall-clock time | 31 minutes (10:29:09 to 11:00:10 UTC) |
| Tasks | 58, all `COMPLETED`. The longest was `threats_summarizer` at 595 s |
| Task-hours | **about 1.63**, my sum of each task's start-to-end time. **$81.66 at list price** |
| Output | a 65 KB [system overview](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/threat-model/results/system-overview.md) and [20 threats](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/threat-model/results/threats.json) |
| Severity | 6 CRITICAL, 10 HIGH, 4 MEDIUM |
| STRIDE | Spoofing 5, Tampering 5, Information disclosure 4, Denial of service 3, Elevation of privilege 2, Repudiation 1 |

The API gives you no task-hour total, and neither `BatchGetThreatModelJobTasks` nor `ListArtifacts` returned one. The docs say the Continuum console's Jobs tab shows it. For comparison, AWS's own pricing example is 1.21 task-hours for a 20-minute threat model. Whether my run was billed is still open: see [BLOCKERS.md](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/BLOCKERS.md).

Each threat has a source, prerequisites, an action, an impact, a recommendation, and an anchor in the generated architecture. **`evidence` and `impactedAssets` were empty on all 20.** No threat names a file or a line, so I traced every one back to the code by hand. That took longer than the job.

The system overview is good. It reconstructs the architecture, 13 data flows, the trust boundaries, and a "Key Assumptions" list from the code and the article, including details I had only mentioned in passing, such as the `card-<digits>` check before every probe.

### 6.4 Graded against workshop 1's controls

Workshop 1 added four controls: identity-scoped denies on the case bucket, an attested workload identity per runtime, Greenlight-proved Dogwood policies for card actions, and fixed probes with execution parameters. This is what the threat model said about each.

**Case-bucket denies.** It is right that the denies name only `AgentExecutionRole`, so my admin user can still write case reports (threats 9 and 12). Workshop 1 had already recorded that ("My admin user: allowed"). Threat 13 is half right. Its valid point: anyone who can create a runtime named `fraud_investigator` with the `fraud-runtimes` template gets an identity the bucket accepts, because the subject pattern matches every re-creation by design. Workshop 1 named the permission that allows this (`iam:PassWorkloadIdentityTemplate`) but didn't restrict who holds it. Its other claim is wrong. It says a backfill job holding the role could write "with no `aws:OriginIdentity` context at all". The deny uses `StringNotLike`, which matches when the key is missing, and workshop 1 tested exactly this case: a client created before the identity import was denied.

**Workload identity.** Threat 14 is the best finding in the set. The SPIFFE identity proves which runtime wrote a case report. It says nothing about who invoked the runtime. Any principal with `bedrock-agentcore:InvokeAgentRuntime` can send any `alert` and `card_id`, and the report lands under the correct identity. Workshop 1 attached no resource-based policy to either runtime, and I missed this. The threat model's reason is wrong, though: it blames `networkMode: PUBLIC`. As I read the AgentCore docs, network mode sets the runtime's own network path (public, or your VPC). Who may call `InvokeAgentRuntime` is decided by IAM and the runtime's resource-based policy. The fix it recommends, restricting invoke to the caller that should send alerts, is right.

**Greenlight policies.** Threat 20 found a gap I missed: `policy_6` permits any refund under $500 with no count and no per-card total. Three refunds of $400 go through where one of $1,200 would need approval. Workshop 1 caught the 500.00004 rounding gap and the "amount comes from the agent" gap, but not this. Threat 15 is half right. The 24-hour window is scoped to a session ID the client chooses (in workshop 1's gateway design, the agent sends `x-amzn-bedrock-agentcore-policy-session-id` once per case). But the policies already bind each approval to its `refund_id` and each risk score to its `card_id`, so the replay it describes only works for the same refund or the same card. Threat 19 notes that `policies-v1.md` has two policies with the same text and no policies 1 or 5. True of the Markdown, but nothing is missing. The IDs are left over from earlier rounds (round 2 had a `policy_1`), the `.dw` file has all five policies, and both properties were **Verified**.

**Fixed probes with execution parameters.** No threat claims SQL injection in the probes, and the overview credits the parameters and the card ID check. Threat 10, rated CRITICAL, says `run_sql.sh` "interpolates its `$1` argument unparsed into a master-user or migrator session". That's wrong: `run_sql.sh` passes its argument to `aws athena start-query-execution` as one quoted array element, supports execution parameters, and never touches PostgreSQL.

**Athena DPU cap.** Threat 2 recommends "Athena workgroup DPU/query-concurrency limits" and calls the DPU limits undocumented. The article it was given sets `max-dpu-count` with `EnforceWorkGroupConfiguration` in module 1.1, and the overview mentions the cap. Its narrower point stands: nothing limits how many alerts one caller can send.

All 20, in the order the API returned them:

| # | Severity | Threat | My check |
|---|---|---|---|
| 1 | MEDIUM | Shared-identity actions unattributable | Valid. A case object has no submitter or session in it, and workshop 1 never turned on CloudTrail data events for S3. Partly built on the backfill job (see below) |
| 2 | MEDIUM | Fan-out exhausts shared capacity | Partly wrong: the DPU cap exists. Per-caller rate limit is a fair gap |
| 3 | HIGH | Coding agent leaks case data or credentials | Valid, generic. Workshop 1 only said to keep approval prompts on |
| 4 | HIGH | Credentials harvested from the `psql` host | Valid. Workshop 1 says to remove the EC2 host, but `cleanup.sh` doesn't |
| 5 | CRITICAL | Branch-owner bypass via chosen session name | **Valid, new.** Workshop 1 hit this as a cleanup problem only |
| 6 | HIGH | Iceberg data tampered with | Valid, new. The data bucket has no bucket policy |
| 7 | HIGH | Teardown failures are silent | **Valid, new.** `run()` in `cleanup.sh` prints "(failed or already gone)" and the script exits 0 |
| 8 | CRITICAL | Teardown deletes in-use resources | Overrated. It is the cleanup script; an account-ID check before deleting is a fair point |
| 9 | HIGH | Admin credentials can forge case reports | Valid. Workshop 1 recorded it |
| 10 | CRITICAL | Unreviewed SQL runs as owner or master user | **Wrong** about `run_sql.sh` (see above). The rest says SQL files should be reviewed before they run, which is true of any repository |
| 11 | MEDIUM | Out-of-order teardown breaks case writes | Weak. Built on the backfill job |
| 12 | MEDIUM | Case and Greenlight artifacts readable outside the agent | Valid, new. Workshop 1 restricted writes, not reads |
| 13 | HIGH | Origin-identity control bypassed | Half right: re-creating the runtime under the same name works; writing with no identity doesn't (see above) |
| 14 | CRITICAL | Unattested invocation drives the agent | **Valid, new.** Wrong mechanism (network mode) |
| 15 | HIGH | Forged or replayed facts satisfy 24h conditions | Half right (see above) |
| 16 | HIGH | Policy files tampered with before re-applying | Valid, generic: workshop 1 applies policies by hand, with no drift check |
| 17 | HIGH | Dependency steals the runtime's credentials | **Valid, new.** `pyproject.toml` lists `bedrock-agentcore`, `strands-agents`, `boto3` with no versions and no lock file |
| 18 | HIGH | Path traversal in `card_id` | Valid core: `file_case_report` never checks `card_id`, while `investigate_card` does. "Traversal" is overstated: S3 doesn't resolve `..`, the key stays under `cases/` |
| 19 | CRITICAL | Model-written case content stored unchecked | Valid for `verdict`, which is never checked against `fraud`/`suspicious`/`clear`. Wrong about missing policies |
| 20 | CRITICAL | Prompt injection steers card actions | Valid. The split-refund path is new |

One input problem affected several of these. Workshop 1's Module 2 opens with a story: "fraud_investigator, a reporting helper, and a backfill job end up sharing one execution role." The threat model turned the backfill job into a component with its own data flow, then built threats 1, 11, and 13 partly on it. Its own Key Assumptions section says "no backfill component exists in the repository". Write the scope document as a description of the system, not as a story.

Threat 17 connects the two halves of this workshop. A malicious release of an unpinned dependency would run inside the runtime with the attested credentials that the case bucket trusts, and the bucket policy can't tell. Packaging the agent through `cscf` fail-closed (part 5) and committing a lock file are the controls for it.

**My take.** _(owner: edit freely)_ It found real gaps in workshop 1 that I missed while writing it, and six I'd fix first: the uncontrolled invoke path, split refunds, the session-name side of branch ownership, unpinned agent dependencies, the unchecked `card_id` and `verdict` in `file_case_report`, and a cleanup script that exits 0 when deletes fail. It also invented a component from one sentence, misread `run_sql.sh`, missed a DPU cap that was in its own input, and rated two lab scripts CRITICAL. With no file or line on any threat, a person has to check each one, so treat the output as a reviewer's list, not as findings. At an estimated 1.63 task-hours ($81.66 list) for 23 files and one article, I'd run it once per design change on the free trial, and not on every pull request.
