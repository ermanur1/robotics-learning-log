
import glob
import json
import re

import pandas as pd
from seqeval.metrics import f1_score, precision_score, recall_score
from seqeval.metrics.sequence_labeling import get_entities

LABELS = ["JOB_TITLE", "COMPANY", "LOCATION"]
ADDIS = re.compile(r"(አድስ አበባ|አዲስ አበባ|አ/አ|አ\.አ|አ አ|Addis|ቦሌ|ቂርቆስ|አራዳ|ልደታ|ጉለሌ|የካ|ኮልፌ|ንፋስ ስልክ|"
                   r"አቃቂ|ለሚ ኩራ|መገናኛ|ሜክሲኮ|ፒያሳ|መርካቶ|ካዛንቺስ|ሳር ቤት|ሲኤምሲ|CMC|አየር ጤና|ጀሞ|"
                   r"አያት|ሃያት|ሰሚት|ለቡ|ቃሊቲ|ገርጂ|ጎፋ|ሳሪስ|ቄራ|ሾላ|ኮተቤ|አዋሬ|መካኒሳ)")


def load_jsonl(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]


def scores(gold, pred):
    row = {"F1 (all)": f1_score(gold, pred), "precision": precision_score(gold, pred),
           "recall": recall_score(gold, pred)}
    for lab in LABELS:
        g = [[t if t.endswith(lab) else "O" for t in s] for s in gold]
        p = [[t if t.endswith(lab) else "O" for t in s] for s in pred]
        row[f"F1 {lab}"] = f1_score(g, p) if any(t != "O" for s in g for t in s) else float("nan")
    return row


# ------------------------------------------------------------- groups for the audit
def gender_of(text):
    m = re.search(r"[ጾፆጸ]ታ\s*[:፡፦\-]*\s*([^\n]{0,25})", text)
    if not m:
        return "not stated"
    v = m.group(1)
    women, men = bool(re.search(r"ሴ", v)), bool(re.search(r"ወንድ|ወ/|ወ ", v))
    if re.search(r"አይለይም|ሁለቱም|ማንኛውም|ወ/ሴ|ሴ/ወ", v) or (women and men):
        return "either"
    return "women only" if women else "men only" if men else "not stated"


def region_of(tokens, tags):
    places = [" ".join(tokens[s:e + 1]) for lab, s, e in get_entities(tags) if lab == "LOCATION"]
    if not places:
        return "no place named"
    return "Addis Ababa" if any(ADDIS.search(p) for p in places) else "outside Addis"


# ------------------------------------------------------------- privacy check
PII = {"phone-like digits": r"(?<![\d,.])\d{9,13}(?![\d,.])|(?:\+?251|0)9\d(?:[\s\-]?\d){7}",
       "email": r"\b[\w.+-]+@[\w-]+\.\w+", "@handle": r"@\w{3,}", "link": r"https?://|t\.me/|www\."}


def privacy_check():
    rows = []
    for path in ["data/ner_train_gold.jsonl", "data/ner_train_silver.jsonl", "data/ner_val.jsonl",
                 "data/ner_test.jsonl"]:
        texts = [" ".join(d["tokens"]) for d in load_jsonl(path)]
        row = {"file": path.split("/")[-1], "ads": len(texts)}
        for name, pat in PII.items():
            row[name] = sum(bool(re.search(pat, t)) for t in texts)
        row["[PHONE] tags (masked)"] = sum(t.count("[PHONE]") for t in texts)
        rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------- hybrid: rules + model
def hybrid(rule_tags, model_tags):
    tags = list(rule_tags)
    for lab, s, e in get_entities(model_tags):
        if all(t == "O" for t in tags[s:e + 1]):
            tags[s] = "B-" + lab
            for k in range(s + 1, e + 1):
                tags[k] = "I-" + lab
    return tags


def write_hybrid(rules="rules_v1", model="model_gold"):
    try:
        r = {d["id"]: d["tags"] for d in load_jsonl(f"data/pred_{rules}.jsonl")}
        m = {d["id"]: d["tags"] for d in load_jsonl(f"data/pred_{model}.jsonl")}
    except FileNotFoundError:
        return
    with open("data/pred_hybrid.jsonl", "w", encoding="utf-8") as f:
        for ad_id in r:
            f.write(json.dumps({"id": ad_id, "tags": hybrid(r[ad_id], m[ad_id])}, ensure_ascii=False) + "\n")


def main():
    write_hybrid()
    test = load_jsonl("data/ner_test.jsonl")
    texts = {t["data"]["ad_id"]: t["data"]["text"] for t in json.load(open("data/to_label.json", encoding="utf-8"))}
    gold = [d["tags"] for d in test]
    systems = {}
    for path in sorted(glob.glob("data/pred_*.jsonl")):
        pred = {d["id"]: d["tags"] for d in load_jsonl(path)}
        systems[path[len("data/pred_"):-len(".jsonl")]] = [pred[d["id"]] for d in test]

    overall = pd.DataFrame({name: scores(gold, pred) for name, pred in systems.items()}).T.round(3)
    overall.to_csv("data/results_overall.csv")
    print("==== Main comparison (test set, %d ads) ====\n" % len(test), overall.to_string(), "\n")

    groups = {
        "channel": ["Afriwork" if d["source"] == "afriworkamharic" else "other channels" for d in test],
        "gender": [gender_of(texts[d["id"]]) for d in test],
        "region": [region_of(d["tokens"], d["tags"]) for d in test],
    }
    rows = []
    for gname, values in groups.items():
        for value in sorted(set(values)):
            idx = [i for i, v in enumerate(values) if v == value]
            g = [gold[i] for i in idx]
            row = {"group": gname, "value": value, "test ads": len(idx)}
            for name, pred in systems.items():
                row[name] = round(f1_score(g, [pred[i] for i in idx]), 3) if any(
                    t != "O" for s in g for t in s) else float("nan")
            rows.append(row)
    by_group = pd.DataFrame(rows)
    by_group.to_csv("data/results_by_group.csv", index=False)
    print("==== Bias audit: F1 per group (small groups are uncertain) ====\n", by_group.to_string(index=False), "\n")

    priv = privacy_check()
    priv.to_csv("data/privacy_check.csv", index=False)
    print("==== Privacy check: ads still containing personal data ====\n", priv.to_string(index=False), "\n")

    best = overall["F1 (all)"].idxmax()
    with open(f"data/errors_{best}.txt", "w", encoding="utf-8") as f:
        for d, pred in zip(test, systems[best]):
            g, p = set(get_entities(d["tags"])), set(get_entities(pred))
            if g != p:
                show = lambda ents: [(lab, " ".join(d["tokens"][s:e + 1])) for lab, s, e in sorted(ents, key=lambda x: x[1])]
                f.write(f"==== {d['id']} ({d['source']})\nmissed : {show(g - p)}\nwrong  : {show(p - g)}\n\n")
    print(f"best system: {best}; its mistakes -> data/errors_{best}.txt")


if __name__ == "__main__":
    main()