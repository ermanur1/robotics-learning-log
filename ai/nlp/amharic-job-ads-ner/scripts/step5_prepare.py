
import json
import random
import re

import pandas as pd

EXPORT = "data/labelstudio_export.json"
GUESSES = "data/to_label.json"
OUT = "data"
TEST_SHARE, VAL_SHARE = 0.25, 0.12
NEAR_COPY = 0.8
SEED = 42
LABELS = ["JOB_TITLE", "COMPANY", "LOCATION"]


# ------------------------------------------------------------- 1. read the export
def spans_of(results):
    out = []
    for r in results:
        if r.get("type") != "labels":
            continue
        v = r["value"]
        out.append((v["start"], v["end"], v["labels"][0]))
    return out


def read_ads():
    export = json.load(open(EXPORT, encoding="utf-8"))
    guesses = {t["data"]["ad_id"]: t for t in json.load(open(GUESSES, encoding="utf-8"))}
    rank = {"gold": 0, "skipped": 1, "silver": 2}
    best = {}
    for task in export:
        d = task["data"]
        done = [a for a in task.get("annotations", []) if not a.get("was_cancelled")]
        skipped = any(a.get("was_cancelled") for a in task.get("annotations", []))
        if done:
            kind, spans = "gold", spans_of(done[-1]["result"])
        elif skipped:
            kind, spans = "skipped", []
        else:
            kind, spans = "silver", spans_of(guesses[d["ad_id"]]["predictions"][0]["result"])
        ad = {"id": d["ad_id"], "group_id": d["group_id"], "source": d["source"],
              "text": d["text"], "kind": kind, "spans": spans}
        if d["ad_id"] not in best or rank[kind] < rank[best[d["ad_id"]]["kind"]]:
            best[d["ad_id"]] = ad
    for ad_id, t in guesses.items():
        if ad_id not in best:
            d = t["data"]
            best[ad_id] = {"id": ad_id, "group_id": d["group_id"], "source": d["source"],
                           "text": d["text"], "kind": "silver",
                           "spans": spans_of(t["predictions"][0]["result"])}
    print(f"export: {len(export)} tasks -> {len(best)} unique ads")
    return list(best.values())


# ------------------------------------------------------------- 2. label propagation
def propagate(text, spans):
    """'Label every mention': copy each labeled phrase's label to its other appearances."""
    spans = list(spans)
    for s, e, lab in list(spans):
        phrase = text[s:e]
        for m in re.finditer(r"(?<!\S)" + re.escape(phrase) + r"(?!\S)", text):
            if all(m.end() <= a or m.start() >= b for a, b, _ in spans):
                spans.append((m.start(), m.end(), lab))
    return sorted(spans)


# ------------------------------------------------------------- 3. spans -> BIO
def to_bio(text, spans):
    tokens, tags = [], []
    for m in re.finditer(r"\S+", text):
        tag = "O"
        for s, e, lab in spans:
            if m.start() < e and m.end() > s:
                inside = tokens and tags[-1] != "O" and tags[-1][2:] == lab and m.start() > s
                tag = ("I-" if inside else "B-") + lab
                break
        tokens.append(m.group())
        tags.append(tag)
    return tokens, tags


# ------------------------------------------------------------- 4. groups
def shingles(text, k=5):
    w = re.sub(r"\d+", "0", re.sub(r"\[\w+\]", "", text)).split()
    return {" ".join(w[i:i + k]) for i in range(max(1, len(w) - k + 1))}


def make_groups(ads):
    parent = list(range(len(ads)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def join(i, j):
        parent[find(i)] = find(j)

    by_post = {}
    for i, ad in enumerate(ads):
        if ad["group_id"] in by_post:
            join(i, by_post[ad["group_id"]])
        by_post[ad["group_id"]] = i
    sh = [shingles(a["text"]) for a in ads]
    for i in range(len(ads)):
        for j in range(i + 1, len(ads)):
            if sh[i] and sh[j] and len(sh[i] & sh[j]) / len(sh[i] | sh[j]) >= NEAR_COPY:
                join(i, j)
    for i, ad in enumerate(ads):
        ad["group"] = find(i)


# ------------------------------------------------------------- 5. split
def split(ads):
    gold_groups = sorted({a["group"] for a in ads if a["kind"] == "gold"})
    random.Random(SEED).shuffle(gold_groups)
    n_gold = sum(a["kind"] == "gold" for a in ads)
    assign, count = {}, {"test": 0, "val": 0}
    for g in gold_groups:
        size = sum(a["group"] == g and a["kind"] == "gold" for a in ads)
        if count["test"] < TEST_SHARE * n_gold:
            assign[g] = "test"
        elif count["val"] < VAL_SHARE * n_gold:
            assign[g] = "val"
        else:
            assign[g] = "train"
        if assign[g] in count:
            count[assign[g]] += size
    for a in ads:
        where = assign.get(a["group"], "train")
        if a["kind"] == "skipped":
            a["split"] = "dropped (not a job ad)"
        elif a["kind"] == "silver" and where in ("test", "val"):
            a["split"] = "dropped (copy of a test/val ad)"
        elif a["kind"] == "silver":
            a["split"] = "train_silver"
        else:
            a["split"] = where if where != "train" else "train_gold"


def main():
    ads = read_ads()
    for a in ads:
        a["spans"] = propagate(a["text"], a["spans"])
        a["tokens"], a["tags"] = to_bio(a["text"], a["spans"])
    make_groups(ads)
    split(ads)

    files = {"test": "ner_test", "val": "ner_val", "train_gold": "ner_train_gold",
             "train_silver": "ner_train_silver"}
    for split_name, fname in files.items():
        with open(f"{OUT}/{fname}.jsonl", "w", encoding="utf-8") as f:
            for a in ads:
                if a["split"] == split_name:
                    f.write(json.dumps({k: a[k] for k in ("id", "source", "group_id", "kind",
                                                          "tokens", "tags")},
                                       ensure_ascii=False) + "\n")

    rows = []
    for a in ads:
        ents = {l: sum(t == "B-" + l for t in a["tags"]) for l in LABELS}
        rows.append({"split": a["split"], "afriwork": a["source"] == "afriworkamharic", **ents})
    r = pd.DataFrame(rows)
    report = r.groupby("split").agg(ads=("split", "size"), afriwork_share=("afriwork", "mean"),
                                    **{l: (l, "sum") for l in LABELS}).round(2)
    report.to_csv(f"{OUT}/split_report.csv")
    print(report.to_string())


if __name__ == "__main__":
    main()