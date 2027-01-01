---
title: "Check packages before anything installs"
weight: 3
chapter: false
pre: "<b>3. </b>"
---

The cheapest way to see what Continuum blocks is to ask it about a package without downloading anything. `CreatePackageDecision` takes a package URL (purl) and returns a decision. Nothing is installed, and the service never sees the package contents.

### 3.1 One decision

```bash
export AWS_REGION=us-east-1
aws continuum create-package-decision --purl pkg:npm/lodash@4.17.21
```

```json
{
    "decisionId": "e2e182661ee74ec0aed21e0c94c7c0ef",
    "canonicalPurl": "pkg:npm/lodash@4.17.21",
    "evaluatedAction": "ALLOW",
    "enforcementAction": "ALLOW",
    "enforcementMode": "NONE",
    "reason": "NO_DENY_MATCH"
}
```

There was nothing to turn on first. Before I created anything, `list-supply-chain-policies` already returned the service-managed baseline, and `get-supply-chain-managed-policy --id malicious` describes it as:

```
"description": "Service-managed baseline. Denies packages that Amazon threat intelligence identifies as malicious (MAL or IN-MAL)."
```

Remember the "MAL or IN-MAL" part. It explains most of the results below.

A client acts on `enforcementAction`. `evaluatedAction` is what would happen if every rule were enforced; the two differ only for rules in audit mode.

### 3.2 A test set of 30 packages

[`packages.txt`](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/packages.txt) has five groups: well-known packages, MCP servers a coding agent might start, packages that were malicious, hijacked, or typosquats, ordinary packages with known vulnerabilities, and `left-pad`, which my policy blocks later. I chose the malicious group from OSV and from incidents most JavaScript and Python developers have heard of. None of them was installed at any point: the service only ever saw the purl string. [`check_packages.py`](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/check_packages.py) asks for a decision on each purl, and for anything that isn't a plain allow it also reads the evidence with `ListDecisionEvidence`. It exits 1 if anything would be blocked.

```bash
python check_packages.py packages.txt --json results.json
```

My first run stopped on two rows:

```
pkg:pypi/awslabs.aws-documentation-mcp-server@1.2.8  ERROR ValidationException: package name is not canonical; expected awslabs-aws-documentation-mcp-server
pkg:pypi/jeIlyfish@0.7.1                             ERROR ValidationException: package name is not canonical; expected jeilyfish
```

PyPI names must be in normalized form (lowercase, runs of `.`, `_`, `-` turned into one `-`). The service rejects other spellings instead of normalizing them, so a custom integration has to normalize first. npm names are case-sensitive and passed through as written.

With the names fixed, this is the baseline on its own, with no policy of mine in the account ([full output](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/results/decisions-baseline.txt), run at 11:49 UTC after I had deleted my policy in part 8). Each call took about 300 ms from Ho Chi Minh City to `us-east-1`; the first one took 1.4 to 1.5 seconds.

```
$ python check_packages.py packages.txt --json results.json     # excerpt: 7 of 30 rows, in file order
purl                                                     evaluated enforced reason              matched                  ms
pkg:npm/lodash@4.17.21                                   ALLOW     ALLOW    NO_DENY_MATCH       -                        1483
pkg:npm/crossenv@1.0.1                                   ALLOW     ALLOW    NO_DENY_MATCH       -                        362
pkg:npm/flatmap-stream@0.1.1                             DENY      DENY     MALICIOUS_PACKAGE   baseline                 289
pkg:npm/postmark-mcp@1.0.16                              DENY      DENY     MALICIOUS_PACKAGE   baseline                 321
pkg:pypi/requessts@1.0.0                                 DENY      DENY     MALICIOUS_PACKAGE   baseline                 286
pkg:pypi/colourama@0.1.6                                 ALLOW     ALLOW    NO_DENY_MATCH       -                        315
pkg:npm/node-ipc@12.0.1                                  DENY      DENY     MALICIOUS_PACKAGE   baseline                 304
```

The other 23 rows were all `ALLOW ALLOW NO_DENY_MATCH`. The exit code was 1, because four packages would be blocked.

The console lists the same decisions. In this later run with only the baseline on, `log4j-core@2.14.1` and `lodash@4.17.15` are allowed and `node-ipc@12.0.1` is blocked as a known malicious package:

