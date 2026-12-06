"""Concurrent HTTP smoke/load test against a running VoiceGuard API."""
import argparse,json,time,statistics,urllib.request,urllib.error
from concurrent.futures import ThreadPoolExecutor,as_completed

PAYLOAD=json.dumps({"call_id":"load-test","turns":[
{"speaker":"user","text":"Please help me with my account","timestamp_ms":0},
{"speaker":"assistant","text":"I can help you review secure settings","timestamp_ms":100}
]}).encode()

def percentile(values,p):
    values=sorted(values)
    if not values:return 0
    return values[min(len(values)-1,int((p/100)*(len(values)-1)))]

def request(url):
    req=urllib.request.Request(url.rstrip("/")+"/audit",data=PAYLOAD,
        headers={"Content-Type":"application/json"},method="POST")
    started=time.perf_counter()
    try:
        with urllib.request.urlopen(req,timeout=20) as response:
            response.read()
            return (response.status,(time.perf_counter()-started)*1000)
    except Exception as e:
        return (0,(time.perf_counter()-started)*1000)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--url",required=True,help="Base URL, e.g. http://127.0.0.1:8000")
    parser.add_argument("--requests",type=int,default=500)
    parser.add_argument("--workers",type=int,default=20)
    args=parser.parse_args()
    if args.requests<1 or args.workers<1: parser.error("requests/workers must be positive")
    start=time.perf_counter(); results=[]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures=[pool.submit(request,args.url) for _ in range(args.requests)]
        for future in as_completed(futures): results.append(future.result())
    elapsed=time.perf_counter()-start
    lat=[x[1] for x in results]; ok=sum(x[0]==200 for x in results)
    print(json.dumps({"url":args.url,"requests":args.requests,"workers":args.workers,
      "successes":ok,"errors":args.requests-ok,"elapsed_seconds":round(elapsed,3),
      "requests_per_second":round(args.requests/elapsed,2),
      "latency_ms_p50":round(statistics.median(lat),2),
      "latency_ms_p95":round(percentile(lat,95),2),
      "latency_ms_p99":round(percentile(lat,99),2),
      "warning":"Run locally and on deployment; results depend on network, host plan, and workload."},indent=2))
if __name__=="__main__":main()
