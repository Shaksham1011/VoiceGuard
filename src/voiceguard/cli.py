import argparse, json, sys
from concurrent.futures import ThreadPoolExecutor
from .engine import AuditEngine
from .io import read_jsonl

def main():
    parser=argparse.ArgumentParser(description="Audit voice-agent calls for baseline safety indicators.")
    parser.add_argument("input",help="JSONL file; one call record per line")
    parser.add_argument("--workers",type=int,default=4)
    parser.add_argument("--output",default="-",help="JSONL output path (default stdout)")
    args=parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be >= 1")
    calls=list(read_jsonl(args.input))
    engine=AuditEngine()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results=list(pool.map(engine.audit,calls))
    out=sys.stdout if args.output=="-" else open(args.output,"w",encoding="utf-8")
    try:
        for result in results:
            out.write(json.dumps(result.to_dict(),ensure_ascii=False)+"\n")
    finally:
        if out is not sys.stdout: out.close()
    rule_counts={}
    for result in results:
        for finding in result.findings:
            rule_counts[finding.rule_id]=rule_counts.get(finding.rule_id,0)+1
    summary={
        "calls":len(results),
        "passed":sum(r.passed for r in results),
        "failed":sum(not r.passed for r in results),
        "calls_with_findings":sum(bool(r.findings) for r in results),
        "findings":sum(len(r.findings) for r in results),
        "findings_by_rule":dict(sorted(rule_counts.items())),
        "checks":sum(r.checks for r in results),
        "policy_version":engine.policy_version,
    }
    print(json.dumps(summary),file=sys.stderr)
if __name__=="__main__":
    main()