![Continuum Decisions tab listing allowed and blocked packages](/images/3/console-decisions-all.jpg)
*AWS Continuum console, us-east-1, 31 Dec 2026 (times in UTC+7). Account name and ID redacted.*

| Package | Why it's in the set | Decision |
|---|---|---|
| lodash 4.17.21, express 4.21.2, cross-env 7.0.3, event-stream 4.0.1, requests 2.32.3, colorama 0.4.6, boto3 1.35.0, jellyfish 1.1.0 | well-known | ALLOW |
| @modelcontextprotocol/server-filesystem 2.6.0, server-everything 2.5.1, mcp-server-fetch, awslabs-aws-documentation-mcp-server | MCP servers | ALLOW |
| **postmark-mcp 1.0.16** | MCP server that started BCC-ing every email to an attacker (MAL-2025-47604) | **DENY, MALICIOUS_PACKAGE** |
| postmark-mcp 1.0.15 | the version before it | ALLOW |
| **flatmap-stream 0.1.1** | the payload in the 2018 event-stream attack | **DENY** |
| **requessts 1.0.0** | typosquat of requests (MAL-2022-7438) | **DENY** |
| **node-ipc 12.0.1** | compromised maintainer, May 2026 (MAL-2026-3744) | **DENY** |
| event-stream 3.3.6 | the version that pulled in flatmap-stream | ALLOW |
| node-ipc 10.1.1 | 2022 protestware that wiped files (CVE-2022-23812) | ALLOW |
| ua-parser-js 0.7.29 | hijacked release with a miner (CVE-2021-4229) | ALLOW |
| ctx 0.2.2 | hijacked PyPI project | ALLOW |
| crossenv 1.0.1, crossenv 0.0.2-security | typosquat of cross-env, GitHub advisory "crossenv is malware", and npm's security placeholder | ALLOW |
| colourama 0.1.6, jeilyfish 0.7.1, torchtriton 2.0.0 | typosquats and a dependency-confusion name | ALLOW |
| minimist 1.2.5, lodash 4.17.15, log4j-core 2.14.1, left-pad 1.3.0 | known CVEs, and my test package | ALLOW |

The deny evidence names the advisories it matched. For flatmap-stream it listed six IDs: `GHSA-9x64-5r7x-2q53`, `GHSA-mh6f-8j2x-4483`, `GMS-2018-31`, `IN-MAL-NPM-2026-14909`, `MAL-2025-20690`, and `NSWG-ECO-477`. For postmark-mcp it was `MAL-2025-47604` alone, and for node-ipc 12.0.1 it was `MAL-2026-3744` with two others.

The pattern is consistent: **every package I tested that has a `MAL-` or `IN-MAL-` record was denied, and every one that is only described in a GHSA or CVE advisory was allowed**, even when the advisory says "malware". I checked this against OSV's query API: the four denied packages each have a `MAL-` record there, and none of the eight allowed bad packages does (colourama, jeilyfish, and torchtriton have no OSV record at all). `get-vulnerability` shows the same split. The event-stream advisory (`GHSA-mh6f-8j2x-4483`) comes back as `severity: CRITICAL` with no `malicious` flag, while `MAL-2026-3744` (node-ipc 12.0.1) comes back with `malicious: true`. Several famous incidents from 2018 to 2022 were recorded as GHSA advisories, not in the malicious-packages feed, so the baseline lets them through.

### 3.3 Add a policy, in audit mode first

You get one customer managed policy per account per Region, and it is deny-only. [`policy-audit.json`](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/policy-audit.json) has three rules:

- `critical-advisory`: `INSPECTOR_SEVERITY AT_LEAST CRITICAL`, audit
- `known-exploited`: `KEV PRESENT`, audit
- `no-left-pad`: `PACKAGE_IDENTITY` npm `left-pad`, any version, enforce. This is a harmless package that I block on purpose, so I can test real installs being stopped in parts 4 and 5 without going near malware.

```bash
aws continuum create-supply-chain-policy --policy file://policy-audit.json --tags Key=project,Value=wscon
```

