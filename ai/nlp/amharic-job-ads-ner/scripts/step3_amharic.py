
import json
import re
import warnings

warnings.filterwarnings("ignore", category=SyntaxWarning)  # amseg has old regex strings

import pandas as pd
from amseg.amharicNormalizer import AmharicNormalizer
from amseg.amharicSegmenter import AmharicSegmenter

IN_FILE = "data/clean_ads.csv"
OUT_FILE = "data/processed_ads.csv"
MAX_TOKENS = 250  # words per chunk; ~250 Amharic words fit in 512 subword pieces

segmenter = AmharicSegmenter([], [])  # [] = use amseg's default punctuation lists


# ------------------------------------------------- 1. punctuation
def normalize_punctuation(text):
    text = re.sub(r"(፡\s*፡|::)", "።", text)
    text = text.replace("[ዝርዝሩን ከታች ይመልከቱ]", "")  #
    return text


# ------------------------------------------------- 2. spelling
def normalize_spelling(text):

    return "\n".join(AmharicNormalizer.normalize(line).strip() for line in text.split("\n"))


# ------------------------------------------------- 3. brackets and commas
def separate_symbols(line):
    line = re.sub(r"([()])", r" \1 ", line)
    line = re.sub(r"(?<!\d),|,(?!\d)", " , ", line)
    line = re.sub(r"&", " & ", line)
    return line


# ------------------------------------------------- 4. words
def tokenize(text):
    """Returns a list of lines, each a list of words."""
    return [segmenter.amharic_tokenizer(separate_symbols(line)) for line in text.split("\n")]


# ------------------------------------------------- 5. long ads -> chunks
def chunk_lines(lines, max_tokens=MAX_TOKENS):
    """Group whole lines into chunks of at most max_tokens words."""
    chunks, current = [], []
    for line in lines:
        if current and sum(map(len, current)) + len(line) > max_tokens:
            chunks.append(current)
            current = []
        current.append(line)
    if current:
        chunks.append(current)
    return chunks


def main():
    ads = pd.read_csv(IN_FILE)
    rows = []
    for r in ads.itertuples():
        text_norm = normalize_spelling(normalize_punctuation(r.text))
        lines = [l for l in tokenize(text_norm) if l]
        for c, chunk in enumerate(chunk_lines(lines)):
            tokens = [t for line in chunk for t in line]
            rows.append({
                **r._asdict(),
                "chunk": c,
                "text_norm": "\n".join(" ".join(line) for line in chunk),
                "tokens": json.dumps(tokens, ensure_ascii=False),
                "n_tokens": len(tokens),
            })
    out = pd.DataFrame(rows).drop(columns="Index")
    out.to_csv(OUT_FILE, index=False)

    print(f"{len(ads)} rows in -> {len(out)} rows out ({(out.chunk > 0).sum()} extra chunks from long ads)")
    print(f"words per row: median {out.n_tokens.median():.0f}, max {out.n_tokens.max()}")
    print(f"saved -> {OUT_FILE}")


if __name__ == "__main__":
    main()