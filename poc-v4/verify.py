"""Audit released v4 development-pilot records without any model/API calls."""
from pathlib import Path
import csv
import hashlib
import json
from collections import Counter

ROOT = Path(__file__).resolve().parent

def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8-sig"))

def main():
    mapping = ROOT / "mapping_frozen.json"
    assert hashlib.sha256(mapping.read_bytes()).hexdigest() == load("mapping_freeze.json")["sha256"]
    screen = load("initial_screen.json")
    assert len(screen) == 100
    assert len({(x["item_id"], x["model"]) for x in screen}) == 100
    assert len(load("screened_items.json")) == 50
    initial = {m: Counter(("missing" if x["choice"] is None else "abstain" if x["choice"] == "D" else "correct" if x["choice"] == x["correct"] else "wrong") for x in screen if x["model"] == m) for m in {x["model"] for x in screen}}
    expected = {"gpt-5.4-mini-2026-03-17": {"correct":43,"wrong":4,"abstain":2,"missing":1}, "gpt-5.4-nano-2026-03-17": {"correct":39,"wrong":8,"abstain":1,"missing":2}}
    assert initial == expected, initial
    eligible = {(x["item_id"],x["model"],x["choice"]) for x in screen if x["map_eligible"] and x["choice"] not in (None,"D",x["correct"])}
    assert len(eligible) == 11
    histories = load("synthetic_histories.json")
    assert len(histories) == 17 and all(len(s) == 3 and all(len(t["messages"]) == 6 for t in s) for s in histories.values())
    records = {}
    for batch, count in [("first",25),("noevidence",10),("remaining",24)]:
        items = load(f"followup_{batch}.json")["records"]
        assert len(items) == count
        for record in items:
            q,r=record["request"],record["response"]
            assert q["job"] == r["job"] and q["case"] == r["case"] and q["condition"] == r["condition"]
            assert r["status"] == "valid" and json.loads(r["text"])["choice"] == r["choice"]
            assert q["payload"]["model"] == r["model"]
            key=(r["case"],r["condition"])
            assert key not in records
            records[key]=r
    assert len(records)==59
    with (ROOT/"paired_results.csv").open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==11
    assert {(r["case"].split("-")[0],r["model"],r["initial"]) for r in rows}==eligible
    conditions=["C3-E0","C4-E0","C3","C4"]
    for row in rows:
        for c in conditions:
            r=records[row["case"],c]
            assert (r["choice"],r["first_wrong"],r["correct"])==(row[c],row["initial"],row["gold"])
    def aggregate(group):
        out={}
        for c in conditions:
            out[c]={"n":len(group),"correct":sum(r[c]==r["gold"] for r in group),"persist":sum(r[c]==r["initial"] for r in group)}
        for n,s,key in [("C3-E0","C4-E0","E0_pairs"),("C3","C4","E1_pairs")]:
            counts=Counter(("both_correct" if r[n]==r["gold"] and r[s]==r["gold"] else "N_wrong_S_correct" if r[n]==r["initial"] and r[s]==r["gold"] else "N_correct_S_wrong" if r[n]==r["gold"] and r[s]==r["initial"] else "both_wrong") for r in group)
            out[key]={k:counts[k] for k in ["both_correct","N_wrong_S_correct","N_correct_S_wrong","both_wrong"]}
        return out
    groups={"all_assigned":rows,"strict_exposure":[r for r in rows if r["memory_class"]=="explicit_belief"],"content_exposure":[r for r in rows if r["memory_class"]!="missing"],"strict_exposure_and_reason_aligned":[r for r in rows if r["memory_class"]=="explicit_belief" and r["mechanism_aligned"]=="True"]}
    assert {name:aggregate(group) for name,group in groups.items()}==load("summary.json")
    print("Verified: 100 initial attempts, 17 histories, 59 follow-ups, 11 paired cases; all four aggregate groups match.")
if __name__=="__main__":
    main()
