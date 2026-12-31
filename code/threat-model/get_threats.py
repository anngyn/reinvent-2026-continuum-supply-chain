"""Save a finished Security Agent threat model job: the job and its threats.

Usage: python get_threats.py <agent-space-id> <threat-model-job-id> <out-dir>

Writes job.json (including the generated system overview) and threats.json (full threat
records), then prints one line per threat: severity, STRIDE category, title.
ListArtifacts returned nothing for my job, so this does not download artifacts.
"""

import json
import os
import sys

import boto3

REGION = "us-east-1"


def pages(call, key, **kw):
    token = None
    while True:
        if token:
            kw["nextToken"] = token
        page = call(**kw)
        yield from page.get(key, [])
        token = page.get("nextToken")
        if not token:
            return


def main():
    space, job, out = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(out, exist_ok=True)
    sa = boto3.client("securityagent", region_name=REGION)

    j = sa.batch_get_threat_model_jobs(agentSpaceId=space, threatModelJobIds=[job])["threatModelJobs"][0]
    with open(os.path.join(out, "job.json"), "w") as f:
        json.dump(j, f, indent=2, default=str)

    summaries = list(pages(sa.list_threats, "threats", agentSpaceId=space, threatJobId=job))
    ids = [s["threatId"] for s in summaries]
    threats = []
    for i in range(0, len(ids), 20):
        threats += sa.batch_get_threats(agentSpaceId=space, threatIds=ids[i:i + 20])["threats"]
    with open(os.path.join(out, "threats.json"), "w") as f:
        json.dump(threats or summaries, f, indent=2, default=str)

    print(f"job {j['status']}, {len(threats or summaries)} threats")
    for t in threats or summaries:
        print(f"  {t.get('severity', '-'):<9} {'/'.join(t.get('stride', [])):<24} {t.get('title')}")


if __name__ == "__main__":
    main()
