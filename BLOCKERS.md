# Blockers and owner actions

Run date: 31 December 2026. Account: the `cb-lab` sandbox (`<ACCOUNT_ID>`), Region `us-east-1`.

## 1. Continuum environments: `CreateEnvironment` is denied

`aws continuum create-environment` returns this for an IAM user with `AdministratorAccess`, with or
without a configuration, in both `us-east-1` and `us-west-2`. I tried it again at 11:38 UTC with the
same result:

```
An error occurred (AccessDeniedException) when calling the CreateEnvironment operation: The request could not be completed.
```

CloudTrail records `errorCode: AccessDenied` with no message. Read calls (`list-environments`,
`list-integrations`, `list-collectors`) work, and `list-environments` returns `"items": []`. Without
an environment, the Continuum path to threat modeling (`create-pentest` then
`start-pentest-threat-model-run`) cannot be tried, and neither can Continuum for code
vulnerabilities.

What I did instead: ran the same threat modeling capability through the AWS Security Agent API
(`create-agent-space`, `create-threat-model`, `start-threat-model-job`). Both user guides say
penetration testing in Continuum and in Security Agent are the same service with one shared free
trial.

**Owner action:** open the AWS Continuum console once and check whether it asks you to accept terms
or request access before an environment can be created. I did not open the console, because that
needs your sign-in and possibly a terms acceptance. If it does, decide whether to accept; then
`create-environment` can be retried with `code/threat-model/pentest-role-*.json`.

## 2. The threat model run may have billed about $82 (please check the bill)

The threat model job ran for 31 minutes (10:29:09 to 11:00:10 UTC) and finished 58 tasks. Summing
each task's start-to-end time gives **about 1.63 task-hours, which is $81.66 at the $50 per
task-hour list price**. The API returns no task-hour total, so this is my estimate
(`code/threat-model/watch_job.py`); the Continuum console's Jobs tab would show the real figure,
but this job was started through Security Agent. The brief's budget is about $3.

The job was started on the assumption that the penetration testing free trial (2 months, 400
task-hours per month, per payer account) covers it. The account is a standalone payer, not in an
AWS Organization, and had never run a penetration test or threat model. The documentation leaves
one gap: the pricing page says trial task-hours "apply to ... threat modeling", but both user
guides say the trial "starts with their first penetration test run", and this account has never
run a penetration test. I can't tell from the docs whether a threat model alone starts the trial.

At 11:29 UTC, Cost Explorer showed no line for AWS Security Agent, AWS Continuum, or AWS CodeBuild
for 31 December. The CodeBuild builds ran at 10:31, so the day's data had not arrived yet; the
missing line proves nothing either way.

**Owner action:** on 1 or 2 January, open Cost Explorer, filter to 31 December, and look for AWS
Security Agent or AWS Continuum. If it shows about $82 instead of $0, the trial did not apply and
the run went over budget.

## 3. Gated previews not tried

The CLI (2.44.8) has no commands for **Continuum for agents** or **Threats**, and the pricing page
lists both as gated preview. I did not request access. The Security Agent **web application** needs
IAM Identity Center sign-in; I used only the API.

## Not blocked, but worth knowing

- Supply chain is not offered in `us-east-2` (the lab default). With `AWS_REGION=us-east-2`, `cscf`
  failed open: it installed `lodash` "WITHOUT a verdict" and exited 3 after 44 seconds.
- The threat model job created a CloudWatch log group, `/aws/securityagent/wscon-fraud-agent/<threat-model-id>`,
  that nothing in my commands named. It is deleted in part 8 with the rest.
