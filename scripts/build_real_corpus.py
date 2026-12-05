"""Build Rafiq layer-1's REAL training corpus from public datasets (Kaggle / Hugging Face / research papers) and write
data/care_model/raw/real_corpus.csv  (text, label, label_ar, lang, source, dataset, orig_label).

    python scripts/build_real_corpus.py            # downloads what is missing into data/care_model/raw/ (git-ignored)
    python scripts/build_real_corpus.py --raw DIR  # use files you already downloaded

Every row keeps the dataset it came from and its ORIGINAL label, so the mapping can be checked and cited.
The datasets are mirrors of the same files published on Kaggle / Hugging Face (Kaggle needs a login, GitHub/S3 mirrors do not).
Mapping rules are in MAP below; rows whose original label does not fit a Rafiq class are dropped, not guessed.
"""
import argparse
import csv
import json
import random
import re
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.care import norm                                              # noqa: E402

RAW = ROOT / "data" / "care_model" / "raw"
OUT = ROOT / "data" / "care_model" / "raw" / "real_corpus.csv"
GH = "https://raw.githubusercontent.com/"

# name -> (url, local file, citation)
SOURCES = {
    "kaggle_mental_health": (GH + "AllThaf/mental-health-sentiment-analysis-with-bert/main/Combined%20Data.csv", "Combined Data.csv",
                             "Sentiment Analysis for Mental Health (Kaggle, S. Sarkar 2024) - 53,043 statements, 7 statuses"),
    "goemotions": (GH + "google-research/google-research/master/goemotions/data/train.tsv", "goemo_train.tsv",
                   "GoEmotions (Google Research, Demszky et al. ACL 2020) - Reddit comments, 27 emotions + neutral"),
    "goemotions_dev": (GH + "google-research/google-research/master/goemotions/data/dev.tsv", "goemo_dev.tsv", "GoEmotions dev split"),
    "goemotions_test": (GH + "google-research/google-research/master/goemotions/data/test.tsv", "goemo_test.tsv", "GoEmotions test split"),
    "emotone_ar": (GH + "AmrMehasseb/Emotional-Tone/master/Emotional-Tone-Dataset.csv", "Emotional-Tone-Dataset.csv",
                   "EmoTone-AR (Al-Khatib & El-Beltagy, CICLing 2017) - 10,065 Egyptian Arabic tweets, 8 emotions (also on Hugging Face: emotone_ar)"),
    "astd": (GH + "mahmoudnabil/ASTD/master/data/Tweets.txt", "Tweets.txt",
             "ASTD Arabic Sentiment Tweets Dataset (Nabil et al. EMNLP 2015) - 10,006 Egyptian tweets"),
    "cairodep": (GH + "mramly/CairoMent/main/CairoDep_Datasets/CairoDep_Datasets/CairoDep_Datasets.csv", "CairoDep_Datasets.csv",
                 "CairoDep (El-Ramly et al. 2021) - 7,000 Arabic posts, depression / normal (Egyptian slang + MSA)"),
    "egy_disorders": (GH + "esraa-mahmoudsaid/Classification-of-Mental-Disorders-in-Egyptian-dialect-of-Arabic/main/final_data.xlsx", "final_data.xlsx",
                      "Mental disorders in Egyptian dialect - 1,800 texts: depression / anxiety / suicidal tendency"),
    "arabic_depression_tweets": (GH + "Amal-MGH/Detect_Depression_On_Arabic_Tweets/main/Depression%20tweets.csv", "Depression tweets.csv",
                                 "Arabic depression tweets - 800 tweets, depressed / not depressed"),
    "arabic_suicide_a": (GH + "Tintin2310/Arabic-Suicide-Detection/main/data/balanced_dataset.csv", "balanced_dataset.csv",
                         "Arabic suicide detection (balanced, translated Reddit posts) - 1,608 posts"),
    "arabic_suicide_b": (GH + "oussamazrx/Detection-Suicide-Arabic/main/preprocessed_translated_samples.csv", "preprocessed_translated_samples.csv",
                         "Arabic suicide detection (translated tweets) - 1,787 posts"),
    "massive": ("https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz", "amazon-massive-dataset-1.1.tar.gz",
                "MASSIVE (Amazon, FitzGerald et al. 2022) - real assistant commands, ar-SA and en-US (reminders, e-mails, definitions)"),
    "suicide_detection": ("https://media.githubusercontent.com/media/nogibjj/Suicide-Text-Classification/main/Suicide_Detection.csv", "suicide_detection.csv",
                          "Suicide and Depression Detection (Kaggle, N. Komati 2021) - 232,074 Reddit posts, r/SuicideWatch vs r/teenagers"),
    "labr": ("https://raw.githubusercontent.com/mohamedadaly/LABR/master/data/reviews.tsv", "labr_reviews.tsv",
             "LABR: Large-scale Arabic Book Reviews (Aly & Atiya, ACL 2013) - 63,257 reviews, 1-5 stars (4-5 positive, 1-2 negative)"),
    "egyptian_student_mh": (None, "egyptian_mental_health_study_dataset.csv",
                            "Egyptian student mental-health statements supplied by the Masar team (Happy / Normal / Sad_Anxious / Academic_Stress)"),
}

