"""Measure uncached top-k concept search independently of index construction."""
import statistics
import time
import tracemalloc

from recall import Index, vector


def main():
    idx = Index()
    bits = sum(1 << i for i in vector(["memoria"]))
    if not bits:
        raise RuntimeError("The sample vocabulary must include memoria")
    rows = ((str(i), "x"*1000, "Code", str(i), bits) for i in range(5000))
    idx.db.executemany("INSERT INTO docs VALUES(?,?,?,?,?)", rows)
    samples = []
    for _ in range(9):
        idx.cached.cache_clear()
        start = time.perf_counter_ns()
        result = idx.search("memoria", 3)
        samples.append((time.perf_counter_ns() - start) / 1e6)
        if [item["title"] for item in result] != ["0", "1", "2"]:
            raise RuntimeError("Unexpected top-k tie ordering")
    idx.cached.cache_clear()
    tracemalloc.start()
    idx.search("memoria", 3)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    idx.db.close()
    print(f"Median {statistics.median(samples):.3f} ms, Python peak {peak/1024:.1f} KiB")


if __name__ == "__main__":
    main()
