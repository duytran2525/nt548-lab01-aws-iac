"""Check the submitted historical evidence locally. No network or cloud credentials."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / "evidence"


def check(condition, message):
    if not condition:
        raise SystemExit("FAIL " + message)


def load(name):
    return json.loads((E / name).read_text(encoding="utf-8-sig"))


runs = {int(r["id"]): r for r in load("runs.json")}
for rid, info in runs.items():
    check(info["conclusion"] == "success" and info["jobs"] and
          all(j["conclusion"] == "success" for j in info["jobs"]), f"Run {rid}")
    check(info["html_url"].endswith("/" + str(rid)), f"Run URL {rid}")

checks = (
    "PASS VPC and public/private subnets",
    "PASS attached internet gateway and public NAT with an Elastic IP",
    "PASS public route through IGW and private route through NAT",
    "PASS default group locked down and SSH sources restricted",
    "PASS EC2 placement, public/private IPv4 and IMDSv2",
    "PASS public instance reached the private SSH service",
    "PASS public HTTPS egress observed through its own IPv4",
    "PASS private HTTPS egress observed through NAT",
    "PASS authenticated SSH login to public from operator",
    "PASS authenticated SSH login to private through public",
)


def result(file, run_id):
    data = load(file + ".json")
    check(data["url"] == runs[run_id]["html_url"], file + " run mismatch")
    check(data["headSha"] == runs[run_id]["head_sha"], file + " revision mismatch")
    check(data["conclusion"] == "success", file + " result")
    return data["checks"]


tf = result("terraform", 49240801353)
cf = result("cloudformation", 49241362669)
for engine, log in [("Terraform", tf), ("CloudFormation", cf)]:
    for row in checks:
        check(log.count(row) == 1, engine + " / " + row)
    check(log.index(checks[0]) < log.index(checks[-1]), engine + " order")
    check("PASS removed temporary SSH client and its security group" in log, "operator cleanup")
    print(f"PASS {engine} {len(checks)}/{len(checks)} network checks")
for line in ("Passed checks: 8, Failed checks: 0, Skipped checks: 0",
             "Apply complete! Resources: 23 added, 0 changed, 0 destroyed.",
             "Apply complete! Resources: 0 added, 0 changed, 23 destroyed.",
             "PASS no managed Terraform resources left in this state"):
    check(line in tf, line)
for line in ("PASS Taskcat CREATE_COMPLETE", "PASS deleted CloudFormation root and child stacks",
             "PASS removed temporary S3 bucket", "PASS removed temporary CodeCommit repository"):
    check(line in cf, line)
audit = result("preflight", 49243316978)
for key in ("Remaining lab instances", "Remaining lab VPCs", "Active or deleting NAT gateways",
            "EIPs allocated", "Active test stacks", "Temporary template buckets"):
    check(key + " 0" in audit, key)
print("PASS Checkov 8/8, Terraform 23 created & destroyed, Taskcat and post-run inventory")
