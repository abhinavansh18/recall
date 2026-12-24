import argparse
import json
from pathlib import Path
from . import Index

parser = argparse.ArgumentParser()
parser.add_argument("action",choices=["index","search","demo"])
parser.add_argument("value",nargs="?",default="")
parser.add_argument("--db",default="recall.db")
args = parser.parse_args()
if args.action == "index" and (not args.value or not Path(args.value).is_dir()):
    parser.error("Supply an existing directory to index")
idx = Index(":memory:" if args.action=="demo" else args.db)
if args.action=="index":
    result = idx.sync(args.value)
else:
    if args.action=="demo":
        idx.sync()
    result = idx.search(args.value)
print(json.dumps(result,ensure_ascii=False,indent=2))
