"""One-shot: text -> human_edited_content in an annotations.json.

Idempotent; run once per book directory outside this repo.
"""
import json, sys
from pathlib import Path

for p in map(Path, sys.argv[1:]):
    data = json.loads(p.read_text(encoding="utf-8"))
    n = 0
    for rec in data.values():
        if "text" in rec:
            rec["human_edited_content"] = rec.pop("text")
            n += 1
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                 encoding="utf-8")
    print(f"{p}: renamed {n} records")
