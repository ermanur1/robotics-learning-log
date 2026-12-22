
import glob
import hashlib
import os
import re

import pandas as pd

RAW_GLOB = "raw/*_raw.csv"
OUT_DIR = "data"
MIN_CHARS = 80
MIN_AMHARIC_RATIO = 0.5

ETHIOPIC = re.compile(r"[\u1200-\u137F]")
LATIN = re.compile(r"[A-Za-z]")

# ---------------------------------------------------------------- 1. footers
SEPARATOR = re.compile(r"^\s*_{5,}\s*$", re.M)
PRIVATE_EMPLOYER = {"የግል አሰሪ", "Private client", "Private Client"}


def split_afriwork_footer(text):
    """Afriwork posts end with: ____ / company / 'N Jobs Posted' / ____ / links.
    Returns (body, company or None)."""
    parts = SEPARATOR.split(text)
    if len(parts) < 2:
        return text, None
    body, footer = parts[0], parts[1]
    lines = [l.strip() for l in footer.splitlines() if l.strip()]
    lines = [l for l in lines if not re.search(r"Jobs? Posted|verified", l, re.I)]
    company = lines[0] if lines else None
    if company in PRIVATE_EMPLOYER:
        company = None
    return body, company


# ------------------------------------------------------------- 2. promo lines
PROMO_LINE = re.compile(
    r"(join|subscribe|ይቀላቀሉ|ይወዳጁ|ሸር|share|ቻናል|channel|ለመከታተል|ተከታተሉ|"
    r"ፌስቡክ|facebook|ቴሌግራም|telegram|ድረ ገ[ፅጽ]|website|youtube|youtu\.be)",
    re.I,
)



CHANNEL_NAME = re.compile(
    r"\b(ethio\s*jobs?\s*1?\s*vacancy\w*|ethio\s*jobs?\s*2000+|ethio\s*jobs?\s*hubs?|"
    r"halal\s*digital\s*network\w*|nesiha\s*jobs|ethio\s*page(\s*jobs)?|vacancy\s*new|"
    r"afriwork(\s*amharic)?|freelance\s*ethio?|tikus\s*jobs|ethiopian\s*vacancy)\b",
    re.I,
)


def drop_promo_lines(text):
    lines = [l for l in text.splitlines() if not PROMO_LINE.search(l)]
    return CHANNEL_NAME.sub("", "\n".join(lines))


# ---------------------------------------------------------- 3. anonymize PII
URL = re.compile(r"(https?:\S*|www\.\S+|t\.me/\S+|\b[\w.-]+\.(?:com|et|org|net|io|vip|gov)\b\S*)", re.I)
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")
HANDLE = re.compile(r"@\w{3,}")
PHONE = re.compile(
    r"(?<!\d)(?:\+?251[\s\-]*|0)(?:[\s\-]*\d){8,9}(?!\d)"        # 09.., 07.., 011.., +251..
    r"|(?<!\d)\d{3,4}(?:[\s\-]+\d{2}){3}(?!\d)"                   # 0113- 48 18 00 style
    r"|(?<!\d)[79](?:[\s\-]*\d){8}(?!\d)"                          # 9xxxxxxxx without the 0
    r"|(?<![\d,.])\d{9,13}(?![\d,.])"                              # any unbroken 9-13 digit run
)
NAME_AFTER_TITLE = re.compile(r"(አቶ|ወ/ሮ|ወ/ሪት|ዶ/ር|ኢ/ር)\s+[\u1200-\u137F]+(?:\s+[\u1200-\u137F]+)?")


def anonymize(text):
    text = EMAIL.sub("[EMAIL]", text)            # before HANDLE, emails contain '@'
    text = URL.sub("[LINK]", text)
    text = HANDLE.sub("[HANDLE]", text)
    text = PHONE.sub("[PHONE]", text)
    text = NAME_AFTER_TITLE.sub(lambda m: m.group(1) + " [NAME]", text)
    return text


# ----------------------------------------------------- 4. emojis/decorations
def strip_decorations(text):
    text = re.sub(r"[\u0336\u0337\u0338]", "", text)          # strike-through marks
    text = re.sub(r"#(\S+)", lambda m: m.group(1).replace("_", " "), text)  # hashtags
    # keep Ethiopic, Latin, digits, whitespace and common punctuation; drop the rest
    text = re.sub(r"[^\u1200-\u137FA-Za-z0-9\s.,:;!?()/\-+%&'\"\[\]]", " ", text)
    text = re.sub(r"[ \t]+", " ", text)
    lines = [l.strip() for l in text.splitlines()]
    lines = [l for l in lines if re.search(r"[\u1200-\u137FA-Za-z0-9]", l)]
    return "\n".join(lines)


