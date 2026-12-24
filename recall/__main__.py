import argparse
import json
from . import Index

parser = argparse.ArgumentParser()
parser.add_argument("action",choices=["index","search","demo"])
parser.add_argument("value",nargs="?",default="")
parser.add_argument("--db",default="recall.db")
args = parser.parse_args()
idx = Index(":memory:" if args.action=="demo" else args.db)
if args.action=="index":
    if not args.value:
        parser.error("Supply a directory")
    result = idx.sync(args.value)
else:
    if args.action=="demo":
        idx.sync()
    result = idx.search(args.value)
print(json.dumps(result,ensure_ascii=False,indent=2))
