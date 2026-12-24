import math
import statistics
import time
import tracemalloc
from recall import Index

cases = {"eviction":[0],"memoria":[0,1],"पासवर्ड":[4],"restore":[2,6],
         "velocidad":[5,7],"ranking":[3,8],"datos":[2,6],"खोज":[3,5,8]}
tracemalloc.start()
idx = Index()
idx.sync()
from recall import DATA
for hybrid in [False, True]:
    samples = []
    metrics = []
    for q, ids in cases.items():
        expected = {DATA["docs"][i][0] for i in ids}
        for _ in range(30):
            idx.cached.cache_clear()
            start = time.perf_counter_ns()
            results = idx.search(q,3,hybrid)
            samples.append((time.perf_counter_ns()-start)/1e6)
        hits = [rank for rank,r in enumerate(results,1) if r["title"] in expected]
        dcg = lambda ranks: sum(1/math.log2(i+1) for i in ranks)
        metrics.append((len(hits)/len(ids),1/hits[0] if hits else 0,dcg(hits)/dcg(range(1,len(ids)+1))))
    print("Hybrid" if hybrid else "Lexical","Recall/MRR/NDCG@3",
          *[round(statistics.mean(col),3) for col in zip(*metrics)],
          "p95 ms",round(sorted(samples)[227],3),"Python peak KiB",tracemalloc.get_traced_memory()[1]//1024)
    tracemalloc.reset_peak()
