# Amharic Job Ads NER

Extracting **JOB_TITLE**, **COMPANY** and **LOCATION** from Amharic job advertisements posted on Ethiopian Telegram channels.

Assignment 2 (Project 3: Job postings NER), Natural Language Processing, AASTU · Ermias Nursefa

## Result

A hybrid of hand-written rules and a fine-tuned AfroXLMR model scores **F1 0.791** on 91 human-checked test ads. It finds 85% of all entities, against 69% for the rules alone.

| System | F1 | Precision | Recall | JOB_TITLE | COMPANY | LOCATION |
|---|---|---|---|---|---|---|
| **Hybrid (rules + model)** | **0.791** | 0.739 | **0.851** | 0.828 | **0.620** | **0.835** |
| Rules v1 (baseline) | 0.775 | **0.887** | 0.688 | **0.835** | 0.596 | 0.804 |
| Rules v2 (+ name after ድርጅታችን) | 0.770 | 0.874 | 0.688 | 0.835 | 0.576 | 0.804 |
| AfroXLMR, gold labels only | 0.712 | 0.686 | 0.741 | 0.784 | 0.450 | 0.754 |
| AfroXLMR, gold + silver labels | 0.692 | 0.687 | 0.697 | 0.798 | 0.288 | 0.772 |

Entity-level scores with `seqeval`. Full tables: [`results/`](results/).

![F1 by label](images/f1_by_label.png)

![Precision and recall](images/precision_recall.png)

## Data Source

**Self-collected.** 14,723 posts exported from seven public Amharic job channels on Telegram. The exports were provided by the channel owners, with their permission, for this course project.

| Channel | Posts | Period |
|---|---|---|
| afriworkamharic | 9,772 | 2022–2026 |
| Ethiojob1vacancy | 3,094 | 2021–2026 |
| Ethiojobs2000 | 1,256 | 2018–2026 |
| HalalDigitalNetwork | 311 | 2022–2026 |
| Ethiojobshubs | 252 | 2024–2026 |
| ethiopagejobs | 24 | 2018–2025 |
| vacancynew | 14 | 2019–2022 |

**Consent.** The channel owners shared their exports for this project and agreed to their use and publication. Phone numbers, e-mails, links, @handles and personal names are masked from step 2 on, so every file after `data/raw/` is free of contact details. The data is in [`data/`](data/): raw exports, processed ads, labels and train/test splits. The trained models (1.1 GB each) are not included; step 7 rebuilds them.

After cleaning (step 2), 10,610 unique Amharic job ads remain. 1,200 were drawn for labeling: half from Afriwork, half from the other channels.

| Label set | Ads | Used for |
|---|---|---|
| Gold: checked by hand in Label Studio | 363 | test 91 · validation 44 · training 228 |
| Silver: rule guesses, not checked | 773 | training only |
| Skipped: not a job ad | 58 | removed |
| Near-copies of test/validation ads | 6 | removed (no leakage) |

Labels follow [`LABELING_GUIDE.md`](LABELING_GUIDE.md). One annotator labeled all gold ads.

### Labeling in Label Studio

Each ad opened with the rule guesses already marked; every guess was checked and fixed by hand.

**Rule mistakes, corrected by hand.** The rules marked "1 , , , , , ሴክሬተሪ" with stray commas, "ድርጅት ጽ/ቤት" ("the organization's office") as a LOCATION and "ደረጃ" ("grade") as a JOB_TITLE.

![Rule mistakes in Label Studio](images/labeling_rule_errors.png)

**An ad with several positions.** All five job titles and the company were found.

![Ad with five positions](images/labeling_multi_position.png)

**A company the rules missed.** "ኢ. ግራት ቴክኖሎጅ" appears in the description, not in a field, so it was added by hand.

![Company missed by the rules](images/labeling_missed_company.png)

## Pipeline

The notebook [`nlp_assignment2.ipynb`](nlp_assignment2.ipynb) runs every step from top to bottom. Each step's script is also in [`scripts/`](scripts/).

