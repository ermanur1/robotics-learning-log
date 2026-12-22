
import json
import re
from collections import Counter

import pandas as pd
from seqeval.metrics import classification_report

import step4_prefill as rules
from step5_prepare import propagate, to_bio

TEST = "data/ner_test.jsonl"
GUESSES = "data/to_label.json"
ALL_ADS = "data/processed_ads.csv"


def load_jsonl(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]


# ------------------------------------------------------------- rule v2: name after ድርጅታችን
def common_words(n=500):
    counts = Counter(w for t in pd.read_csv(ALL_ADS).text_norm for w in t.split())
    return {w for w, _ in counts.most_common(n)}


COMMON = common_words()
OUR = re.compile(r"(?<!\S)(ድርጅታችን|ተቋማችን)\s+")


def our_company_spans(text):
    spans = []
    for m in OUR.finditer(text):
        pos, words = m.end(), []
        for w in re.finditer(r"\S+", text[pos:]):
            word = w.group()
            if (word in COMMON or not re.search(r"[\u1200-\u137FA-Za-z]", word) or len(words) == 4
                    or re.match(r"[በለ]", word)):
                break
            if "\n" in text[pos:pos + w.start()]:
                break
            words.append((pos + w.start(), pos + w.end()))
        if words:
            spans.append((words[0][0], words[-1][1], "COMPANY", "company_rule"))
    return spans


def rules_v2(text, title_re, company_re):
    spans = rules.field_spans(text) + rules.company_spans(text) + our_company_spans(text)
    has_title = any(l == "JOB_TITLE" for _, _, l, _ in spans)
    return rules.resolve(spans + rules.list_spans(text, title_re, company_re, has_title))


def main():
    test = load_jsonl(TEST)
    guesses = {t["data"]["ad_id"]: t for t in json.load(open(GUESSES, encoding="utf-8"))}
    titles, companies = rules.harvest_lists(pd.read_csv(ALL_ADS))
    title_re, company_re = rules.list_regex(titles), rules.list_regex(companies)

    gold, outputs = [d["tags"] for d in test], {"rules_v1": [], "rules_v2": []}
    for d in test:
        text = guesses[d["id"]]["data"]["text"]
        v1 = [(r["value"]["start"], r["value"]["end"], r["value"]["labels"][0])
              for r in guesses[d["id"]]["predictions"][0]["result"]]
        v2 = [(s, e, l) for s, e, l, _ in rules_v2(text, title_re, company_re)]
        for name, spans in (("rules_v1", v1), ("rules_v2", v2)):
            tokens, tags = to_bio(text, propagate(text, spans))
            assert tokens == d["tokens"]
            outputs[name].append(tags)

    for name, preds in outputs.items():
        with open(f"data/pred_{name}.jsonl", "w", encoding="utf-8") as f:
            for d, tags in zip(test, preds):
                f.write(json.dumps({"id": d["id"], "tags": tags}, ensure_ascii=False) + "\n")
        print(f"==== {name} ====")
        print(classification_report(gold, preds, digits=3))


if __name__ == "__main__":
    main()