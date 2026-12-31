"""Ask AWS Continuum for a decision on each package URL, without installing anything.

Usage:
    python check_packages.py packages.txt            # one purl per line, '#' starts a comment
    python check_packages.py packages.txt --json out.json

For every purl it calls CreatePackageDecision, then ListDecisionEvidence for the
decisions that were not plain allows, and prints one row per package. Nothing is
downloaded: the service only sees the purl string.
"""

import argparse
import json
import os
import sys
import time

import boto3
from botocore.exceptions import ClientError

REGION = os.environ.get("CONTINUUM_REGION", "us-east-1")  # supply chain preview: us-east-1, us-west-2, eu-central-1


def read_purls(path):
    with open(path) as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if line:
                yield line


def decide(client, purl):
    started = time.perf_counter()
    try:
        d = client.create_package_decision(purl=purl)
    except ClientError as e:
        return {
            "purl": purl,
            "error": e.response["Error"]["Code"],
            "message": e.response["Error"]["Message"],
            "ms": round((time.perf_counter() - started) * 1000),
        }
    d.pop("ResponseMetadata", None)
    d["purl"] = purl
    d["ms"] = round((time.perf_counter() - started) * 1000)
    if d["reason"] != "NO_DENY_MATCH":
        ev = client.list_decision_evidence(decisionId=d["decisionId"])
        d["evidence"] = ev.get("evidence", [])
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("purls_file")
    ap.add_argument("--json", help="write full results to this file")
    args = ap.parse_args()

    client = boto3.client("continuum", region_name=REGION)
    results = [decide(client, p) for p in read_purls(args.purls_file)]

    print(f"{'purl':<56} {'evaluated':<9} {'enforced':<8} {'reason':<19} {'matched':<24} ms")
    for r in results:
        if "error" in r:
            print(f"{r['purl']:<56} ERROR {r['error']}: {r['message'][:90]}")
            continue
        matched = []
        for ev in r.get("evidence", []):
            if "mandatoryBaseline" in ev:
                matched.append("baseline")
            elif "policyRuleMatch" in ev:
                matched.append(ev["policyRuleMatch"]["ruleId"])
            elif "policyException" in ev:
                matched.append("exception")
        print(f"{r['purl']:<56} {r['evaluatedAction']:<9} {r['enforcementAction']:<8} "
              f"{r['reason']:<19} {','.join(matched) or '-':<24} {r['ms']}")

    if args.json:
        with open(args.json, "w") as f:
            json.dump(results, f, indent=2, default=str)

    # exit 1 if anything would be blocked, so this can gate a pipeline step
    sys.exit(1 if any(r.get("enforcementAction") == "DENY" for r in results) else 0)


if __name__ == "__main__":
    main()
