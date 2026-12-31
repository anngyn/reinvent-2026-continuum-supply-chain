"""Watch a Security Agent threat model job and estimate its task-hours.

Usage: python watch_job.py <agent-space-id> <threat-model-job-id> [--once]

Task-hours are billed per second of task time ($50 per task-hour at list price).
The API does not return a task-hour total, so this sums (updatedAt - createdAt)
over the job's tasks. Treat it as an estimate; the bill is the source of truth.
"""

import sys
import time
from datetime import datetime, timezone

import boto3

REGION = "us-east-1"


def snapshot(sa, space, job):
    j = sa.batch_get_threat_model_jobs(agentSpaceId=space, threatModelJobIds=[job])["threatModelJobs"][0]
    tasks, token = [], None
    while True:
        kw = {"agentSpaceId": space, "threatModelJobId": job}
        if token:
            kw["nextToken"] = token
        page = sa.list_threat_model_job_tasks(**kw)
        tasks += page["threatModelJobTaskSummaries"]
        token = page.get("nextToken")
        if not token:
            break
    now = datetime.now(timezone.utc)
    secs = sum(((now if t["executionStatus"] == "IN_PROGRESS" else t["updatedAt"]) - t["createdAt"]).total_seconds()
               for t in tasks)
    running = sum(1 for t in tasks if t["executionStatus"] == "IN_PROGRESS")
    return j, tasks, secs, running


def main():
    space, job = sys.argv[1], sys.argv[2]
    sa = boto3.client("securityagent", region_name=REGION)
    while True:
        j, tasks, secs, running = snapshot(sa, space, job)
        print(f"{time.strftime('%H:%M:%S')} {j['status']:<11} tasks={len(tasks):<3} running={running:<3} "
              f"task-hours~{secs / 3600:.2f} (list ${secs / 3600 * 50:.2f})", flush=True)
        if j["status"] not in ("IN_PROGRESS", "STOPPING", "PAUSING") or "--once" in sys.argv:
            for t in tasks:
                print(f"   {t['executionStatus']:<11} {(t['updatedAt'] - t['createdAt']).total_seconds():>7.0f}s  {t['title']}")
            if j.get("errorInformation"):
                print("error:", j["errorInformation"])
            return
        time.sleep(60)


if __name__ == "__main__":
    main()