| Step | Script | What it does |
|---|---|---|
| 1 | (notebook) | Load the 7 raw CSV exports |
| 2 | `step2_clean.py` | Cut footers, promos and channel names; mask phones, emails, links, @handles and names; drop junk, news, exam lists and duplicates; split ads with several positions |
| 3 | `step3_amharic.py` | Amharic processing with **amseg**: normalize spelling and punctuation, split into words, cut long ads into chunks |
| 4 | `step4_prefill.py` | Pick 1,200 ads and pre-fill labels with rules (field patterns, company endings, place and title lists) |
| – | Label Studio | Check and fix the pre-filled labels by hand ([`data/labeling/label_config.xml`](data/labeling/label_config.xml)) |
| 5 | `step5_prepare.py` | Convert labels to BIO tags, propagate labels to repeated mentions, group near-copies, split test / validation / train |
| 6 | `step6_baseline.py` | Score the rules (baseline) |
| 7 | `step7_train.py` | Fine-tune `Davlan/afro-xlmr-base` twice: gold only, and gold + silver |
| 8 | `step8_evaluate.py` | Compare all systems, build the hybrid, run the bias audit and privacy check |
| – | `make_charts.py` | Draw the charts in [`images/`](images/) from the step 7 logs and step 8 results |

![Validation F1 per epoch](images/training_curve.png)

### How to run

1. Open the notebook in Google Colab and set **Runtime → Change runtime type → T4 GPU**.
2. Put the input files in Google Drive:
   ```
   My Drive/nlp_assignment2/
       ├── Raw/              the 7 *_raw.csv exports       (from data/raw/)
       ├── label.json        Label Studio export            (from data/labeling/)
       └── to_label.json     the 1,200 ads to label         (from data/labeling/)
   ```
3. **Runtime → Run all.** About 30 minutes on a T4, most of it training.

Requirements: [`requirements.txt`](requirements.txt).

## Repository structure

```
Amharic-Job-Ads-NER/
├── nlp_assignment2.ipynb      the full pipeline, steps 2 to 8 (run this)
├── scripts/                   each step's script, as written by the notebook
│   ├── step2_clean.py … step8_evaluate.py
│   └── make_charts.py
├── data/
│   ├── raw/                   the 7 Telegram exports (*_raw.csv)
│   ├── processed/             clean_ads.csv (step 2), processed_ads.csv (step 3), cleaning_report.csv
│   ├── labeling/              to_label.json (1,200 ads + rule guesses), label.json (Label Studio export),
│   │                          label_config.xml, prefill_report.csv
│   ├── splits/                ner_train_gold / ner_train_silver / ner_val / ner_test .jsonl (BIO tags)
│   └── predictions/           test-set predictions of every system (steps 6 to 8)
├── results/                   score tables from step 8
├── images/                    charts, Label Studio screenshots and the demo app
├── report/                    the IEEE report (PDF and LaTeX source)
├── slides/                    the presentation slides
├── LABELING_GUIDE.md          the rules used to label the ads
├── requirements.txt
└── README.md
```

Trained models are not included (too large for GitHub); step 7 rebuilds them.

## Ethical audit

**Privacy.** Phone numbers, emails, links, Telegram handles and names after titles (አቶ, ወ/ሮ, ዶ/ር …) are masked in step 2. A check in step 8 finds none left in any training, validation or test file.

**Bias (F1 of the hybrid per group on the test set):**

| Group | Ads | Hybrid | Rules v1 | Model (gold) |
|---|---|---|---|---|
| Afriwork | 56 | 0.874 | 0.910 | 0.838 |
| Other channels | 35 | 0.718 | 0.625 | 0.599 |
| Addis Ababa | 64 | 0.817 | 0.894 | 0.702 |
| Outside Addis | 11 | 0.783 | 0.463 | 0.773 |
| No place named | 16 | 0.673 | 0.451 | 0.681 |
| Women only | 21 | 0.877 | 0.905 | 0.759 |
| Men only | 7 | 0.955 | 0.850 | 0.930 |

- **Channel:** every system is weaker on free-text channels than on Afriwork's fixed format.
- **Region:** the rules fail outside Addis Ababa (0.46), because their place list is mostly Addis. The model and the hybrid are far more even.
- **Gender:** no clear gap; the men-only group (7 ads) is too small to judge.

![F1 by region](images/bias_region.png)

![F1 by channel](images/bias_channel.png)

## Limitations

- 91 test ads: differences of about 0.01 F1 are within noise.
- One annotator; no inter-annotator agreement was measured.
- Prefixes stay attached to entities (በአዳማ is one LOCATION); morphological segmentation (HornMorpho) is future work.
- amseg's normalizer also merges ዲ→ድ, ሺ→ሽ, ጂ→ጅ, and its sentence splitter drops a final sentence without ። (not used).

## References

- Yimam et al. (2021), amseg: Amharic segmenter and normalizer, Universität Hamburg
- Alabi et al. (2022), *Adapting Pre-trained Language Models to African Languages via Multilingual Adaptive Fine-Tuning*, COLING (AfroXLMR)
- Label Studio, HumanSignal · seqeval · Hugging Face Transformers
