
import json
import re
import warnings
from collections import Counter

warnings.filterwarnings("ignore", category=SyntaxWarning)

import pandas as pd
from amseg.amharicNormalizer import AmharicNormalizer

IN_FILE = "data/processed_ads.csv"
OUT_DIR = "data"
N_AFRIWORK = 600   # ads to pick from Afriwork
N_OTHERS = 600     # ads to pick from all other channels (or all of them, if fewer)
SEED = 42


def norm(s):
    """Same spelling normalization as step 3, so word lists match the text."""
    return AmharicNormalizer.normalize(s)


# ------------------------------------------------------------- 1. pick the ads
def pick_ads(p):
    p = p[p.chunk == 0]                                    # the first part of each ad
    p = p.groupby("group_id").head(2)                      # at most 2 positions per ad
    aw = p[p.source == "afriworkamharic"]
    ot = p[p.source != "afriworkamharic"]
    picked = pd.concat([
        aw.sample(min(N_AFRIWORK, len(aw)), random_state=SEED),
        ot.sample(min(N_OTHERS, len(ot)), random_state=SEED),
    ])
    return picked.sample(frac=1, random_state=SEED).reset_index(drop=True)


# ------------------------------------------------------------- 2. field rules
SEP = r"[\s:፡፦\-–]*"
TITLE_FIELD = re.compile(norm(
    r"^\s*(የስራው መጠሪያ|(?:የስራ|የሥራ|የስራው) መደ[ብቡ]\w*(?: መጠሪያ)?|የስራ መስክ|"
    r"job title|position(?:\s*\d+)?)") + SEP, re.I | re.M)
PLACE_FIELD = re.compile(norm(
    r"^\s*(የስራው ቦታ|የስራ ቦታ|የሥራ ቦታ|የ/ቦታ|work location|location)") + SEP, re.I | re.M)
MAX_VALUE_WORDS = {"JOB_TITLE": 12, "LOCATION": 6}
NOT_A_PLACE = re.compile(norm(r"(እጣ|ዕጣ|ይገለፃል|በስምምነት|remote|online|ኦንላይን)"), re.I)


def field_value(text, match):
    """The value after a field name: rest of the same line, or the next line if empty."""
    start = match.end()
    line_end = text.find("\n", start)
    line_end = len(text) if line_end == -1 else line_end
    if not text[start:line_end].strip():
        start = line_end + 1
        line_end = text.find("\n", start)
        line_end = len(text) if line_end == -1 else line_end
    value = text[start:line_end]
    lead = len(value) - len(value.lstrip(" :፡፦-–"))
    return start + lead, line_end



FIELD_NAME = re.compile(norm(r"^(የስራው?|የሥራ|የት/|የአመልካቾች|ደሞዝ|ደመወዝ|ብዛት|ጾታ|መጠሪያ)|[:፡፦]"))


def field_spans(text):
    spans = []
    for m in TITLE_FIELD.finditer(text):
        s, e = field_value(text, m)
        value = text[s:e]
        cut = re.search(r"\s[-–]\s", value)
        if cut:
            e = s + cut.start()
        value = text[s:e]
        if FIELD_NAME.search(value):
            continue
        if 0 < len(value.split()) <= MAX_VALUE_WORDS["JOB_TITLE"]:
            spans.append((s, e, "JOB_TITLE", "field"))
    for m in PLACE_FIELD.finditer(text):
        s, e = field_value(text, m)
        value = text[s:e]
        if FIELD_NAME.search(value) or NOT_A_PLACE.search(value) or not 0 < len(value.split()) <= MAX_VALUE_WORDS["LOCATION"]:
            continue
        for part in re.finditer(r"[^,]+", value):
            ps = s + part.start() + (len(part.group()) - len(part.group().lstrip()))
            pe = s + part.end() - (len(part.group()) - len(part.group().rstrip()))
            if pe > ps and not COUNTRY.fullmatch(text[ps:pe]):
                spans.append((ps, pe, "LOCATION", "field"))
    return spans


# ------------------------------------------------------------- 3. company rule
COMPANY_END = norm(
    r"([ኃኋሃ]/የተ/የግ/ማህበር|ሃ/የተ/የግ/ማ|ኃ\.የተ\.የግ\.ማ|አ\.ማ|አ/ማ|P\.?L\.?C|S\.C|plc|"
    r"ባንክ|ዩኒቨርሲቲ|ሆስፒታል|ኮሌጅ|ሆቴል|ኢንተርናሽናል|ኤጀንሲ|agency|ትምህርት ቤት|ት/ቤት|"
    r"ሚኒስቴር|ኮርፖሬሽን|ፋብሪካ|ኢንስቲትዩት|ኮሚሽን|ባለስልጣን|ማህበር|bank|hotel|college|university)")