# ------------------------------------------------------------- 5. junk posts
JOB_MARKER = re.compile(
    r"(መቅጠር|ቅጥር|የስራ መደብ|የሥራ መደብ|የስራው መጠሪያ|ክፍት የስራ|ክፍት የሥራ|ይፈልጋል|ተፈላጊ|"
    r"vacancy|we are hiring|job title)",
    re.I,
)
NOT_AN_AD = re.compile(
    r"(የፈተና ጥሪ|ስም ዝርዝር|ሥም ዝርዝር|የተፈቀደላችሁ|የተመረጣችሁ|ያለፋችሁ|ፈተና ያለፉ|"
    r"ለፈተና የተመረጡ|ፈተና የምትወስዱ|shortlist|exam result|"
    r"ኢንተርቪው ላይ|interview tips|የምንወድቅባቸው|እንዴት ማመልከት|how to apply online)",
    re.I,
)


REPORTING_VERB = re.compile(r"(ገልጸዋል|ገልፀዋል|አስታውቋል|አስታውቀዋል|ተናግረዋል|ገልጿል|ገልጧል|አመልክቷል|ብለዋል|ዘግቧል|አረጋግጧል)")
HOW_TO_APPLY = re.compile(r"(ማመልከት|ይመዝገቡ|ለማመልከት|የስራ መደብ|የሥራ መደብ|ተፈላጊ|የስራው መጠሪያ|መመዝገቢያ|ያመልክቱ|ደሞዝ|ደመወዝ)")


def is_news(text):
    return len(REPORTING_VERB.findall(text)) >= 2 and not HOW_TO_APPLY.search(text)


def amharic_ratio(text):
    e, l = len(ETHIOPIC.findall(text)), len(LATIN.findall(text))
    return e / max(e + l, 1)


def junk_reason(text):
    if len(text) < MIN_CHARS:
        return "too_short"
    if amharic_ratio(text) < MIN_AMHARIC_RATIO:
        return "not_amharic"
    if NOT_AN_AD.search(text):
        return "exam_or_tips"
    if is_news(text):
        return "news"
    if not JOB_MARKER.search(text):
        return "not_job_ad"
    return None


# ------------------------------------------------------------- 6. duplicates
def dedup_key(text):
    """Fingerprint of an ad: letters and digits only, first 500 of them."""
    t = re.sub(r"\[(PHONE|LINK|HANDLE|EMAIL|NAME)\]", "", text)
    t = re.sub(r"[^\u1200-\u137FA-Za-z0-9]", "", t).lower()
    return hashlib.md5(t[:500].encode()).hexdigest()


# ------------------------------------------------------- 7. split positions
POSITION = re.compile(r"(?:የስራ|የሥራ)\s*መደ[ብቡ]\w*\s*[:፡;\-]+")
MAX_HEADER = 600


def split_positions(text):

    hits = [m.start() for m in POSITION.finditer(text)]
    if len(hits) < 2:
        return [text]
    header = text[: hits[0]].strip()[:MAX_HEADER]
    blocks = [text[a:b].strip() for a, b in zip(hits, hits[1:] + [len(text)])]
    return [(header + "\n" + b).strip() for b in blocks]


# ------------------------------------------------------------------- main
def clean_post(text):
    text, company = split_afriwork_footer(text)
    text = drop_promo_lines(text)
    text = anonymize(text)          # before strip_decorations, which deletes '@'
    text = strip_decorations(text)
    text = CHANNEL_NAME.sub("", text)
    return text.strip(), company


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    raw = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(RAW_GLOB))], ignore_index=True)
    raw["text"] = raw["text"].fillna("").astype(str)

    log, rows, seen = [], [], set()
    for r in raw.itertuples():
        text, company = clean_post(r.text)
        reason = junk_reason(text)
        if reason is None:
            key = dedup_key(text)
            reason = "duplicate" if key in seen else None
            seen.add(key)
        log.append((r.channel, reason or "kept"))
        if reason:
            continue

        group_id = f"{r.channel}_{r.post_id}"
        for i, part in enumerate(split_positions(text)):
            rows.append({
                "id": f"{group_id}_{i}",
                "group_id": group_id,
                "source": r.channel,
                "post_url": r.post_url,
                "date_posted": str(r.posted_at)[:10],
                "text": part,
                "hint_company": company,
            })

    clean = pd.DataFrame(rows)
    clean.to_csv(f"{OUT_DIR}/clean_ads.csv", index=False)

    report = pd.crosstab(pd.Series([c for c, _ in log], name="channel"),
                         pd.Series([s for _, s in log], name="result"))
    report["positions_after_split"] = clean.groupby("source").size()
    report.loc["TOTAL"] = report.sum()
    report.to_csv(f"{OUT_DIR}/cleaning_report.csv")
    print(report.to_string())
    print(f"\n{len(clean)} position rows from {clean.group_id.nunique()} ads -> {OUT_DIR}/clean_ads.csv")


if __name__ == "__main__":
    main()