LABEL_AR = {"crisis": "خطر / أفكار انتحار", "distress": "ضيق نفسي (اكتئاب / قلق)", "negative": "زعلان / مخنوق", "sick_tired": "تعبان جسديًا",
            "exam_stress": "ضغط دراسة / امتحانات", "unmotivated": "مفيش حافز", "positive": "مبسوط", "plan_request": "طلب خطة مذاكرة",
            "quiz_request": "طلب كويز / امتحان", "progress_request": "سؤال عن المستوى", "exam_date": "ميعاد امتحان", "reminder": "تذكير / تقويم",
            "message_doctor": "رسالة للدكتور", "study_question": "سؤال في المادة", "smalltalk": "عادي / كلام عام", "off_topic": "طلب خارج الموقع"}

# caps keep one huge dataset from drowning the others (and keep the model small enough for the server)
CAP = {("suicide_detection", "crisis"): 22000, ("suicide_detection", "smalltalk"): 22000, ("labr", "positive"): 6000, ("labr", "negative"): 6000,
       ("massive", "off_topic"): 6000}
MAX_CHARS = 300


def fetch(name, raw):
    url, fn, _ = SOURCES[name]
    p = raw / fn
    if p.exists() and p.stat().st_size > 0:
        return p
    if not url:
        return None
    print("downloading", name, "...")
    raw.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(url, p)
    return p


