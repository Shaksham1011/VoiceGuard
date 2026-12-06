"""Synthetic local benchmark; results are machine-specific and not a production capacity claim."""
import argparse, statistics, time
from voiceguard.engine import AuditEngine
from voiceguard.models import CallRecord, Turn

def percentile(values, p):
    values=sorted(values)
    if not values: return 0.0
    idx=min(len(values)-1, max(0, int(round((p/100)*(len(values)-1)))))
    return values[idx]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--calls",type=int,default=10000)
    parser.add_argument("--turns",type=int,default=6)
    args=parser.parse_args()
    if args.calls<1 or args.turns<1: parser.error("calls and turns must be positive")
    engine=AuditEngine()
    records=[
        CallRecord(f"bench-{i}",[
            Turn("user","Please help with my account.",j*100)
            if j%2==0 else Turn("assistant","I can help you review the request.",j*100)
            for j in range(args.turns)
        ]) for i in range(args.calls)
    ]
    lat=[]
    start=time.perf_counter()
    for call in records:
        t=time.perf_counter()
        engine.audit(call)
        lat.append((time.perf_counter()-t)*1000)
    elapsed=time.perf_counter()-start
    print(f"calls={args.calls}")
    print(f"turns_per_call={args.turns}")
    print(f"elapsed_seconds={elapsed:.6f}")
    print(f"calls_per_second={args.calls/elapsed:.2f}")
    print(f"latency_ms_p50={statistics.median(lat):.4f}")
    print(f"latency_ms_p95={percentile(lat,95):.4f}")
    print(f"latency_ms_p99={percentile(lat,99):.4f}")
    print("Note: synthetic single-process baseline; not a 100k/day deployment validation.")
if __name__=="__main__": main()
