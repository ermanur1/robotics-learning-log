# Labeling Guide – Amharic Job Ads NER

Each ad gets three labels: **JOB_TITLE** (the position being hired), **COMPANY** (the organization hiring) and **LOCATION** (where the job is). Both annotators follow these rules so the same ad gets the same labels.

## General rules

1. **Label whole words.** Never cut a word in half. Label Studio snaps to whole words.
2. **Keep attached prefixes.** በ, ለ, ከ, የ and ወደ are glued to the word in Amharic. Label the whole word: **በአዳማ** is LOCATION, not just አዳማ.
3. **Label every mention.** If the company appears twice, label it twice.
4. **Leave punctuation outside** at the start and end of a label: `።`, `,`, `:`, `፦`, `-`.
5. **Never label field names.** የስራው መጠሪያ, የስራ መደብ, የስራው ቦታ and አድራሻ are not entities. Only the value after them is.
6. **Never label placeholders:** [PHONE], [EMAIL], [LINK], [HANDLE], [NAME].
7. **One label per word.** Labels never overlap.
8. **When in doubt, don't label it,** and write the case down for both annotators to decide.

## JOB_TITLE

The position the ad is hiring for.

**Label:** the full title with its level (ከፍተኛ የሂሳብ ባለሙያ, ጁኒየር አካውንታንት); plural titles (መምህራን); English titles (Store Keeper); an Amharic title with its English translation as one label (የሂሳብ ባለሙያ ( Accountant )); every position in an ad that lists several.

**Don't label:** a field of study in the requirements (በአካውንቲንግ ዲግሪ ያለው); generic words with no specific job (ሰራተኞችን አወዳድሮ መቅጠር ይፈልጋል); details after a dash (in "የመስክ ሽያጭ ተወካይ - የአሽከርካሪ ምዝገባ", only the first part); counts and conditions (ብዛት 5, ሴት, 0 አመት).

## COMPANY

The organization that is hiring: a business, bank, university, hospital, school, ministry, NGO or agency.

**Label:** the full name with its legal ending (ዓባይ ባንክ አ.ማ, Minaye PLC); government bodies (የገቢዎች ሚኒስቴር); a recruitment agency that posts the ad (Gojo Agency); the name with a prefix glued on.

**Don't label:** words that only point to the company (ድርጅታችን, ተቋማችን, ባንካችን); "Private client" or "የግል አሰሪ"; a product the company sells; the Telegram channel or website the ad came from.

## LOCATION

A named place: a region, city, town, Addis Ababa sub-city or neighborhood.

**Label:** cities and towns (አድስ አበባ, አዳማ, ሃዋሳ); regions (ኦሮሚያ); sub-cities and areas (ቦሌ, መገናኛ, ሜክሲኮ); abbreviations (አ/አ, CMC); each place separately when listed; every named place in the ad.

**Don't label:** the country ኢትዮጵያ (every job here is in Ethiopia); buildings and landmarks (in "ካዛንቺስ መናኸሪያ ሆቴል አጠገብ", only ካዛንቺስ); vague places (በመስክ ላይ, remote); a place that is part of an organization's name.

## Hard cases

| Text in the ad | Label it as | Why |
| --- | --- | --- |
| ባህር ዳር ዩኒቨርሲቲ | COMPANY: the whole name (no LOCATION) | The city is part of the name; labels never overlap |
| የአድስ አበባ ከተማ አስተዳደር ጤና ቢሮ | COMPANY: the whole name | A government office named after the city |
| በአዳማ ቅርንጫፍ | LOCATION: በአዳማ | ቅርንጫፍ is not a name |
| አድስ አበባ , ኢትዮጵያ | LOCATION: አድስ አበባ | The country is never labeled |
| የሂሳብ ባለሙያ ( Accountant ) | JOB_TITLE: the whole thing | One title in two languages |
| ሴልስ ፣ማኔጀር እና ኢንጅነር | JOB_TITLE ×3 | Three different jobs in one line |
| Private client / የግል አሰሪ | Nothing | No company name is given |
| ድርጅታችን ሹፌር ይፈልጋል | JOB_TITLE: ሹፌር | ድርጅታችን only means "our company" |
| ሹፌር ደረቅ 1 | JOB_TITLE: ሹፌር ደረቅ 1 | The license grade is part of this job |
| በአካውንቲንግ ዲግሪ ያለው | Nothing | A field of study, not the job |
| ቦሌ መንገድ ዳር ህንፃ | LOCATION: ቦሌ | The building is not labeled |

## Workflow in Label Studio

Each ad opens with rule-made guesses. Read the whole ad; fix wrong labels or edges; delete wrong guesses; add missed entities; **Submit** (even with no entities). **Skip** only ads that are not job ads (news, exam results, channel promos). Typos in the ad are labeled as written.