Then I ran the same 30 purls again with the policy in place ([full output](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/results/decisions-with-policy.txt), 11:28 UTC). By then the policy had a fourth rule, `no-everything-mcp`, which part 4.2 adds; the [live policy](https://github.com/anngyn/reinvent-2026-continuum-supply-chain/blob/main/code/results/policy-live.json) is saved as it was before I deleted it.

| Package | evaluated | enforced | matched |
|---|---|---|---|
| lodash 4.17.21 | DENY | ALLOW | critical-advisory |
| event-stream 3.3.6 | DENY | ALLOW | critical-advisory |
| ctx 0.2.2 | DENY | ALLOW | critical-advisory |
| node-ipc 10.1.1 | DENY | ALLOW | critical-advisory, known-exploited |
| minimist 1.2.5 | DENY | ALLOW | critical-advisory |
| lodash 4.17.15 | DENY | ALLOW | critical-advisory, known-exploited |
| log4j-core 2.14.1 (Maven) | DENY | ALLOW | critical-advisory, known-exploited |
| flatmap-stream, postmark-mcp 1.0.16, requessts, node-ipc 12.0.1 | DENY | DENY | baseline, critical-advisory |
| left-pad 1.3.0 | DENY | DENY | no-left-pad |
| @modelcontextprotocol/server-everything 2.5.1 | DENY | DENY | no-everything-mcp |
| ua-parser-js 0.7.29, crossenv 1.0.1, colourama, jeilyfish, torchtriton | ALLOW | ALLOW | nothing |

Three things here I didn't expect:

1. **A "critical" rule would block lodash 4.17.21**, the current lodash and the package the getting-started tutorial uses as its safe example. The match comes from CVE-2026-4800 (code injection through `_.template`), which GitHub rates HIGH and `get-vulnerability` returns as `CRITICAL`. In enforce mode, this rule would break a large share of JavaScript builds on day one. Audit mode exists for exactly this.
2. **The KEV rule matched lodash 4.17.15 and node-ipc 10.1.1**, but none of their CVEs is in the CISA KEV JSON feed (catalog version 2026.12.30, 1,882 entries). Per OSV, lodash 4.17.15 has CVE-2020-8203, CVE-2020-28500, CVE-2021-23337, CVE-2025-13465, and CVE-2026-4800, and node-ipc 10.1.1 has CVE-2022-23812. Only log4j's CVE-2021-44228 is in the feed. The evidence names the rule, not the record, so I couldn't find out what triggered it.
3. **ua-parser-js 0.7.29 and crossenv 1.0.1 got through every rule.** Both are rated `HIGH`, not `CRITICAL`: `get-vulnerability` returns `HIGH` for CVE-2021-4229 (the ua-parser-js hijack) and for CVE-2017-16074 (crossenv), and neither record has `malicious: true`. Looking crossenv up by its GitHub ID, `GHSA-c2m4-w5hm-vqjw`, returns `ResourceNotFoundException`; only the CVE alias works. A rule at `AT_LEAST HIGH` would catch both, and far more ordinary packages with them.

The typosquat names that never reached a malicious-packages feed (colourama, jeilyfish, torchtriton) were allowed. Those packages were removed from PyPI years ago, so in practice the registry would return a 404, but Continuum doesn't add anything here.

Filtered on **Blocked**, the console shows both reasons side by side: `Known malicious package` from the baseline and `Matched your custom policy` for `left-pad` and the MCP server package while my policy was on:

![Continuum Decisions filtered to Blocked: 27 decisions](/images/3/console-decisions-blocked.jpg)
*27 blocked decisions across all runs on 31 Dec 2026.*

### 3.4 What it cost

A package evaluation is $0.0004 (25,000 evaluations per Continuum inference unit at $10), and new supply chain customers get a 30-day free trial per account. `list-package-decisions` is the meter you can read yourself. This part made 116 evaluations (56 in the first runs, then the two runs of 30 above), which is $0.05 at list price. The whole workshop made **586 evaluations, $0.23 at list price**. A 72-package `npm install` (part 4) is $0.03.

![Continuum Overview: 586 installs checked, 27 blocked, 15 audit](/images/3/console-overview.jpg)
*The Overview page counts the same 586 evaluations: 27 blocked, 15 that audit mode would have blocked.*

Decisions can't be deleted. They expire after 45 days.

**My take.** _(owner: edit freely)_ The baseline is a filter for packages that someone has already labeled malicious in the MAL feeds, and it does that well: all four MAL-listed packages in my set were denied, including the first malicious MCP server found in the wild. It is not a typosquat detector, and it doesn't catch the older incidents recorded only as GHSA advisories. I would turn on a severity rule, but only in audit mode for a few weeks first, because the obvious `CRITICAL` rule flags the current lodash.
