"""Re-run labeled examples with local Future AGI equals checks. No outbound data."""
import json
from pathlib import Path
from server import inspect, compare, provider
root = Path(__file__).resolve().parent
def benchmark(filename):
    examples=json.loads((root/filename).read_text(encoding="utf-8-sig"))
    results=[]
    for x in examples:
        out=inspect(x['text'],x.get('faq',''))
        chosen={k:out[k] for k in ('usd','unit')}
        target={k:x[k] for k in ('usd','unit')}
        result=compare(chosen,target)
        if result != (chosen == target):
            raise RuntimeError("Comparator disagreement")
        results.append(dict(id=x['id'],match=result,actual=chosen,gold=target,
                            trace=out['trace'],checks=out['evaluation']))
    print(filename, len(results), sum(r["match"] for r in results),
          "wrong_amount",sum(r['actual']['usd'] is not None and r['gold']['usd']!=r['actual']['usd'] for r in results),
          "miss",sum(r["actual"]["usd"] is None and r["gold"]["usd"] is not None for r in results))
    return results
if __name__ == "__main__":
    import sys
    try:
        for fn in sys.argv[1:] or ["examples.json"]:
            res=benchmark(fn)
            print("Mismatches:",[x["id"] for x in res if not x["match"]])
    finally:
        provider.shutdown()
