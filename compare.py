"""Compare payout decisions. Run offline with the Python standard library."""
import json
import re
from pathlib import Path
from agent import check

def simple(text):
    raw = re.findall(r"(?:US\$|USD\s*\$?|\$)\s*([0-9][0-9,]*)", text, re.I)
    return max((int(x.replace(",", "")) for x in raw), default=None)

def report(items):
    stats = {}
    for item in items:
        text, faq = item["text"], item.get("faq", "")
        target = item["usd"], item["unit"]
        a, b = check(text), check(text, faq)
        candidates = {
            "largest": (simple(text + "\n" + faq), None),
            "rules": (a["usd"], a["unit"]),
            "both": (b["usd"], b["unit"]),
            "copy": (b["usd"], b["unit"]) if b["unit"] in ("team","person") else (None,None),
        }
        for name, claim in candidates.items():
            s = stats.setdefault(name, dict(n=0, amount=0, pair=0, false_amount=[], missed=[], wrong_unit=[], unsafe=[]))
            s["n"] += 1
            s["amount"] += claim[0] == target[0]
            s["pair"] += claim == target
            if claim[0] is None and target[0] is not None:
                s["missed"].append(item["id"])
            if claim[0] is not None:
                if claim[0] != target[0]:
                    s["false_amount"].append(item["id"])
                elif claim[1] != target[1]:
                    s["wrong_unit"].append(item["id"])
                if claim != target:
                    s["unsafe"].append(item["id"])
    return stats

if __name__ == "__main__":
    root = Path(__file__).parent
    data = [json.loads((root / p).read_text("utf-8")) for p in ["examples.json", "challenge.json"]]
    print(json.dumps(report(data[0] + data[1]), indent=2))