NOT_IN_NAME = set(norm(
    "ድርጅታችን ተቋማችን ድርጅቱ ተቋሙ ባንካችን ይህ እና ወይም በ ከ ለ የስራ ማስታወቂያ ክፍት "
    "ቅጥር ውስጥ ላይ ለሚከፍታቸው ባወጣው").split())
COMPANY = re.compile(r"((?:[^\s,።፡፦:()]+ ){0,3})" + COMPANY_END + r"(?![\w])", re.I)


def company_spans(text):
    spans = []
    for m in COMPANY.finditer(text):
        words = m.group(1).split()

        while words and (words[0] in NOT_IN_NAME or not re.search(r"[\u1200-\u137FA-Za-z]", words[0])):
            words = words[1:]
        if not words:
            continue
        s = m.start(1) + m.group(1).find(words[0])
        spans.append((s, m.end(), "COMPANY", "company_rule"))
    return spans


# ------------------------------------------------------------- 4. word lists
PLACES = [
    # cities and towns
    "አድስ አበባ", "አዲስ አበባ", "አ/አ", "አ.አ", "አ አ", "አዳማ", "ናዝሬት", "ሃዋሳ", "ሀዋሳ", "ባህር ዳር",
    "ጎንደር", "መቀሌ", "ድሬዳዋ", "ድሬ ዳዋ", "ጅማ", "ደሴ", "ሃረር", "ደብረ ብርሃን", "ደብረ ማርቆስ",
    "ደብረ ዘይት", "ቢሾፍቱ", "ሻሸመኔ", "አርባ ምንጭ", "ወላይታ ሶዶ", "ሶዶ", "ነቀምቴ", "አሶሳ",
    "ጋምቤላ", "ጅጅጋ", "ሰመራ", "ወልድያ", "ደብረ ታቦር", "ደብረ ማርቆስ", "ሆሳዕና", "ዲላ", "ቡታጅራ",
    "ሞጆ", "ሰበታ", "ዱከም", "ቡራዩ", "ለገጣፎ", "ሱሉልታ", "ገላን", "ዝዋይ", "ባቱ", "አሰላ", "ጭሮ",
    "ኮምቦልቻ", "ወልቂጤ", "ፍቼ", "አምቦ", "ወሊሶ", "ቡሬ", "ቻግኒ", "ፍኖተ ሰላም", "ኦሮሚያ", "አማራ",
    "ትግራይ", "ሲዳማ",
    # Addis Ababa sub-cities and areas
    "ቦሌ", "ቂርቆስ", "አራዳ", "ልደታ", "ጉለሌ", "የካ", "ኮልፌ", "ንፋስ ስልክ", "አቃቂ", "ለሚ ኩራ",
    "መገናኛ", "ሜክሲኮ", "ፒያሳ", "መርካቶ", "ካዛንቺስ", "ሳር ቤት", "ሲኤምሲ", "ሲ ኤም ሲ", "CMC",
    "አየር ጤና", "ጀሞ", "ሃያት", "አያት", "ጎሮ", "ሰሚት", "ለቡ", "ቃሊቲ", "ገርጂ", "ጦር ሃይሎች",
    "4 ኪሎ", "6 ኪሎ", "ስድስት ኪሎ", "አራት ኪሎ", "ጎፋ", "ሳሪስ", "ቄራ", "ስታድየም", "እስታዲየም",
    "ብስራተ ገብርኤል", "ሾላ", "ኮተቤ", "ፈረንሳይ", "ጣፎ", "ቱሉ ዲምቱ", "ኮየ ፈጬ", "አዋሬ", "መካኒሳ",
    "Addis Ababa", "Bole",
]

COUNTRY = re.compile(norm(r"(ኢትዮጵያ|ኢትዮጲያ|Ethiopia)"), re.I)
PREFIX = r"(?:በ|ለ|ከ|የ|ወደ|እስከ)?"

def build_place_regex():
    names = sorted({norm(p) for p in PLACES}, key=len, reverse=True)
    alt = "|".join(re.escape(n) for n in names)
    return re.compile(r"(?<![\w])" + PREFIX + r"(?:" + alt + r")(?![\w])")


PLACE_RE = build_place_regex()


