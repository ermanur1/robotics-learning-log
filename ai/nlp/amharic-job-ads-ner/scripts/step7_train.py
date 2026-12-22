
import json
import os
import sys
import warnings

warnings.filterwarnings("ignore")

from datasets import Dataset
from seqeval.metrics import classification_report, f1_score
from transformers import (AutoModelForTokenClassification, AutoTokenizer,
                          DataCollatorForTokenClassification, Trainer, TrainingArguments, set_seed)

MODEL = os.environ.get("NER_MODEL", "Davlan/afro-xlmr-base")
MAX_LEN = 512
SEED = 42
LABELS = ["O", "B-JOB_TITLE", "I-JOB_TITLE", "B-COMPANY", "I-COMPANY", "B-LOCATION", "I-LOCATION"]
L2I = {l: i for i, l in enumerate(LABELS)}

RUNS = {
    "gold": (["data/ner_train_gold.jsonl"], int(os.environ.get("EPOCHS_GOLD", 12))),
    "gold_silver": (["data/ner_train_gold.jsonl", "data/ner_train_silver.jsonl"], int(os.environ.get("EPOCHS_SILVER", 6))),
}


def load(paths):
    rows = []
    for p in paths:
        rows += [json.loads(l) for l in open(p, encoding="utf-8")]
    return rows


tokenizer = AutoTokenizer.from_pretrained(MODEL)


def encode(batch):
    enc = tokenizer(batch["tokens"], is_split_into_words=True, truncation=True, max_length=MAX_LEN)
    labels = []
    for i, tags in enumerate(batch["tags"]):
        word_ids, prev, row = enc.word_ids(i), None, []
        for w in word_ids:
            row.append(-100 if w is None or w == prev else L2I[tags[w]])
            prev = w
        labels.append(row)
    enc["labels"] = labels
    return enc


def to_dataset(rows):
    ds = Dataset.from_list([{"tokens": r["tokens"], "tags": r["tags"]} for r in rows])
    return ds.map(encode, batched=True, remove_columns=["tokens", "tags"])


def word_predictions(trainer, rows):
    """Predict, then map sub-word predictions back to one tag per word."""
    out = trainer.predict(to_dataset(rows))
    pred_ids = out.predictions.argmax(-1)
    results = []
    for i, r in enumerate(rows):
        enc = tokenizer(r["tokens"], is_split_into_words=True, truncation=True, max_length=MAX_LEN)
        tags, prev = ["O"] * len(r["tokens"]), None
        for pos, w in enumerate(enc.word_ids()):
            if w is not None and w != prev:
                tags[w] = LABELS[pred_ids[i][pos]]
            prev = w
        for j in range(1, len(tags)):
            if tags[j].startswith("I-") and tags[j - 1][2:] != tags[j][2:]:
                tags[j] = "B-" + tags[j][2:]
        if tags and tags[0].startswith("I-"):
            tags[0] = "B-" + tags[0][2:]
        results.append(tags)
    return results


def train(run):
    files, epochs = RUNS[run]
    set_seed(SEED)
    train_rows, val_rows, test_rows = load(files), load(["data/ner_val.jsonl"]), load(["data/ner_test.jsonl"])
    print(f"\n==== run '{run}': {len(train_rows)} train, {len(val_rows)} val, {len(test_rows)} test ====")

    model = AutoModelForTokenClassification.from_pretrained(
        MODEL, num_labels=len(LABELS), id2label=dict(enumerate(LABELS)), label2id=L2I)

    def metrics(p):
        preds, labels = p.predictions.argmax(-1), p.label_ids
        true = [[LABELS[l] for l in row if l != -100] for row in labels]
        pred = [[LABELS[q] for q, l in zip(prow, lrow) if l != -100] for prow, lrow in zip(preds, labels)]
        return {"f1": f1_score(true, pred)}

    steps = -(-len(train_rows) // 8) * epochs
    args = TrainingArguments(
        output_dir=f"models/{run}", num_train_epochs=epochs, learning_rate=3e-5,
        per_device_train_batch_size=8, per_device_eval_batch_size=16, weight_decay=0.01,
        warmup_steps=int(0.1 * steps), eval_strategy="epoch", save_strategy="epoch", save_total_limit=1,
        load_best_model_at_end=True, metric_for_best_model="f1", logging_steps=20,
        report_to="none", seed=SEED, fp16=bool(int(os.environ.get("FP16", "1"))),
    )
    trainer = Trainer(model=model, args=args, train_dataset=to_dataset(train_rows),
                      eval_dataset=to_dataset(val_rows), compute_metrics=metrics,
                      data_collator=DataCollatorForTokenClassification(tokenizer))
    trainer.train()
    trainer.save_model(f"models/{run}")

    preds = word_predictions(trainer, test_rows)
    with open(f"data/pred_model_{run}.jsonl", "w", encoding="utf-8") as f:
        for r, tags in zip(test_rows, preds):
            f.write(json.dumps({"id": r["id"], "tags": tags}, ensure_ascii=False) + "\n")
    print(classification_report([r["tags"] for r in test_rows], preds, digits=3))


if __name__ == "__main__":
    for run in (sys.argv[1:] or list(RUNS)):
        train(run)