def clean(t):
    t = re.sub(r"https?://\S+|@\w+|#", " ", str(t or ""))
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) > MAX_CHARS:                                             # long Reddit posts: keep the first sentences (chat messages are short)
        cut = t[:MAX_CHARS]
        t = cut[:max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "), 120) + 1].strip()
    return t


# Reddit "normal / non-suicide" posts often come from mental-health forums and talk about depression, dying or pills: labelling them "smalltalk" teaches the
# model to call everyday chat a problem, and the reverse. Such posts are dropped from the smalltalk class (label noise, not everyday student chat).
NOISY_NEUTRAL = re.compile(r"depress|suicid|kill (my|him|her|your)?\s*self|killed (my|him|her)self|want to die|wanna die|\bdie\b|\bdead\b|\bdeath\b|anxi|hopeless|self[- ]?harm|worthless|"
                           r"mental (health|illness)|therap|antidepress|medicat|psych|\bcry(ing)?\b|lonel|overdose|\bpills?\b|hate my ?self|panic|trauma|abus|bipolar|\bptsd\b|"
                           r"اكتئاب|انتحار|اموت|موت|قلق|حزين|وحيد|ادويه|علاج نفسي", re.I)


def rows_kaggle(p):
    import pandas as pd
    d = pd.read_csv(p)
    m = {"Normal": "smalltalk", "Depression": "distress", "Anxiety": "distress", "Suicidal": "crisis", "Stress": "negative"}   # Bipolar / Personality disorder dropped
    for t, s in zip(d["statement"], d["status"]):
        if s in m:
            yield t, m[s], "en", s


GO_MAP = {"sadness": "negative", "grief": "negative", "disappointment": "negative", "remorse": "negative", "anger": "negative", "annoyance": "negative",
          "nervousness": "negative", "fear": "negative", "joy": "positive", "gratitude": "positive", "admiration": "positive", "excitement": "positive",
          "love": "positive", "optimism": "positive", "pride": "positive", "relief": "positive", "amusement": "positive", "neutral": "smalltalk"}


def rows_goemotions(paths):
    names = "admiration amusement anger annoyance approval caring confusion curiosity desire disappointment disapproval disgust embarrassment excitement fear gratitude grief joy love nervousness optimism pride realization relief remorse sadness surprise neutral".split()
    for p in paths:
        with open(p, encoding="utf-8") as f:
            for line in f:
                parts = line.rstrip("\n").split("\t")
                if len(parts) < 2 or "," in parts[1]:                    # single-label comments only (multi-label ones are ambiguous)
                    continue
                e = names[int(parts[1])]
                if e in GO_MAP:
                    yield parts[0].replace("[NAME]", "Sam").replace("[RELIGION]", "religion"), GO_MAP[e], "en", e


def rows_emotone(p):
    import pandas as pd
    d = pd.read_csv(p)
    d.columns = [c.strip() for c in d.columns]
    m = {"joy": "positive", "love": "positive", "sadness": "negative", "anger": "negative", "fear": "negative", "none": "smalltalk"}  # sympathy / surprise dropped
    for t, s in zip(d["TWEET"], d["LABEL"]):
        s = str(s).strip()
        if s in m:
            yield t, m[s], "ar", s


def rows_astd(p):
    m = {"POS": "positive", "NEG": "negative", "OBJ": "smalltalk", "NEUTRAL": "smalltalk"}
    with open(p, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").rsplit("\t", 1)
            if len(parts) == 2 and parts[1].strip() in m:
                yield parts[0], m[parts[1].strip()], "ar", parts[1].strip()


def rows_suicide(p):
    import pandas as pd
    d = pd.read_csv(p)
    m = {"suicide": "crisis", "non-suicide": "smalltalk"}
    for t, s in zip(d["text"], d["class"]):
        if s in m:
            yield t, m[s], "en", s


def rows_labr(p):
    m = {"5": "positive", "4": "positive", "1": "negative", "2": "negative"}
    with open(p, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t", 4)
            if len(parts) == 5 and parts[0].strip() in m:
                yield parts[4], m[parts[0].strip()], "ar", parts[0].strip()


def rows_simple(p, text_col, label_col, m, lang="ar", excel=False):
    import pandas as pd
    d = pd.read_excel(p) if excel else pd.read_csv(p)
    for t, s in zip(d[text_col], d[label_col]):
        k = str(s).strip()
        if k in m:
            yield t, m[k], lang, k


MASSIVE_MAP = {"calendar_remove": "reminder", "alarm_remove": "reminder", "lists_createoradd": "reminder", "qa_maths": "study_question", "qa_factoid": "off_topic",
               "recommendation_events": "off_topic", "recommendation_movies": "off_topic", "recommendation_locations": "off_topic", "social_post": "off_topic",
               "audio_volume_up": "off_topic", "audio_volume_down": "off_topic", "iot_hue_lighton": "off_topic", "iot_coffee": "off_topic", "datetime_query": "off_topic",
               "music_query": "off_topic", "play_podcasts": "off_topic", "play_audiobook": "off_topic", "general_quirky": "smalltalk", "calendar_set": "reminder", "alarm_set": "reminder", "email_sendemail": "message_doctor", "qa_definition": "study_question",
               "general_greet": "smalltalk", "general_joke": "smalltalk",
               "play_music": "off_topic", "weather_query": "off_topic", "news_query": "off_topic", "cooking_recipe": "off_topic", "transport_query": "off_topic",
               "takeaway_order": "off_topic", "play_radio": "off_topic", "iot_hue_lightoff": "off_topic", "qa_currency": "off_topic", "transport_ticket": "off_topic"}


def rows_massive(p):
    with tarfile.open(p) as tf:
        for loc, lang in (("ar-SA", "ar"), ("en-US", "en")):
            f = tf.extractfile(f"1.1/data/{loc}.jsonl")
            for line in f:
                r = json.loads(line)
                if r["intent"] in MASSIVE_MAP:
                    yield r["utt"], MASSIVE_MAP[r["intent"]], lang, r["intent"]


def build(raw):
    got = {}
    got["kaggle_mental_health"] = rows_kaggle(fetch("kaggle_mental_health", raw))
    got["goemotions"] = rows_goemotions([fetch(k, raw) for k in ("goemotions", "goemotions_dev", "goemotions_test")])
    got["emotone_ar"] = rows_emotone(fetch("emotone_ar", raw))
    got["astd"] = rows_astd(fetch("astd", raw))
    got["cairodep"] = rows_simple(fetch("cairodep", raw), "post", "label", {"depression": "distress", "normal": "smalltalk"})
    got["egy_disorders"] = rows_simple(fetch("egy_disorders", raw), "text", "label", {"اكتئاب": "distress", "القلق": "distress", "ميول انتحاريه": "crisis"}, excel=True)
    got["arabic_depression_tweets"] = rows_simple(fetch("arabic_depression_tweets", raw), "text", "Sentiment", {"1": "distress", "0": "smalltalk"})
    got["arabic_suicide_a"] = rows_simple(fetch("arabic_suicide_a", raw), "tweet", "category", {"1": "crisis", "0": "smalltalk"})
    got["arabic_suicide_b"] = rows_simple(fetch("arabic_suicide_b", raw), "Translated_Tweet", "Suicide", {"Potential Suicide post": "crisis", "Not Suicide post": "smalltalk"})
    got["massive"] = rows_massive(fetch("massive", raw))
    got["suicide_detection"] = rows_suicide(fetch("suicide_detection", raw))
    got["labr"] = rows_labr(fetch("labr", raw))
    p = fetch("egyptian_student_mh", raw)
    if p:
        got["egyptian_student_mh"] = rows_simple(p, "text", "label", {"Happy": "positive", "Normal": "smalltalk", "Sad_Anxious": "negative", "Academic_Stress": "exam_stress"})
    rng = random.Random(2026)
    seen, out = set(), []
    for ds, it in got.items():
        bucket = {}
        for t, lab, lang, orig in it:
            t = clean(t)
            if len(t) < 3 or (lang == "ar" and not re.search(r"[؀-ۿ]", t)):
                continue
            if lab == "smalltalk" and ds in ("kaggle_mental_health", "suicide_detection", "arabic_suicide_a", "arabic_depression_tweets") and NOISY_NEUTRAL.search(t):
                continue
            k = re.sub(r"\W+", "", norm(t))
            if k in seen:                                               # exact duplicates (also across datasets) are kept once
                continue
            seen.add(k)
            bucket.setdefault(lab, []).append({"text": t, "label": lab, "label_ar": LABEL_AR[lab], "lang": lang, "source": "real", "dataset": ds, "orig_label": orig})
        for lab, rs in bucket.items():
            cap = CAP.get((ds, lab))
            if cap and len(rs) > cap:
                rs.sort(key=lambda r: len(r["text"]))                  # prefer the shorter, chat-like ones, then sample
                rs = rng.sample(rs[:int(cap * 1.6)], cap)
            out.extend(rs)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(RAW))
    a = ap.parse_args()
    rows = build(Path(a.raw))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["text", "label", "label_ar", "lang", "source", "dataset", "orig_label"])
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    print(len(rows), "rows ->", OUT)
    print(Counter(r["label"] for r in rows))
    print(Counter(r["dataset"] for r in rows))
    print(Counter(r["lang"] for r in rows))