def harvest_lists(p):
    """Distant supervision: titles found by the field rule and Afriwork footer companies,
    seen at least 3 times, become word lists for ads that have no field to read."""
    titles = Counter()
    for t in p.text_norm:
        for s, e, lab, _ in field_spans(t):
            if lab == "JOB_TITLE" and 1 <= len(t[s:e].split()) <= 4:
                titles[t[s:e].strip()] += 1
    companies = Counter(norm(c).strip() for c in p.hint_company.dropna())
    titles = [t for t, n in titles.items() if n >= 3 and len(t) >= 3]

    companies = [c for c, n in companies.items()
                 if n >= 3 and (len(c.split()) >= 2 or re.search(r"[A-Za-z]{3}", c))
                 and c not in titles]
    return titles, companies


def list_regex(items):
    items = sorted(set(items), key=len, reverse=True)
    return re.compile(r"(?<![\w])(?:" + "|".join(re.escape(i) for i in items) + r")(?![\w])")


def list_spans(text, title_re, company_re, has_title):
    spans = [(m.start(), m.end(), "LOCATION", "place_list") for m in PLACE_RE.finditer(text)]
    spans += [(m.start(), m.end(), "COMPANY", "company_list") for m in company_re.finditer(text)]
    if not has_title:
        m = title_re.search(text)
        if m:
            spans.append((m.start(), m.end(), "JOB_TITLE", "title_list"))
    return spans


# ------------------------------------------------------------- 5. overlaps
PRIORITY = {"field": 0, "company_rule": 1, "company_list": 2, "place_list": 3, "title_list": 4}


def resolve(spans):
    """Keep the stronger rule when two guesses overlap; then the longer one."""
    spans = sorted(spans, key=lambda x: (PRIORITY[x[3]], -(x[1] - x[0])))
    kept = []
    for s in spans:
        if all(s[1] <= k[0] or s[0] >= k[1] for k in kept):
            kept.append(s)
    return sorted(kept)


# ------------------------------------------------------------- 6. save
LABEL_CONFIG = """<View>
  <Labels name="label" toName="text">
    <Label value="JOB_TITLE" background="#4C9AFF"/>
    <Label value="COMPANY" background="#FFAB00"/>
    <Label value="LOCATION" background="#36B37E"/>
  </Labels>
  <Text name="text" value="$text" granularity="word"/>
</View>
"""


def to_label_studio(row, spans):
    task = {"data": {"text": row.text_norm, "ad_id": row.id, "group_id": row.group_id,
                     "source": row.source}}
    if spans is not None:
        task["predictions"] = [{
            "model_version": "rules_v1",
            "result": [{
                "id": f"{row.id}_{i}", "from_name": "label", "to_name": "text", "type": "labels",
                "value": {"start": s, "end": e, "text": row.text_norm[s:e], "labels": [lab]},
            } for i, (s, e, lab, _) in enumerate(spans)],
        }]
    return task


def main():
    p = pd.read_csv(IN_FILE)
    titles, companies = harvest_lists(p)
    title_re, company_re = list_regex(titles), list_regex(companies)

    picked = pick_ads(p)
    tasks, log = [], []
    for row in picked.itertuples():
        text = row.text_norm
        spans = field_spans(text) + company_spans(text)
        has_title = any(l == "JOB_TITLE" for _, _, l, _ in spans)
        spans = resolve(spans + list_spans(text, title_re, company_re, has_title))
        tasks.append(to_label_studio(row, spans))
        for s, e, lab, rule in spans:
            log.append((row.source, lab, rule))
        log.append((row.source, "ads", "-"))

    with open(f"{OUT_DIR}/to_label.json", "w", encoding="utf-8") as f:
        json.dump(tasks, f, ensure_ascii=False, indent=1)
    with open(f"{OUT_DIR}/to_label_agreement50.json", "w", encoding="utf-8") as f:
        json.dump([to_label_studio(r, None) for r in picked.head(50).itertuples()],
                  f, ensure_ascii=False, indent=1)
    with open(f"{OUT_DIR}/label_config.xml", "w", encoding="utf-8") as f:
        f.write(LABEL_CONFIG)

    log = pd.DataFrame(log, columns=["source", "label", "rule"])
    report = pd.crosstab(log.source, log.label)
    report.loc["TOTAL"] = report.sum()
    report.to_csv(f"{OUT_DIR}/prefill_report.csv")
    print(f"word lists: {len(titles)} job titles, {len(companies)} companies, {len(PLACES)} places\n")
    print("guesses per channel:\n", report.to_string())
    print("\nguesses per rule:\n", log[log.label != "ads"].groupby(["label", "rule"]).size().to_string())
    print(f"\n{len(tasks)} ads -> {OUT_DIR}/to_label.json")


if __name__ == "__main__":
    main()